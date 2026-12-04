"""Replay mixed-hit cases from the public development panels on the baseline engine."""

import gzip
import hashlib
import json
import sys
import tempfile
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "benchmarks"), str(ROOT / "benchmarks/v2")]

import reference_run
from adjudicate import grade_trial, observation
from build import dump, edited
from eligibility import names, normalized
from oracle import Reference, expression
from oracle import move as oracle_move
from panels import Trial, chess, legacy_trials
from run import historical_backend

REV = "92a1eb4c6536f0d87f421806704159f1b3e04597"
MODES = {"A": "rules", "B": "intent", "C": "reference"}
CASES = {
    "A": "7ff6f9e6a6814836",
    "B": "18c0b5e9a9a55e1f",
    "C": "81b4b6a7a5550cfc",
    "AB": "11de3fbf65ce3402",
    "AC": "e5ece690feeba5e4",
    "BC": "chess_choice",
}


ALL_MISSES = ("1237a5772339db7f", "dadf453144420810")
CASE_NOTES = {
    "7ff6f9e6a6814836": "A's explicit invariant constrains the challenger hand. B's supplied winner/score conditions remain satisfied. C reports both hand-size changes as optional state differences.",
    "18c0b5e9a9a55e1f": "The move is legal on both editions. A's declared invariants remain satisfied. B checks the slot decrement for the chosen action. C has no required observable for open_slots.",
    "81b4b6a7a5550cfc": "A and B return confirmed winner checks on the identical three moves. Their observed fields have no overlap with the registered empty/terminal fields. C reports the required terminal difference on step three.",
    "11de3fbf65ce3402": "A's pile-plus-hand invariant and B's conservation obligation both fail on the first move. C also sees the pile difference, but the reference policy only requires permission, terminal and reward.",
    "e5ece690feeba5e4": "On step four the reference retains the road while the candidate clears it. On step five the reference denies the placement and the candidate consumes another piece. B's lay_road_result requires a road after placement and a decrement of one, which both hold on the candidate even on the repeated placement. Supplies are conserved.",
    "chess_choice": "The candidate denies knight promotion at rank seven. The A invariant only constrains positions already at rank eight. B receives a permission obligation and C requires the permission comparison.",
    "1237a5772339db7f": "At discard the candidate transfers six wood instead of five. Both stocks still sum to the same total. A and B have no declared discard-count obligation. C reports three state differences and its required observables agree.",
    "dadf453144420810": "At 500 points both editions end the game. Only the reference sets the winner to Bob. A and B require a winner to have at least 500 points; an unset winner satisfies that implication. C reports game_winner as an optional state difference.",
}


def chess_choice():
    # Materialize only the selected public development fixture from panels.py.
    # The standard new_positions() constructs the other split eagerly.
    reference, properties = chess()
    path = "actions.knight.guard"
    candidate, _ = edited(reference, [(path, False)])
    return Trial(
        "chess_choice",
        "new",
        "dev",
        "chess",
        dump(candidate),
        dump(reference),
        properties,
        {"required": ["*"], "allowed": ["state.notation"]},
        ["action == 'knight' and prev_rank == 7 and not allowed"],
        [path],
        [],
    )


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def load_baseline():
    rows, packets = {}, {}
    for panel in ("crosswalk-dev", "v2-dev"):
        folder = HERE / "before-1" / panel
        manifest = json.loads((folder / "freeze.json").read_bytes())
        assert manifest["split"] == "dev" and manifest["requested_revision"] == REV
        packed = (folder / "raw.json.gz").read_bytes()
        assert hashlib.sha256(packed).hexdigest() == manifest["raw_sha256"]
        packets.update(json.loads(gzip.decompress(packed)))
        for row in json.loads(gzip.decompress((folder / "rows.json.gz").read_bytes())):
            assert row["split"] == "dev"
            if row["positive"]:
                rows.setdefault(row["id"], {})[row["mode"]] = row
    return rows, packets


def replay_engines(models, word, t):
    from rulebreak.engine import Engine, Move

    candidate, reference = [Engine(model) for model in models]
    moves = [Move(m["actor"], m["action"], tuple(m["params"].items())) for m in word]
    for move in moves:
        assert move.actor in candidate.actors and move.actor in reference.actors
    cs, rs = [engine.replay(moves).steps for engine in (candidate, reference)]
    co, ro = [Reference(yaml.safe_load(s)) for s in (t.candidate, t.reference)]
    frames = []
    registered_truth = t.truth
    fields = sorted(set.union(*(names(expr) for expr in registered_truth)))
    for i in range(len(word) + 1):
        cstate = cs[i - 1].after if i else candidate.initial
        rstate = rs[i - 1].after if i else reference.initial
        ca, ra = [oracle.assertions(word[:i]) for oracle in (co, ro)]
        allowed = [rs[i - 1].allowed, cs[i - 1].allowed] if i else None
        if i:
            assert allowed == [ra["allowed"], ca["allowed"]]
        changed = {}
        for actor in candidate.actors:
            cvars, rvars = [
                engine.snapshot(state, actor)
                for engine, state in ((candidate, cstate), (reference, rstate))
            ]
            for field in ("state", "contribution"):
                for name, value in cvars[field].items():
                    other = rvars[field][name]
                    if type(value) is not type(other) or value != other:
                        changed[f"{actor}.{field}.{name}"] = [other, value]
            for field, other, value in (
                ("reward", rvars["reward"], cvars["reward"]),
                (
                    "terminal",
                    reference.terminal(rstate, actor),
                    candidate.terminal(cstate, actor),
                ),
            ):
                if other != value:
                    changed[f"{actor}.{field}"] = [other, value]
        frames.append(
            {
                "step": i,
                "allowed_reference_candidate": allowed,
                "reason_reference_candidate": [rs[i - 1].reason, cs[i - 1].reason]
                if i
                else None,
                "state_differences_reference_candidate": changed,
                "registered_values_reference_candidate": {
                    f: [ra[f], ca[f]] for f in fields
                },
                "registered_truth_reference_candidate": [
                    [bool(expression(t, ra)), bool(expression(t, ca))]
                    for t in registered_truth
                ],
            }
        )
    return frames


def short(w):
    return {
        key: w[key]
        for key in (
            "property_id",
            "kind",
            "actor",
            "certainty",
            "expected",
            "actual",
            "moves",
        )
    }


def grade(trial, mode, findings, eligibility):
    return grade_trial(
        trial,
        mode,
        {"findings": findings, "status": "diagnostic"},
        {},
        {"status": eligibility},
        {},
    )


def score_info(trial, mode, findings, eligibility):
    row = grade(trial, mode, findings, eligibility)
    c, r = [Reference(yaml.safe_load(s)) for s in (trial.candidate, trial.reference)]
    out = []
    for w in findings:
        item = short(w)
        claim = next(
            (
                cl
                for cl in row["claims"]
                if cl["property"] == item["property_id"] and cl["word"] == item["moves"]
            ),
            None,
        )
        item["registered_claim"] = (
            {k: claim[k] for k in ("matched", "oracle_supported", "replayed")}
            if claim
            else None
        )
        obs = observation(trial, w, c, r, mode) if claim else None
        if obs is not None:
            ae, be = c.assertions(item["moves"]), r.assertions(item["moves"])
            item["attribution"] = [
                {
                    "observation_fields": sorted(obs[2]),
                    "registered_fields": sorted(normalized(t)),
                    "differing_shared_fields": sorted(
                        f
                        for f in normalized(t) & obs[2]
                        if canonical(ae.get(f)) != canonical(be.get(f))
                    ),
                    "registered_truth_reference_candidate": [
                        bool(expression(t, be)),
                        bool(expression(t, ae)),
                    ],
                }
                for t in trial.truth
            ]
        out.append(item)
    return out, row["detected"]


def observe_search(api, c, ref, request, word, packet):
    """Record BFS's own calls, separately from an unconditional, evaluator-chosen replay."""
    machine = api._Machine(c, request, ref)
    world, _ = machine.initial()
    choices = {ch.candidate: ch for ch in machine.choices}
    moves = [
        api.Move(m["actor"], m["action"], tuple(m["params"].items())) for m in word
    ]
    targets = []
    for move in moves:
        if world is None:
            targets.append(None)
            continue
        targets.append(world)
        world, _ = machine.step(world, choices[move])

    class Observer(api._Machine):
        calls = 0

        def initial(self):
            start, facts = super().initial()
            self.paths = {start: ()}
            return start, facts

        def step(self, before, choice):
            Observer.calls += 1
            after, facts = super().step(before, choice)
            history = self.paths[before]
            for i, target in enumerate(targets):
                if target is None or before != target or choice.candidate != moves[i]:
                    continue
                assert audit[i]["auto_bfs_prefix"] is None
                audit[i]["auto_bfs_prefix"] = [
                    api.BoardMove.of(m).model_dump() for m in history
                ]
                audit[i]["exact_prefix_and_move_attempted"] = history == tuple(
                    moves[:i]
                )
                audit[i]["same_world_and_move_attempted"] = True
                audit[i]["raw_observations_before_retention"] = [
                    {
                        "property_id": w.property_id,
                        "kind": w.kind,
                        "actor": w.actor,
                        "expected": w.expected,
                        "actual": w.actual,
                    }
                    for w in facts
                ]
            if after is not None and after not in self.paths:
                self.paths[after] = history + (choice.candidate,)
            return after, facts

    audit = [
        {
            "step": i + 1,
            "direct_prefix_replayable": w is not None,
            "pre_world_sha256": digest(
                [asdict(s) if s is not None else None for s in w[:2]] + [w[2]]
            )
            if w is not None
            else None,
            "auto_bfs_prefix": None,
            "exact_prefix_and_move_attempted": False,
            "same_world_and_move_attempted": False,
            "raw_observations_before_retention": [],
        }
        for i, w in enumerate(targets)
    ]
    with patch.object(api, "_Machine", Observer):
        run = api.verify_semantic(c, request, reference=ref).model_dump(mode="json")
    assert Observer.calls == run["transitions"]
    stable = {k: v for k, v in packet.items() if k not in ("elapsed_ms", "rss_bytes")}
    assert all(run[k] == v for k, v in stable.items())
    return audit, run


def inspect_mode(api, t, models, mode, word, official, packet):
    c, r = models
    payload = t.input(mode)
    request = api.SemanticRequest.model_validate(payload["request"])
    ref = r if "reference" in payload else None
    assert (
        c.digest == packet["candidate_hash"]
        and (ref.digest if ref else None) == packet["reference_hash"]
    )
    audit, run = observe_search(api, c, ref, request, word, packet)
    direct = api.semantic_trace_findings(
        c, request, [api.BoardMove.model_validate(m) for m in word], reference=ref
    )
    direct = [w.model_dump(mode="json") for w in direct]
    observations, direct_hit = score_info(t, mode, direct, official["eligibility"])
    warnings, full_hit = score_info(t, mode, run["findings"], official["eligibility"])
    assert full_hit == official["detected"]
    row = grade(t, mode, run["findings"], official["eligibility"])
    assert row["claims"] == official["claims"]
    if full_hit:
        stage = "returned_warning_matches_registered_target"
    elif not observations:
        stage = "no_endpoint_violation_of_given_obligations"
    elif all(w["certainty"] == "NEEDS_INTENT" for w in observations):
        stage = "observed_edition_difference_lacks_required_policy"
    elif any(w["registered_claim"] for w in observations) and not direct_hit:
        stage = "confirmed_observation_does_not_match_registered_target"
    else:
        stage = "undetermined"
    return {
        "first_miss_stage_on_this_word": stage,
        "input": {
            "keys": sorted(payload),
            "sha256": digest(payload),
            "candidate_sha256": c.digest,
            "reference_sha256": ref.digest if ref else None,
            "candidate_invariants": yaml.safe_load(t.candidate).get("invariants", []),
            "request": payload["request"],
        },
        "direct_terminal_observations": observations,
        "direct_terminal_observations_hit": direct_hit,
        "automatic_run": {
            k: run[k]
            for k in (
                "status",
                "reason",
                "search_extent",
                "states",
                "transitions",
                "coverage",
            )
        },
        "automatic_trace_by_step": audit,
        "automatic_warnings": warnings,
        "registered_hit": full_hit,
        "frozen_packet_and_claims_reproduced": True,
    }


def registered_word_screen(api, trials, rows):
    """Screen the legacy dev misses on their published words before selecting a remedy."""
    from rulebreak.dsl.compiler import compile_model

    totals = {letter: Counter() for letter in MODES}
    for trial in trials:
        if not trial.truth:
            continue
        c, r = [compile_model(text) for text in (trial.candidate, trial.reference)]
        moves = [
            api.BoardMove.model_validate(oracle_move(raw, c.model.actors[0]))
            for raw in trial.baseline["witness"]
        ]
        for letter, mode in MODES.items():
            official = rows[trial.key][mode]
            if official["detected"]:
                continue
            tally = totals[letter]
            tally["baseline_misses"] += 1
            request = api.SemanticRequest.model_validate(trial.input(mode)["request"])
            try:
                findings = api.semantic_trace_findings(
                    c, request, moves, reference=r if mode == "reference" else None
                )
            except ValueError as exc:
                if str(exc) != "Trace contains a rejected prefix.":
                    raise
                tally["rejected_prefix"] += 1
                continue
            tally["replayed"] += 1
            scored = grade(
                trial,
                mode,
                [w.model_dump(mode="json") for w in findings],
                official["eligibility"],
            )
            tally["registered_hits_on_direct_replay"] += int(scored["detected"])
    return totals


def main():
    rows, packets = load_baseline()
    patterns = {
        i: "".join(k for k, m in MODES.items() if results[m]["detected"])
        for i, results in rows.items()
    }
    assert {p for p in patterns.values() if len(p) in (1, 2)} == set(CASES)
    reference_run.SPLITS = {"dev": 90}
    legacy = list(legacy_trials())
    selected = {t.key: t for t in legacy if t.key in {*CASES.values(), *ALL_MISSES}}
    selected["chess_choice"] = chess_choice()
    out = {
        "revision": REV,
        "split": "dev",
        "positive_patterns": {
            pattern or "000": n
            for pattern, n in sorted(Counter(patterns.values()).items())
        },
        "all_three_hit_in_frozen_baseline": sorted(
            i for i, p in patterns.items() if p == "ABC"
        ),
        "path_selection": "Shortest deterministically sorted word among registered matched findings of a hit mode. Product search receives only the normal mode payload. For a case without a hit, the evaluator replays its registered public word. A passive observer compares each real BFS pre-world/choice with direct replay, records its first-discovered parent chain, and checks the frozen packet and graded claims.",
        "scope": "Observations and explanations refer to the chosen word. State equality covers the candidate, optional reference and all monitor slots. A clean edition and registered truth are available to the evaluator only, except that C also receives the reference edition.",
        "cases": [],
    }
    with tempfile.TemporaryDirectory() as tmp:
        backend, rev = historical_backend(REV, Path(tmp))
        assert rev == REV
        sys.path.insert(0, str(backend))
        from rulebreak.dsl.compiler import compile_model
        from rulebreak.verify import semantic_v2 as api

        out["legacy_dev_registered_word_screen"] = registered_word_screen(
            api, legacy, rows
        )
        for pattern, ident in [*CASES.items(), *(("", i) for i in ALL_MISSES)]:
            assert patterns[ident] == pattern
            t, scored = selected[ident], rows[ident]
            models = [compile_model(x) for x in (t.candidate, t.reference)]
            words = [
                cl["word"]
                for row in scored.values()
                if row["detected"]
                for cl in row["claims"]
                if cl["matched"]
            ]
            word = (
                min(words, key=lambda w: (len(w), canonical(w)))
                if words
                else [
                    oracle_move(m, models[0].model.actors[0])
                    for m in t.baseline["witness"]
                ]
            )
            frames = replay_engines(models, word, t)
            modes = {
                letter: inspect_mode(
                    api,
                    t,
                    models,
                    mode,
                    word,
                    scored[mode],
                    packets[ident + "/" + mode],
                )
                for letter, mode in MODES.items()
            }
            out["cases"].append(
                {
                    "pattern": pattern or "000",
                    "case_note": CASE_NOTES[ident],
                    "id": ident,
                    "game": t.game,
                    "registered_truth": t.truth,
                    "moves": word,
                    "first_engine_difference_step": next(
                        (
                            f["step"]
                            for f in frames
                            if f["state_differences_reference_candidate"]
                            or f["allowed_reference_candidate"]
                            in ([True, False], [False, True])
                        ),
                        None,
                    ),
                    "first_registered_witness_step": next(
                        (
                            f["step"]
                            for f in frames
                            if [False, True]
                            in f["registered_truth_reference_candidate"]
                        ),
                        None,
                    ),
                    "direct_engine_frames": frames,
                    "modes": modes,
                }
            )
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

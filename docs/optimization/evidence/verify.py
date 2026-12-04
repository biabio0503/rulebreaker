"""Read-only replay of the public failure ledgers. Run with the checkout's Python."""

import gzip
import hashlib
import json
import sys
from collections import Counter, deque
from copy import deepcopy
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BENCH = ROOT / "benchmarks"
CAPTURES = ROOT / "docs/evidence/pre-optimization-baseline"
sys.path[:0] = [
    str(ROOT / "scripts"),
    str(BENCH / "v2"),
    str(BENCH),
    str(ROOT / "backend"),
]

import reference_run
from adjudicate import grade_trial, observation, typed
from eligibility import certificate, normalized
from historical_paths_audit import CheckedModel, measure
from opportunities import Machine, possible_b
from opportunities import audit as assess_opportunity
from oracle import Reference, expression
from panels import panel_trials
from reference_score import key
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.semantic_v2 import SemanticRequest, semantic_trace_findings
from score import flat, witness_matches
from summarize_public_baseline import audit_witnesses, graph_claim


def load_json(path):
    blob = path.read_bytes()
    return json.loads(gzip.decompress(blob) if path.suffix == ".gz" else blob)


def ledger(name, fields):
    records = {}
    for line in (HERE / f"{name}.jsonl").read_text().splitlines():
        row = json.loads(line)
        identity = tuple(row[k] for k in fields)
        assert identity not in records
        records[identity] = row
    return records


def restored(candidate, normal, paths):
    """Restore just the specified public edit sites in a private model copy."""
    model = deepcopy(candidate)
    for path in paths:
        target, source = model, normal
        *parents, leaf = path.split(".")
        for name in parents:
            if isinstance(target, list) and not name.isdigit():
                target = next(item for item in target if item["id"] == name)
                source = next(item for item in source if item["id"] == name)
            else:
                index = int(name) if isinstance(target, list) else name
                target, source = target[index], source[index]
        if isinstance(target, list):
            target[int(leaf)] = deepcopy(source[int(leaf)])
        elif leaf in source:
            target[leaf] = deepcopy(source[leaf])
        else:
            target.pop(leaf, None)
    return Reference(model)


def terminal(model, state, actor):
    return bool(expression(model.model.get("terminal", False), state[actor]))


def verify_warning(trial, mode, witness, row, claim, candidate, normal):
    word = witness["moves"]
    assert row["property"] == claim["property"] == witness["property_id"]
    assert row["witness"] == word and row["matched"] == claim["matched"]
    assert row["valid"] and claim["replayed"] and not row["exact_duplicate"]
    observed = observation(trial, witness, candidate, normal, mode)
    assert observed is not None
    expected, actual, fields = observed
    assert typed(row["expected"], expected) and typed(row["actual"], actual)
    assert not typed(expected, actual)
    env = candidate.assertions(word)
    reference_env = normal.assertions(word)
    for i, result in enumerate(row["truths"]):
        truth = trial.truth[i]
        shared = sorted(fields & normalized(truth))
        assert result["predicate"] == truth and result["overlap"] == shared
        assert result["candidate"] == bool(expression(truth, env))
        assert result["reference"] == bool(expression(truth, reference_env))
        assert result["changed_overlap"] == [
            f for f in shared if not typed(env.get(f), reference_env.get(f))
        ]
    if row["matched"]:
        return
    prefixes = [
        n
        for n in range(len(word) + 1)
        if any(
            candidate.check(word[:n], t) and not normal.check(word[:n], t)
            for t in trial.truth
        )
    ]
    assert row["target_prefixes"] == prefixes
    assert row["eliminating_edit_restorations"]
    for sites in row["eliminating_edit_restorations"]:
        assert set(sites) <= set(trial.edits)
        alternative = restored(candidate.model, normal.model, sites)
        _, accepted = alternative.replay(word)
        if not all(accepted[:-1]) or (
            witness["kind"] == "transition" and not accepted[-1]
        ):
            continue
        outcome = observation(trial, witness, alternative, normal, mode)
        assert outcome is None or typed(outcome[0], outcome[1])
    if mode != "reference":
        return

    positions, accepted = candidate.replay(word)
    normal_positions, _ = normal.replay(word)
    move = word[-1]
    actor = witness["actor"]
    if witness["kind"] == "permission":
        local, other = positions[-2], normal_positions[-2]

        def probe(model, state):
            return model.step(state, move)[1]
    else:
        assert witness["kind"] == "terminal"
        local, other = positions[-1], normal_positions[-1]

        def probe(model, state):
            return terminal(model, state, actor)

    swaps = row["state_swap"]
    assert typed(
        [
            probe(candidate, local),
            probe(normal, local),
            probe(candidate, other),
            probe(normal, other),
        ],
        [
            swaps[k]
            for k in (
                "candidate_on_candidate",
                "reference_on_candidate",
                "candidate_on_reference",
                "reference_on_reference",
            )
        ],
    )

    for proof in row["semantic_bridges"]:
        truth = trial.truth[0]
        assert expression(truth, env) and not expression(truth, reference_env)
        if "_reads_target_" in proof:
            field = proof.split("_reads_target_")[1]
            test = deepcopy(local)
            for player in test:
                test[player][field] = other[player][field]
            assert typed(probe(candidate, test), expected)
            assert not expression(
                truth, env | {field: normal_positions[-1][actor][field]}
            )
        elif proof == "allow_creates_target":
            assert accepted[-1] and typed(positions[-2], normal_positions[-2])
            assert trial.edits == [f"actions.{move['action']}.guard"]
            assert not expression(truth, positions[-2][actor])
        elif proof == "target_terminal_blocks_action":
            assert not expression(truth, env | {"terminal": False}) and terminal(
                candidate, local, actor
            )
            assert Reference(candidate.model | {"terminal": False}).step(local, move)[1]
        else:
            assert proof == "denied_only_escape" and not terminal(
                candidate, local, actor
            )
            assert not any(candidate.step(local, m)[1] for m in candidate.grounded())
            assert [m for m in normal.grounded() if normal.step(other, m)[1]] == [move]


def verify_miss(trial, mode, row):
    extra = row.get("followup", {})
    diagnostic = row["diag"]
    assert trial.truth == row["truth"]
    if mode == "v1":
        assert measure(trial.baseline) == diagnostic
        if diagnostic["accepted_witness_cases"]:
            candidate = Reference(yaml.safe_load(trial.candidate))
            normal = Reference(yaml.safe_load(trial.reference))
            word = row["truth_witness"]
            states, allowed = candidate.replay(word)
            assert len(word) <= 8 and all(allowed)
            assert any(
                witness_matches(
                    trial.baseline,
                    {
                        "kind": "invariant",
                        "rule": f"{actor}.invariant.{i}",
                        "moves": word,
                    },
                    candidate,
                    normal,
                    states,
                    allowed,
                )
                for actor in candidate.initial
                for i in range(len(candidate.model["invariants"]))
            )
        return
    if mode == "rules":
        assert certificate(trial) == diagnostic
    elif diagnostic["status"] in ("no_intersecting_obligation", "no_match_in_closure"):
        assert assess_opportunity(trial, mode) == diagnostic
    if "settled_writers" in extra:
        candidate, normal = [
            yaml.safe_load(s) for s in (trial.candidate, trial.reference)
        ]
        assert trial.edits == ["terminal"] and candidate["terminal"] is False
        assert normal["terminal"] == "settled"
        predicates = (
            candidate["invariants"]
            if mode == "rules"
            else [p["expect"] for p in trial.properties]
        )
        assert set.union(
            *(normalized(trial.truth[0]) & normalized(p) for p in predicates)
        ) == {"settled"}
        assert [
            e["value"]
            for a in candidate["actions"]
            for e in a["effects"]
            if e.get("set") == "settled"
        ] == [True]
    if "alt" in extra:
        word = [BoardMove(**m) for m in extra["alt"][0]["moves"]]
        findings = semantic_trace_findings(
            compile_model(trial.candidate),
            SemanticRequest.model_validate(trial.input(mode)["request"]),
            word,
            reference=compile_model(trial.reference) if mode == "reference" else None,
        )
        output = {
            "status": "CONFIRMED",
            "findings": [w.model_dump(mode="json") for w in findings],
        }
        assert grade_trial(
            trial, mode, output, {}, {"status": row["diag"]["status"]}, {}
        )["detected"]
    if "graph" in extra:
        model = Reference(yaml.safe_load(trial.candidate))
        machine = Machine(trial.candidate, list(model.grounded()), trial.truth[0])
        queue, seen = deque([(0, 0)]), {0}
        edges = deepest = 0
        while queue:
            node, depth = queue.popleft()
            deepest = max(depth, deepest)
            for choice, (child, allowed) in enumerate(machine.edges(node)):
                edges += 1
                if mode == "intent":
                    assert not possible_b(
                        trial, machine, node, child, choice, allowed, trial.properties
                    )
                else:
                    assert all(
                        expression(p, state)
                        for state in machine.positions[child].values()
                        for p in model.model["invariants"]
                    )
                if allowed and child not in seen:
                    seen.add(child)
                    queue.append((child, depth + 1))
        assert (len(seen), edges, deepest) == (
            extra["nodes"],
            extra["edges"],
            extra["max_depth"],
        )


def verify_states(trial, row):
    machine = CheckedModel(trial.candidate, "True")
    queue, seen, product_ids = deque([(0, 0)]), {0}, {}
    fringe = 0
    while queue:
        node, depth = queue.popleft()
        assert product_ids.setdefault(machine.product_states[node], node) == node
        if depth == 24:
            fringe += 1
            continue
        for child in machine.edges(node).values():
            if child not in seen:
                seen.add(child)
                queue.append((child, depth + 1))
    assert (len(seen), machine.checked_transitions, fringe) == (
        row["states"],
        row["steps"],
        row["unchecked_nodes_at_24"],
    )
    machine.edges.cache_clear()


def verify_public():
    case_key = ("panel", "split", "id", "mode")
    warnings = ledger("warnings", (*case_key, "raw_index"))
    misses = ledger("misses", case_key)
    causes = ledger("causes", case_key)
    transitions = ledger("transitions", ("id",))
    totals = Counter()
    for split, size in (("dev", 90), ("validation", 30)):
        # Restrict the loader before opening records.
        reference_run.SPLITS = {split: size}
        legacy = {t.key: t for t in panel_trials("legacy")}
        folder = CAPTURES / f"v1-{split}"
        raw = load_json(folder / "evidence.json.gz")
        for row in load_json(folder / "cases.json"):
            trial = legacy[row["id"]]
            candidate, normal = [
                Reference(yaml.safe_load(s)) for s in (trial.candidate, trial.reference)
            ]
            for w, claim in zip(raw[trial.key]["reports"], row["claims"], strict=True):
                states, allowed = candidate.replay(w["moves"])
                assert (
                    all(allowed)
                    and typed(states, flat(w["states"]))
                    and typed(allowed, w["allowed"])
                )
                if w["kind"] == "invariant":
                    actor, _, index = w["rule"].split(".")
                    assert not expression(
                        candidate.model["invariants"][int(index)], states[-1][actor]
                    )
                else:
                    assert graph_claim(candidate, w)
                assert (
                    bool(
                        witness_matches(
                            trial.baseline, w, candidate, normal, states, allowed
                        )
                    )
                    == claim["matched"]
                )
            identity = ("v1", split, trial.key, "v1")
            if row["detected"]:
                entry = causes.pop(identity)
                assert (entry["relation"] == "exact") == row["identified"]
            elif trial.truth:
                verify_miss(trial, "v1", misses.pop(identity))
            totals["predictions"] += 1
        new_trials = {t.key: t for t in panel_trials("new") if t.split == split}
        if split == "dev":
            assert new_trials["chess_edition_conflict"].input("rules") == new_trials[
                "chess_training_edition"
            ].input("rules")
        for panel, trials in (("crosswalk", legacy), ("v2", new_trials)):
            folder = CAPTURES / f"{panel}-{split}"
            freeze = load_json(folder / "freeze.json")
            assert (
                hashlib.sha256((folder / "raw.json.gz").read_bytes()).hexdigest()
                == freeze["raw_sha256"]
            )
            assert (
                hashlib.sha256((ROOT / "BENCHMARK_V2.md").read_bytes()).hexdigest()
                == freeze["contract_sha256"]
            )
            inputs = {
                f"{t.key}/{m}": t.input(m)
                for t in trials.values()
                for m in ("rules", "intent", "reference")
            }
            assert (
                hashlib.sha256(key(inputs).encode()).hexdigest()
                == freeze["input_sha256"]
            )
            raw = load_json(folder / "raw.json.gz")
            for row in load_json(folder / "rows.json.gz"):
                trial, mode = trials[row["id"]], row["mode"]
                identity = (panel, split, trial.key, mode)
                output = raw[f"{trial.key}/{mode}"]
                scored = grade_trial(
                    trial, mode, output, {}, {"status": row["eligibility"]}, {}
                )
                assert typed(scored, row)
                audit = audit_witnesses(trial, mode, output)
                totals.update(audit)
                totals["predictions"] += 1
                candidate, normal = [
                    Reference(yaml.safe_load(s))
                    for s in (trial.candidate, trial.reference)
                ]
                findings = [
                    (i, w)
                    for i, w in enumerate(output["findings"])
                    if w["certainty"] == "CONFIRMED"
                ]
                for (i, w), claim in zip(findings, row["claims"], strict=True):
                    entry = warnings.pop((*identity, i))
                    verify_warning(trial, mode, w, entry, claim, candidate, normal)
                    totals["target_hits"] += bool(claim["matched"])
                if row["detected"]:
                    entry = causes.pop(identity)
                    assert entry["target"] == sorted(trial.edits)
                    assert entry["reported"] == sorted(
                        {
                            p
                            for c in row["claims"]
                            if c["matched"]
                            for p in c["locations"]
                        }
                    )
                    assert (entry["relation"] == "exact") == row["cause"]
                elif trial.truth:
                    verify_miss(trial, mode, misses.pop(identity))
                if (trial.key,) in transitions:
                    verify_states(trial, transitions.pop((trial.key,)))
    assert not any((warnings, misses, causes, transitions))
    keys = ("predictions", "explained", "target_hits", "executed", "frame_matches")
    assert tuple(totals[k] for k in keys) == (516, 235, 104, 476, 2260)
    print({k: totals[k] for k in keys})


if __name__ == "__main__":
    verify_public()

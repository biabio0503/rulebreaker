"""Trace the two legacy public dev C regressions and measure a diagnostic ablation."""

import gzip
import hashlib
import importlib.util
import inspect
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "v2-public"
ORIGINAL = PREVIOUS / "before-1" / "crosswalk-dev"
EXPANDED = HERE / "expanded"
spec = importlib.util.spec_from_file_location(
    "policy_ablation", PREVIOUS / "policy-ablation.py"
)
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)
from adjudicate import grade_trial, observation, summarize
from eligibility import normalized
from oracle import Reference
from panels import legacy_trials
from reference_score import key

REV = "92a1eb4c6536f0d87f421806704159f1b3e04597"


def read(path):
    return json.loads(
        gzip.decompress(path.read_bytes())
        if path.suffix == ".gz"
        else path.read_bytes()
    )


def frozen(folder, revision_key, file_name="raw.json.gz"):
    meta = read(folder / "freeze.json")
    assert meta[revision_key] == REV
    assert (
        hashlib.sha256((folder / file_name).read_bytes()).hexdigest()
        == meta["raw_sha256"]
    )
    return read(folder / file_name)


def score(case, packet):
    return grade_trial(case, "reference", packet, {}, {"status": "not_applicable"}, {})


def diagnostic_worker(tmp, cases):
    # Change only the return disposition in a disposable exported backend. The
    # same counterfactual dependency test still runs and records its metadata.
    backend, rev = policy.historical_backend(REV, tmp)
    assert rev == REV
    location = backend / "rulebreak/verify/semantic_reference.py"
    old = location.read_text()
    before = "self.related.setdefault(label, keys)\n        return True"
    after = "self.related.setdefault(label, keys)\n        return False"
    assert old.count(before) == 1
    location.write_text(old.replace(before, after))
    empty = tmp / "empty"
    empty.mkdir()
    packets = dict(
        policy.capture.worker((i, c.input("reference"), backend, empty))
        for i, c in cases.items()
    )
    assert len(packets) == len(cases) == 90 and all(
        "findings" in p for p in packets.values()
    )
    # Freeze all 90 before the independent registered scorer reads any output.
    packed = gzip.compress(policy.capture.canonical(packets), mtime=0)
    path = tmp / "protected.json.gz"
    path.write_bytes(packed)
    stable = {
        i: {k: v for k, v in p.items() if k not in ("elapsed_ms", "rss_bytes")}
        for i, p in packets.items()
    }
    return read(path), {
        "original_source_sha256": hashlib.sha256(old.encode()).hexdigest(),
        "diagnostic_source_sha256": hashlib.sha256(location.read_bytes()).hexdigest(),
        "edit": [before, after],
        "stable_packet_sha256": hashlib.sha256(
            policy.capture.canonical(stable)
        ).hexdigest(),
        "worker": "benchmarks/v2/worker.py; identical 3s search, 18s process timeout, 512 MiB RSS checks",
    }


def matching_word(row):
    return next((cl["property"], cl["word"]) for cl in row["claims"] if cl["matched"])


def compact(w):
    return {
        k: w[k]
        for k in (
            "property_id",
            "actor",
            "expected",
            "actual",
            "certainty",
            "moves",
            "first_violation_step",
        )
    }


def claim_records(trial, packet):
    row = score(trial, packet)
    c, r = [Reference(yaml.safe_load(s)) for s in (trial.candidate, trial.reference)]
    records = []
    for w in packet["findings"]:
        item = compact(w)
        claim = next(
            (
                x
                for x in row["claims"]
                if x["property"] == w["property_id"] and x["word"] == w["moves"]
            ),
            None,
        )
        item["registered_claim"] = (
            {k: claim[k] for k in ("replayed", "oracle_supported", "matched")}
            if claim
            else None
        )
        if claim:
            _, _, fields = observation(trial, w, c, r, "reference")
            item["registered_field_intersection"] = [
                sorted(fields & normalized(t)) for t in trial.truth
            ]
        records.append(item)
    return records


def observed_run(
    api, candidate, reference, trial, word, target, frozen_packet, preserve
):
    req = api.SemanticRequest.model_validate(trial.input("reference")["request"])
    machine = api._Machine(candidate, req, reference)
    choices = {ch.candidate: ch for ch in machine.choices}
    moves = [
        api.Move(m["actor"], m["action"], tuple(m["params"].items())) for m in word
    ]
    members, direct = [], []
    world, _ = machine.initial()
    for index, move in enumerate(moves):
        choice = choices[move]
        members.append((world, choice))
        cs, rs = (
            machine.c.step(world[0], move),
            machine.edition.r.step(world[1], choice.reference),
        )
        frames = {}
        for actor in machine.c.actors:
            cv, rv = (
                machine.c.snapshot(cs.after, actor),
                machine.edition.r.snapshot(rs.after, actor),
            )
            for name in cv["state"]:
                if key(cv["state"][name]) != key(rv["state"][name]):
                    frames[f"state.{name}[{actor}]"] = [
                        rv["state"][name],
                        cv["state"][name],
                    ]
        allowed = [rs.allowed, cs.allowed]
        terminal = [
            machine.edition.r.terminal(rs.after, rs.move.actor),
            machine.c.terminal(cs.after, cs.move.actor),
        ]
        direct.append(
            {
                "step": index + 1,
                "action": move.action,
                "allowed": allowed,
                "reason": [rs.reason, cs.reason],
                "terminal": terminal,
                "state_differences": frames,
            }
        )
        world, _ = machine.step(world, choice)
        assert world is not None or index == len(moves) - 1

    active = {"attempt": 0, "target_step": None}
    bfs_steps, decisions, attachments, attributions = [], [], [], []
    original = api.EditionCheck.record_downstream

    def folding(self, w, cs, rs, cm, rm):
        matched = original(self, w, cs, rs, cm, rm)
        if active["target_step"] is not None and w.kind in {"permission", "terminal"}:
            fields = self.decision_inputs(w, cs, rs, cm, rm, required_only=True)
            values = {}
            for field in fields:
                cv = self.c.snapshot(cs, field.actor)
                rv = self.r.snapshot(rs, field.reference_actor)
                assert field.key.startswith("state.")  # selected public dev witnesses
                values[field.key] = [
                    rv["state"][field.reference],
                    cv["state"][field.candidate],
                ]
            swapped_decisions = None
            if matched:
                full = self.swapped_inputs(cs, rs, w.actor, None, True)
                assert full is not None
                cstate, rstate, _ = full
                if w.kind == "terminal":
                    swapped_decisions = [
                        self.r.terminal(rstate, self.r_actor[w.actor]),
                        self.c.terminal(cstate, w.actor),
                    ]
                else:
                    swapped_decisions = [
                        self.r.step(rstate, rm.move).allowed,
                        self.c.step(cstate, cm.move).allowed,
                    ]
                assert swapped_decisions == [w.actual, w.expected]
            decisions.append(
                {
                    "after_swapping_required_values_reference_candidate": swapped_decisions,
                    "attempt": active["attempt"],
                    "step": active["target_step"],
                    "observable": w.property_id,
                    "expected": w.expected,
                    "actual": w.actual,
                    "required": w.observed["edition_requirement"],
                    "swapped_required_inputs": values,
                    "original_fold_decision": matched,
                    "filtered_before_save": matched and not preserve,
                }
            )
        return matched and not preserve

    class Observer(api._Machine):
        def initial(self):
            start, facts = super().initial()
            self.paths = {start: ()}
            return start, facts

        def step(self, before, choice):
            active["attempt"] += 1
            history = self.paths[before]
            active["target_step"] = None
            for i, pair in enumerate(members):
                if pair == (before, choice):
                    active["target_step"] = i + 1
                    break
            after, facts = super().step(before, choice)
            if active["target_step"] is not None:
                i = active["target_step"]
                bfs_steps.append(
                    {
                        "step": i,
                        "attempt": active["attempt"],
                        "exact_bfs_prefix": history == tuple(moves[: i - 1]),
                        "bfs_prefix": [
                            api.BoardMove.of(m).model_dump() for m in history
                        ],
                        "observables_passed_to_save": [w.property_id for w in facts],
                        "required_before_save": {
                            w.property_id: w.observed["edition_requirement"]
                            for w in facts
                        },
                    }
                )
            active["target_step"] = None
            if after is not None and after not in self.paths:
                self.paths[after] = history + (choice.candidate,)
            return after, facts

        def attach(self, w, history, context=None):
            before = self.remaining_evidence
            result = super().attach(w, history, context)
            attachments.append(
                {
                    "attempt": active["attempt"],
                    "property": w.property_id,
                    "word": [ch.candidate.action for ch in history],
                    "cells_before": before,
                    "cells_after": self.remaining_evidence,
                }
            )
            return result

        def attribute(self, w):
            result = super().attribute(w)
            attributions.append(
                {
                    "property": w.property_id,
                    "word": [m.action for m in w.moves],
                    "causes": [loc.path for loc in result.causes],
                }
            )
            return result

    with (
        patch.object(api, "_Machine", Observer),
        patch.object(api.EditionCheck, "record_downstream", folding),
    ):
        run = api.verify_semantic(candidate, req, reference=reference).model_dump(
            mode="json"
        )
    assert len(bfs_steps) == len(word) and all(s["exact_bfs_prefix"] for s in bfs_steps)
    assert active["attempt"] == run["transitions"]
    comparable = {
        k: v for k, v in frozen_packet.items() if k not in ("elapsed_ms", "rss_bytes")
    }
    assert all(run[k] == v for k, v in comparable.items())
    grader = score(trial, run)
    return {
        "direct_engine_replay_reference_candidate": direct,
        "target_observable": target,
        "bfs": bfs_steps,
        "downstream": decisions,
        "evidence_attachment": attachments,
        "post_search_attribution": attributions,
        "retained": claim_records(trial, run),
        "registered_hit": grader["detected"],
        "dependencies": run["dependent_observations"],
        "status": {
            k: run[k]
            for k in ("states", "transitions", "reason", "status", "search_extent")
        },
    }


def source_locations(api):
    def at(function, fragment):
        source, start = inspect.getsourcelines(function)
        offset = next(i for i, line in enumerate(source) if fragment in line)
        path = Path(inspect.getsourcefile(function))
        if "backend" in path.parts:
            path = Path(*path.parts[path.parts.index("backend") :])
        else:
            path = path.relative_to(ROOT)
        return f"{path}:{start + offset}"

    return {
        "decision_input_swap_check": at(
            api.EditionCheck.decision_inputs, "return fields if self.reverses("
        ),
        "record_downstream": at(
            api.EditionCheck.record_downstream, "self.related.setdefault(label, keys)"
        ),
        "fold_terminal_before_save": at(
            api.EditionCheck.compare, "if w and not self.record_downstream("
        ),
        "fold_permission_before_save": at(api._Machine.step, "diff = None"),
        "bfs_attempt": at(
            api.verify_semantic, "after, matches = machine.step(world, choice)"
        ),
        "attachment": at(api.verify_semantic, "found[key] = machine.attach("),
        "evidence_cell_limit": at(
            api._Machine.attach, "if needed > self.remaining_evidence:"
        ),
        "post_search_attribution": at(
            api.verify_semantic, "ordered = [machine.attribute("
        ),
        "registered_target_attribution": at(
            grade_trial, "overlapping = normalized(truth) & obs[2]"
        ),
    }


def main():
    policy.reference_run.SPLITS = {"dev": 90}
    old = {t.key: t for t in legacy_trials()}
    new = {t.key: t for t in policy.inputs()}
    before = {
        i.removesuffix("/reference"): p
        for i, p in frozen(ORIGINAL, "requested_revision").items()
        if i.endswith("/reference")
    }
    expanded = frozen(EXPANDED, "revision")
    assert (
        policy.capture.sha(
            policy.capture.canonical({i: c.input("reference") for i, c in new.items()})
        )
        == read(EXPANDED / "freeze.json")["input_sha256"]
    )
    assert set(old) == set(new) == set(before) == set(expanded)
    with tempfile.TemporaryDirectory() as tmp:
        packages = Path(tmp)
        protected, notes = diagnostic_worker(packages / "ablation", new)
        backend, revision = policy.historical_backend(REV, packages / "baseline")
        assert revision == REV
        sys.path.insert(0, str(backend))
        from rulebreak.dsl.compiler import compile_model
        from rulebreak.verify import semantic_v2 as api

        rows = {
            mode: {i: score(cases[i], packet) for i, packet in capture.items()}
            for mode, cases, capture in (
                ("original", old, before),
                ("expanded", new, expanded),
                ("keep_explicit", new, protected),
            )
        }
        losses = sorted(
            i
            for i in old
            if rows["original"][i]["detected"] and not rows["expanded"][i]["detected"]
        )
        assert losses == sorted(read(EXPANDED / "result.json")["changes"]["lost"])
        results = {}
        for mode, group in rows.items():
            stats = summarize(list(group.values()), False)
            results[mode] = {
                k: stats[k]
                for k in ("all_recall", "normal_fpr", "finding_precision", "replay")
            }
            for against, base in rows.items():
                if mode == against:
                    continue
                results[mode]["versus_" + against] = {
                    k: sorted(
                        i
                        for i in old
                        if (group[i]["detected"], base[i]["detected"]) == pair
                    )
                    for k, pair in (("new", (True, False)), ("lost", (False, True)))
                }

        def confirmed(packet):
            return Counter(
                hashlib.sha256(policy.capture.canonical(w)).hexdigest()
                for w in packet["findings"]
                if w["certainty"] == "CONFIRMED"
            )

        preservation = {}
        for name, packets in (("expanded", expanded), ("keep_explicit", protected)):
            retained = total = 0
            missing = []
            for i, original in before.items():
                previous = confirmed(original)
                current = confirmed(packets[i])
                total += previous.total()
                retained += (previous & current).total()
                missing.extend(
                    {"id": i, "witness_sha256": h}
                    for h in (previous - current).elements()
                )
            preservation[name] = {
                "original_confirmed_full_packets": total,
                "verbatim_retained": retained,
                "missing": missing,
            }
        details = []
        for ident in losses:
            candidate, reference = [
                compile_model(s) for s in (old[ident].candidate, old[ident].reference)
            ]
            prop, word = matching_word(rows["original"][ident])
            variants = {
                mode: observed_run(
                    api, candidate, reference, trial, word, prop, packet, keep
                )
                for mode, trial, packet, keep in (
                    ("original", old[ident], before[ident], False),
                    ("expanded", new[ident], expanded[ident], False),
                    ("keep_explicit", new[ident], protected[ident], True),
                )
            }
            baseline_steps = variants["original"]["bfs"]
            expanded_steps = variants["expanded"]["bfs"]
            first_input_effect = next(
                s
                for b, s in zip(baseline_steps, expanded_steps, strict=True)
                if b["required_before_save"] != s["required_before_save"]
            )
            first_drop = next(
                d
                for d in variants["expanded"]["downstream"]
                if d["observable"] == prop and d["filtered_before_save"]
            )
            assert (
                variants["keep_explicit"]["registered_hit"]
                and not variants["expanded"]["registered_hit"]
            )
            assert all(
                v["status"]["states"] == variants["original"]["status"]["states"]
                and v["status"]["transitions"]
                == variants["original"]["status"]["transitions"]
                for v in variants.values()
            )
            details.append(
                {
                    "first_policy_effect_on_path": {
                        "step": first_input_effect["step"],
                        "attempt": first_input_effect["attempt"],
                    },
                    "first_missing_registered_observation": first_drop,
                    "id": ident,
                    "game": old[ident].game,
                    "truth": old[ident].truth,
                    "original_selected_word": word,
                    "original_policy": old[ident].policy,
                    "expanded_policy": new[ident].policy,
                    "runs": variants,
                }
            )
        print(
            json.dumps(
                {
                    "revision": REV,
                    "public_split": "legacy-dev",
                    "ablation": notes,
                    "source_locations_at_revision": source_locations(api),
                    "metrics": results,
                    "full_original_witness_preservation": preservation,
                    "losses": details,
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

"""Direct replay and optimistic reachability on public legacy development misses.

Run from any directory with the checkout's Python:
    python docs/evidence/v2-public/oracle/audit.py <new-output.json>

Products receive the candidate and their mode's authorized inputs. The evaluator
uses the normal edition and registered condition to audit an attributed hit.
The move alphabet is the union of both editions' grounded moves. The search
admits either cycle truth value for each edition even if impossible.
It also tests repeated state observations on a final refused attempt. A negative
result under those relaxations excludes an endpoint exposing a violation of
the supplied obligations on this panel. A transition obligation applies to an
accepted move. A refusal alone cannot establish a failed postcondition.
"""

import argparse
import gzip
import hashlib
import json
import sys
import tempfile
from collections import Counter, deque
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
REVISION = "92a1eb4c6536f0d87f421806704159f1b3e04597"
BENCH = ROOT / "benchmarks"
sys.path[:0] = [str(BENCH / "v2"), str(BENCH)]

import reference_run
from adjudicate import grade_trial
from eligibility import names, normalized
from opportunities import Machine, possible_b
from oracle import Reference, expression, move
from panels import legacy_trials
from reference_score import key

MODES = ("rules", "intent", "reference")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def public_inputs():
    # legacy_trials calls reference_run.records. Set the split before it can
    # open any files, not after the generator has built the combined corpus.
    reference_run.SPLITS = {"dev": 90}
    trials = list(legacy_trials())
    assert len(trials) == 90 and all(t.split == "dev" for t in trials)
    capture = ROOT / "docs/evidence/v2-public/before-1/crosswalk-dev"
    proof = json.loads((capture / "freeze.json").read_bytes())
    assert proof["split"] == "dev" and proof["panel"] == "legacy"
    assert proof["requested_revision"] == REVISION
    packet = (capture / "raw.json.gz").read_bytes()
    assert sha(packet) == proof["raw_sha256"]
    raw = json.loads(gzip.decompress(packet))
    inputs = {t.key + "/" + m: t.input(m) for t in trials for m in MODES}
    assert (
        len(inputs) == proof["count"]
        and sha(canonical(inputs)) == proof["input_sha256"]
    )
    rows = json.loads(gzip.decompress((capture / "rows.json.gz").read_bytes()))
    assert len(rows) == len(inputs) and all(row["split"] == "dev" for row in rows)
    assert {(r["id"], r["mode"]) for r in rows} == {
        (t.key, m) for t in trials for m in MODES
    }
    rows = {(r["id"], r["mode"]): r for r in rows}
    for trial in trials:
        for mode in MODES:
            row = rows[trial.key, mode]
            fresh = grade_trial(
                trial,
                mode,
                raw[f"{trial.key}/{mode}"],
                {},
                {"status": row["eligibility"]},
                {},
            )
            assert (
                fresh["detected"] == row["detected"]
                and fresh["claims"] == row["claims"]
            )
    return proof, trials, rows


def properties(trial, mode):
    model = yaml.safe_load(trial.candidate)
    assert len(model["actors"]) == 1 and all(
        not a.get("params") for a in model["actions"]
    )
    if mode == "rules":
        return [
            {"id": f"invariant_{i}", "kind": "invariant", "expect": expr}
            for i, expr in enumerate(model.get("invariants", []))
        ]
    props = trial.properties
    for p in props:
        assert p["kind"] in ("transition", "invariant", "resource_conservation")
        assert p.get("balance", 0) == 0 and not p.get("weights") and not p.get("params")
    return props


def close_candidate(trial, mode, choices, props):
    c = Machine(trial.candidate, choices, "False")
    q = deque([(0, 0)])
    seen = {0}
    edges = 0
    depth = 0
    violations = bool(possible_b(trial, c, 0, 0, None, False, props))
    while q:
        a, d = q.popleft()
        depth = max(depth, d)
        for mi, (x, ok) in enumerate(c.edges(a)):
            edges += 1
            violations |= bool(possible_b(trial, c, a, x, mi, ok, props))
            if ok and x not in seen:
                seen.add(x)
                q.append((x, d + 1))
    return {
        "states": len(seen),
        "edges": edges,
        "maximum_shortest_distance": depth,
        "any_violated_supplied_obligation": violations,
    }


def assess(trial, mode):
    (truth,) = trial.truth
    target = normalized(truth)
    assert "steps" not in names(truth)
    cr, rr = [Reference(yaml.safe_load(s)) for s in (trial.candidate, trial.reference)]
    choices = list({key(m): m for ref in (cr, rr) for m in ref.grounded()}.values())
    c, r = [Machine(s, choices, truth) for s in (trial.candidate, trial.reference)]
    props = properties(trial, mode)
    req = trial.policy.get("required", [])
    assert not set(req) - {"permission", "terminal", "reward"} and not trial.policy.get(
        "allowed"
    )
    if mode == "reference":
        fields = ({"allowed", "action"} if "permission" in req else set()) | (
            set(req) - {"permission"}
        )
    else:
        fields = set().union(
            *(
                set(p["fields"]) if "fields" in p else normalized(p["expect"])
                for p in props
            )
        )
    history = "cycle" in names(truth)
    result = {
        "id": trial.key,
        "game": trial.game,
        "mode": mode,
        "cycle_in_target": history,
        "observable_target_intersection": sorted(target & fields),
    }
    if not target & fields:
        result["status"] = "disjoint"
        return result
    optimistic_hits = Counter()

    def inspect(a, b, x, y, mi, oa, ob, depth):
        if mode == "reference":
            observations = []
            if mi is not None and oa != ob and "permission" in req:
                observations.append(
                    ("common_prefix", "permission", {"allowed", "action"})
                )
            # On the last attempted action we include the much more permissive
            # sensitivity check: retain a pre-existing post-state difference even
            # after one or BOTH sides refuse. Never extend that unaligned prefix.
            classification = (
                "common_prefix"
                if mi is None or oa and ob
                else "post_refusal_sensitivity"
            )
            if "terminal" in req and c.end(x) != r.end(y):
                observations.append((classification, "terminal", {"terminal"}))
            if (
                "reward" in req
                and c.positions[x][c.row]["reward"] != r.positions[y][r.row]["reward"]
            ):
                observations.append((classification, "reward", {"reward"}))
        else:
            observations = [
                ("common_prefix", p, fs)
                for p, fs in possible_b(trial, c, a, x, mi, oa, props)
            ]
            if mi is not None and not oa:
                # Only already-failed state obligations, never treat refusal as
                # completing a promised transition / violating a promised update.
                for p in props:
                    if p["kind"] == "invariant":
                        observations += [
                            ("post_refusal_sensitivity", pid, fs)
                            for pid, fs in possible_b(trial, c, a, x, mi, True, [p])
                        ]
        if not observations:
            return
        ce = c.env(a, x, mi, oa, depth, ())
        re = r.env(b, y, mi, ob, depth, ())
        for category, prop, read in observations:
            for cov in [False, True] if history else [False]:
                for rov in [False, True] if history else [False]:
                    ca, ra = ce | {"cycle": cov}, re | {"cycle": rov}
                    connected = any(
                        key(ca.get(f)) != key(ra.get(f)) for f in target & read
                    )
                    if (
                        connected
                        and expression(truth, ca)
                        and not expression(truth, ra)
                    ):
                        optimistic_hits[category] += 1

    horizon = False
    visited = {(0, 0)}
    q = deque([(0, 0, 0)])
    n = 0
    inspect(0, 0, 0, 0, None, False, False, 0)
    while q:
        a, b, d = q.popleft()
        for i, ((x, oa), (y, ob)) in enumerate(
            zip(c.edges(a), r.edges(b), strict=True)
        ):
            legal = oa and (mode != "reference" or ob)
            if d == 24:
                if legal and (x, y) not in visited:
                    horizon = True
                continue
            n += 1
            inspect(a, b, x, y, i, oa, ob, d + 1)
            if legal and (x, y) not in visited:
                visited.add((x, y))
                q.append((x, y, d + 1))
    result.update(
        status="depth" if horizon else "closed",
        states=len(visited),
        checked_choices=n,
        optimistic_hits=dict(optimistic_hits),
    )
    if horizon and mode != "reference":
        result["unlimited_candidate_closure"] = close_candidate(
            trial, mode, choices, props
        )
    return result


def replay_registered(trial, mode, candidate, normal, word):
    from rulebreak.verify.board_types import BoardMove
    from rulebreak.verify.semantic_v2 import SemanticRequest, semantic_trace_findings

    contract = SemanticRequest.model_validate(trial.input(mode)["request"])
    try:
        witnesses = semantic_trace_findings(
            candidate,
            contract,
            [BoardMove(**m) for m in word],
            reference=normal if mode == "reference" else None,
        )
    except ValueError as error:
        return {"replay_error": str(error), "matched": False}
    packet = {
        "status": "CONFIRMED"
        if any(w.certainty == "CONFIRMED" for w in witnesses)
        else "BOUNDED_NO_FINDING",
        "findings": [w.model_dump(mode="json") for w in witnesses],
    }
    grade = grade_trial(trial, mode, packet, {}, {"status": "unadjudicated"}, {})
    return {
        "findings": [
            {"property": w.property_id, "certainty": w.certainty} for w in witnesses
        ],
        "matched": grade["detected"],
    }


def diagnose(trials, rows, backend):
    import rulebreak
    from rulebreak.dsl.compiler import compile_model

    assert Path(rulebreak.__file__).resolve().is_relative_to(backend.resolve())
    observations = []
    for trial in trials:
        if not trial.truth:
            continue
        candidate, normal = [
            compile_model(text) for text in (trial.candidate, trial.reference)
        ]
        c, r = [
            Reference(yaml.safe_load(text))
            for text in (trial.candidate, trial.reference)
        ]
        word = [move(raw, c.default) for raw in trial.baseline["witness"]]
        _, allowed = c.replay(word)
        _, permissions = r.replay(word)
        (truth,) = trial.truth
        assert c.check(word, truth) and not r.check(word, truth)
        # Assertions include terminal, deadlock and cycle, which can differ
        # while both editions have identical scalar state and permission.
        for first in range(len(word) + 1):
            prefix = word[:first]
            left, right = c.assertions(prefix), r.assertions(prefix)
            if key(left) != key(right):
                break
        else:
            raise AssertionError(
                "The registered predicate distinguishes identical frames."
            )
        divergence = {
            "step": first,
            "move": word[first - 1] if first else None,
            "candidate_allowed": allowed[first - 1] if first else None,
            "reference_allowed": permissions[first - 1] if first else None,
            "field_differences": [
                {"field": field, "candidate": value, "reference": right[field]}
                for field, value in left.items()
                if key(value) != key(right[field])
            ],
        }
        for mode in MODES:
            if rows[trial.key, mode]["detected"]:
                continue
            observed = assess(trial, mode)
            observed["registered_replay"] = {
                "word": word,
                "first_divergence": divergence,
                "final_decisions": [allowed[-1], permissions[-1]],
                "target_true_only_in_candidate": True,
                **replay_registered(trial, mode, candidate, normal, word),
            }
            observations.append(observed)
    return observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output file.")
    proof, trials, rows = public_inputs()
    # Import the historical product before the worktree product is ever on sys.path.
    # panels imports reference_run, which inserts benchmarks at the path head.
    from run import code_hash, historical_backend

    with tempfile.TemporaryDirectory() as tmp:
        backend, revision = historical_backend(REVISION, Path(tmp))
        assert revision == REVISION and code_hash(backend) == proof["backend_sha256"]
        sys.path.insert(0, str(backend))
        findings = diagnose(trials, rows, backend)
    summary = {}
    for m in MODES:
        rs = [r for r in findings if r["mode"] == m]
        summary[m] = {
            "misses": len(rs),
            "by_conclusion": dict(Counter(r["status"] for r in rs)),
            "registered_trace_matches": sum(
                r["registered_replay"]["matched"] for r in rs
            ),
            "optimistic_matching_edges": sum(
                sum(r.get("optimistic_hits", {}).values()) for r in rs
            ),
            "bounded_pair_states": sum(r.get("states", 0) for r in rs),
            "bounded_choices_checked": sum(r.get("checked_choices", 0) for r in rs),
            "cycle_targets": dict(
                Counter(r["status"] for r in rs if r["cycle_in_target"])
            ),
            "depth_limited_with_any_obligation_violation_in_full_candidate_graph": sum(
                r["unlimited_candidate_closure"]["any_violated_supplied_obligation"]
                for r in rs
                if "unlimited_candidate_closure" in r
            ),
        }
    result = {
        "version": revision,
        "scope": "public legacy development only",
        "input_sha256": proof["input_sha256"],
        "backend_sha256": proof["backend_sha256"],
        "baseline_reports_sha256": proof["raw_sha256"],
        "panel_counts": {
            "games": len({t.game for t in trials}),
            "trials": len(trials),
            "baseline_reports_independently_regraded": len(rows),
            "missed_positive_trial_modes": len(findings),
        },
        "status_definitions": {
            "disjoint": "No field in the registered condition can be attributed to the supplied observations.",
            "closed": "The paired-state graph closes within 24 moves under the checked prefix policy.",
            "depth": "The paired-state graph has successors beyond depth 24. Check the separate complete candidate graph for any supplied obligation violation.",
        },
        "summary": summary,
        "cases": findings,
    }
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

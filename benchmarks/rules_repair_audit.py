"""Grade already-frozen rules-only repair proposals without invoking the product."""

import argparse
import gzip
import hashlib
import json
from collections import Counter, deque
from pathlib import Path

import yaml
from oracle import Reference
from reference_repair_run import check_protected
from reference_run import HERE, SPLITS, archive, records, sha
from reference_score import frame, independent_distance, key
from score import assess_candidate


def new_regression(clean, old, fixed):
    """Check original agreements including terminal decisions, then all union paths."""
    oracles = clean, old, fixed
    moves = {key(m): m for o in oracles for m in o.grounded()}
    initial = tuple(o.initial for o in oracles)
    queue = deque([(initial, 0)])
    seen = {key(initial)}
    horizon = False
    while queue:
        states, depth = queue.popleft()
        observations = [key(frame(o, s)) for o, s in zip(oracles, states, strict=True)]
        if observations[0] == observations[1] and observations[0] != observations[2]:
            return True, "difference"
        if depth == 8:
            horizon = True
            continue
        for m in moves.values():
            after = [o.step(s, m) for o, s in zip(oracles, states, strict=True)]
            comparisons = [
                (key(frame(o, p)), ok)
                for o, (p, ok) in zip(oracles, after, strict=True)
            ]
            if comparisons[0] == comparisons[1] and comparisons[0] != comparisons[2]:
                return True, "difference"
            following = tuple(p for p, _ in after)
            identity = key(following)
            if any(ok for _, ok in after) and identity not in seen:
                if len(seen) >= 12000:
                    return None, "state_limit"
                seen.add(identity)
                queue.append((following, depth + 1))
    return False, "depth_limit" if horizon else "closure"


def inspect(case, output, original_row, checks):
    cid = case["id"]
    source = (HERE / "mutations" / (cid + ".yaml")).read_bytes()
    if sha(source) != case["sha256"]:
        raise ValueError("Frozen case source digest mismatch")
    old = Reference(yaml.safe_load(source))
    clean = Reference(
        yaml.safe_load((HERE / "games" / case["game"] / "model.yaml").read_bytes())
    )
    candidates = []
    for cand, original in zip(
        output["candidates"], original_row["repairs"], strict=True
    ):
        fixed = Reference(yaml.safe_load(cand["source"]))
        equivalent, old_regression, completed = assess_candidate(clean, old, fixed)
        if original != {
            "eligible": cand["eligible"],
            "complete": completed,
            "equivalent": equivalent,
            "collateral": old_regression,
        }:
            raise ValueError("Historical independent grade mismatch")
        repaired_before = (
            equivalent
            and completed
            and cand["eligible"]
            and output["status"] == "COMPLETE"
        )
        distance, reason = independent_distance(fixed, clean)
        protected = [check_protected(fixed, clean, c) for c in checks]
        assert len(protected) == 5
        reg, reg_reason = new_regression(clean, old, fixed)
        ceases = not fixed.check(case["witness"], case["check"])
        strict = (
            repaired_before
            and not old_regression
            and distance is None
            and reason in {"closure", "depth_limit"}
            and reg is False
            and ceases
            and all(protected)
        )
        candidates.append(
            {
                "digest": cand["digest"],
                "eligible": cand["eligible"],
                "historical": repaired_before,
                "reference_distance": distance,
                "reference_status": reason,
                "old_regression": old_regression,
                "regression": reg,
                "regression_status": reg_reason,
                "original_assertion_ceases": ceases,
                "goldens": protected,
                "strict": strict,
            }
        )
    if original_row["repaired"] != any(c["historical"] for c in candidates):
        raise ValueError("Case-level historical result changed")
    return {
        "id": cid,
        "split": case["split"],
        "role": case["role"],
        "status": output["status"],
        "candidates": candidates,
    }


def summarize(rows):
    positives = [r for r in rows if r["role"] == "mutant"]
    controls = [r for r in rows if r["role"] == "control"]
    cands = [c for r in positives for c in r["candidates"]]
    return {
        "mutants": len(positives),
        "controls": len(controls),
        "mutants_with_proposal": sum(bool(r["candidates"]) for r in positives),
        "controls_with_proposal": sum(bool(r["candidates"]) for r in controls),
        "historical_mutants": sum(
            any(c["historical"] for c in r["candidates"]) for r in positives
        ),
        "strict_mutants": sum(
            any(c["strict"] for c in r["candidates"]) for r in positives
        ),
        "mutant_candidates": len(cands),
        "historical_candidates": sum(c["historical"] for c in cands),
        "strict_candidates": sum(c["strict"] for c in cands),
        "condition_ceases_candidates": sum(
            c["original_assertion_ceases"] for c in cands
        ),
        "all_goldens_candidates": sum(all(c["goldens"]) for c in cands),
        "goldens_passed": sum(sum(c["goldens"]) for c in cands),
        "goldens_total": sum(len(c["goldens"]) for c in cands),
        "historical_new_regressions": sum(c["old_regression"] for c in cands),
        "terminal_inclusive_new_regressions": sum(
            c["regression"] is True for c in cands
        ),
        "inconclusive": sum(
            c["regression"] is None
            or c["reference_status"] in {"state_limit", "timeout"}
            for c in cands
        ),
        "reference_status": dict(Counter(c["reference_status"] for c in cands)),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, default=HERE / "results/board-iteration3")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    inputs = args.directory
    out = args.out or inputs
    out.mkdir(parents=True, exist_ok=True)
    raw_bytes = (inputs / "evidence.json.gz").read_bytes()
    outputs = json.loads(gzip.decompress(raw_bytes))
    source_info = json.loads((inputs / "summary.json").read_bytes())
    prior = {r["id"]: r for r in json.loads((inputs / "cases.json").read_bytes())}
    cases = records()
    if {c["id"] for c in cases} != outputs.keys() or outputs.keys() != prior.keys():
        raise ValueError("Missing/extra frozen inputs")
    labels = hashlib.sha256()
    for c in cases:
        labels.update(c["id"].encode() + c["sha256"].encode())
    if labels.hexdigest() != source_info["corpus_sha256"]:
        raise ValueError("Frozen corpus fingerprint mismatch")
    rows = [
        inspect(
            c,
            outputs[c["id"]],
            prior[c["id"]],
            [
                x
                for x in cases
                if x["role"] == "control"
                and x["game"] == c["game"]
                and x["split"] == c["split"]
            ],
        )
        for c in cases
    ]
    report = {
        "schema": 1,
        "backend_sha256": source_info["backend_sha256"],
        "corpus_sha256": labels.hexdigest(),
        "evidence_sha256": sha(raw_bytes),
        "grade_sha256": archive(out / "strict-grades.json.gz", rows),
        "overall": summarize(rows),
        "splits": {s: summarize([r for r in rows if r["split"] == s]) for s in SPLITS},
    }
    (out / "strict-summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

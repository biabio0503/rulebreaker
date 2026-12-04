"""Evaluation-only replay of the *public legacy* V1 final split.

Usage: project Python /path/to/this_script.py [repo-root]
The sole ground truth readers below are the two named old-public evaluation files.
No case labels, source edits, or reference models are provided to the product.
"""

import gzip
import hashlib
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
BENCH = ROOT / "benchmarks"
sys.path.insert(0, str(BENCH))
import historical_ceiling_audit as ceiling
import historical_paths_audit as exhaustive
from reference_run import detect as compare_editions
from run import code_hash, detect, historical_backend


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scored(path):
    return {r["id"]: r for r in json.loads((path / "cases.json").read_bytes())}


def stable(row):
    return {k: v for k, v in row.items() if k not in ("elapsed_ms", "peak_rss_bytes")}


def proof(case, families, depth):
    captured = []
    old, original_depth = ceiling.witness_matches, ceiling.DEPTH

    def capture(c, r, t, base, states, allowed):
        yes = old(c, r, t, base, states, allowed)
        if yes:
            raw = r["moves"]
            normal, normal_allowed = base.replay(raw)
            first = next(
                (
                    i
                    for i in range(len(states))
                    if states[i] != normal[i]
                    or (i and allowed[i - 1] != normal_allowed[i - 1])
                ),
                None,
            )
            captured.append(
                {
                    "report": {**r, "moves": list(raw)},
                    "first_pair_divergence": first,
                    "candidate_allowed": list(allowed),
                    "reference_allowed": list(normal_allowed),
                    "at_first_divergence": {
                        a: {
                            k: [normal[first][a][k], states[first][a][k]]
                            for k in states[first][a]
                            if states[first][a][k] != normal[first][a][k]
                        }
                        for a in states[first]
                    }
                    if first is not None
                    else {},
                    "target_check_distinguishes": True,
                    "fixed_scorer_accepted": True,
                }
            )
        return yes

    ceiling.DEPTH = depth
    ceiling.witness_matches = capture
    try:
        accepted, _ = ceiling.certify(case, families)
        if accepted:
            assert len(captured) == 1
        return captured[0] if accepted else None
    finally:
        ceiling.witness_matches = old
        ceiling.DEPTH = original_depth


def main():
    history = BENCH / "results/current-final"
    current = ROOT / "docs/evidence/public-recall/final/v1-final"
    historical = scored(history)
    now = scored(current)
    meta = {
        k: json.loads((p / "summary.json").read_bytes())
        for k, p in [("history", history), ("current", current)]
    }
    assert meta["current"]["corpus_sha256"] == meta["history"]["corpus_sha256"]
    out = {
        "corpus_sha256": meta["current"]["corpus_sha256"],
        "detector": {
            k: {field: v[field] for field in ["revision", "backend_sha256", "limits"]}
            for k, v in meta.items()
        },
        "grader_sha256": sha(BENCH / "score.py"),
        "oracle_sha256": sha(BENCH / "oracle.py"),
        "cases": [],
    }
    counts = Counter()
    bound = Counter()
    with tempfile.TemporaryDirectory() as tmp:
        exported, revision = historical_backend(exhaustive.HISTORICAL, Path(tmp))
        out["unmerged_historical_engine"] = revision
        sys.path.insert(0, str(exported))
        for game in ["lost-cities", "six-nimmt"]:
            for case in json.loads(
                (BENCH / "ground_truth/final" / f"{game}.json").read_bytes()
            ):
                if case["role"] != "mutant":
                    continue
                measures = exhaustive.measure(case)
                counts.update(measures)
                possible, _, states, edges, families = ceiling.measure(case)
                bound.update(
                    {
                        "joint_layer_states": states,
                        "legal_mutant_edges": edges,
                        "possible": possible,
                    }
                )
                assert possible == bool(measures["accepted_witness_cases"])
                if not possible or now[case["id"]]["detected"]:
                    continue
                first = proof(case, families, 8)
                assert first
                shortest = None
                for depth in range(len(first["report"]["moves"]) + 1):
                    shortest = proof(case, families, depth)
                    if shortest is not None:
                        break
                assert shortest
                key = case["id"]
                actual = {}
                for label, p, rows in [
                    ("history", history, historical),
                    ("current", current, now),
                ]:
                    raw = json.loads(
                        gzip.decompress((p / "evidence.json.gz").read_bytes())
                    )[key]
                    actual[label] = {
                        "status": raw["status"],
                        "visited": raw["visited"],
                        "cutoff": raw["cutoff"],
                        "detected": rows[key]["detected"],
                        "reports": [
                            {
                                k: v
                                for k, v in r.items()
                                if k in ("kind", "rule", "moves", "loop_start")
                            }
                            for r in raw["reports"]
                        ],
                    }
                out["cases"].append(
                    {
                        "id": key,
                        "game": game,
                        "candidate_sha256": case["sha256"],
                        "normal_sha256": sha(BENCH / "games" / game / "model.yaml"),
                        "rule_families": sorted(families),
                        "historical_audit_dfs_first": first,
                        "minimum_length": len(shortest["report"]["moves"]),
                        "shortest_accepted": shortest,
                        "product_runs": actual,
                    }
                )
    # Re-run each archived V1 product in the frozen, one-input worker, not the grader.
    archive = BENCH / "results/reference-mode"
    pair_rows = {
        r["id"]: r
        for r in json.loads(gzip.decompress((archive / "grades.json.gz").read_bytes()))
    }
    pair_raw = json.loads(gzip.decompress((archive / "outputs.json.gz").read_bytes()))
    pair_meta = json.loads((archive / "summary.json").read_bytes())
    out["separate_all_field_reference_mode"] = {
        "limits": pair_meta["limits"],
        "backend_sha256": pair_meta["python_backend_sha256"],
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        empty = tmp / "empty"
        empty.mkdir()
        for label, rec in meta.items():
            backend, _ = historical_backend(rec["revision"], tmp / label)
            assert code_hash(backend) == rec["backend_sha256"]
            archive_path = history if label == "history" else current
            frozen = json.loads(
                gzip.decompress((archive_path / "evidence.json.gz").read_bytes())
            )
            for case in out["cases"]:
                key = case["id"]
                source = (BENCH / "mutations" / f"{key}.yaml").read_text()
                observed = detect(source, backend, empty)
                assert stable(observed) == stable(frozen[key])
                case["product_runs"][label]["frozen_prediction_reproduced"] = True
        # The archive records a worktree digest. Verify the published commit's
        # behavior separately so matching output is not mistaken for identity.
        backend, revision = historical_backend("79f84bc", tmp / "two-input")
        out["separate_all_field_reference_mode"].update(
            replay_revision=revision, replay_backend_sha256=code_hash(backend)
        )
        for case in out["cases"]:
            key = case["id"]
            candidate = (BENCH / "mutations" / f"{key}.yaml").read_text()
            reference = (BENCH / "games" / case["game"] / "model.yaml").read_text()
            observed = compare_editions(candidate, reference, backend, empty)
            observed["source_sha256"] = {
                "candidate": hashlib.sha256(candidate.encode()).hexdigest(),
                "reference": hashlib.sha256(reference.encode()).hexdigest(),
            }
            ignored = {"elapsed_ms", "rss_bytes"}
            assert {k: v for k, v in observed.items() if k not in ignored} == {
                k: v for k, v in pair_raw[key].items() if k not in ignored
            }
            case["reference_mode_public_commit_prediction_reproduced"] = True
    for case in out["cases"]:
        key = case["id"]
        r, g = pair_raw[key], pair_rows[key]
        assert r["source_sha256"] == {
            "candidate": case["candidate_sha256"],
            "reference": case["normal_sha256"],
        }
        w = r["witness"]
        case["separate_reference_result"] = {
            k: g[k]
            for k in (
                "assertion",
                "confirmed",
                "location",
                "strict_cause",
                "shortest",
                "replayed",
            )
        }
        case["separate_reference_result"]["witness"] = {
            k: w[k] for k in ("kind", "field", "moves", "expected", "actual")
        }
    out["legacy_final_unmerged_counts"] = dict(counts)
    out["legacy_final_layer_bound_counts"] = dict(bound)
    recorded = json.loads(
        (BENCH / "results/board-round22/historical-paths.json").read_bytes()
    )["splits"]["final"]
    assert dict(counts) == recorded
    assert len(out["cases"]) == 3
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

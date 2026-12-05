"""Compare product output against frozen Phase 1 development cases out of process."""

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

from independent import (
    CASE_HASH,
    HERE,
    obligation_ok,
    read_cases,
    replay,
    verify_reported,
)


def public_packet(case, mode):
    # Strip the fixture's descriptive model ID; send only user-visible rules and duties.
    model = dict(case["model"], id="table-board")
    actor = model["actors"][0]
    obligations = [case["target"], *case["protected_obligations"]]
    request = {
        "mode": mode,
        "bounds": {"depth": 32, "states": 12000, "transitions": 100000, "seconds": 5.0},
    }
    if mode == "intent":
        request["properties"] = obligations
    else:
        model["obligations"] = obligations
    # The legacy public GoldenCase contract requires reward and the full contribution ledger.
    # Both are constant on every move of every source and intervention in this fixture.
    goldens = []
    for i, t in enumerate(case["protected_traces"]):
        expected = {
            "allowed": t["allowed"],
            "state": t["after"],
            "reward": model["reward"]["initial"],
            "contribution": {k: v["initial"] for k, v in model["contribution"].items()},
        }
        goldens.append(
            {
                "id": f"normal_{i}",
                "actor": actor,
                "actions": t["moves"],
                "expected": expected,
            }
        )
    return {"model": model, "request": request, "goldens": goldens}


def normalize(groups):
    return {frozenset(tuple(path) for path in group) for group in groups}


def serialize(groups):
    return sorted((sorted((list(p) for p in g), key=repr) for g in groups), key=repr)


def measure(case, packet, child, env, cwd):
    gold = normalize(case["expected_minimal_candidate_paths"])
    result = {"id": case["id"], "expected": serialize(gold)}
    started = time.perf_counter()
    completed = subprocess.run(
        child,
        text=True,
        input=json.dumps(packet),
        capture_output=True,
        env=env,
        cwd=cwd,
        timeout=18,
        check=False,
    )
    if completed.returncode:
        return result | {
            "error": completed.stderr[-2500:],
            "exit_code": completed.returncode,
        }
    observation = json.loads(completed.stdout)
    result["worker_wall_ms"] = 1000 * (time.perf_counter() - started)
    result["product"] = observation
    if observation["peak_rss_bytes"] > 512 * 1024**2:
        return result | {"error": "worker_rss_limit"}
    target = case["target"]
    found = next(
        (
            w
            for w in observation["findings"]
            if w["target_id"] == target["id"] and w["certainty"] == "CONFIRMED"
        ),
        None,
    )
    result["detected"] = bool(found)
    if not found:
        return result
    moves = found["moves"]
    typed = bool(moves) and all(m["actor"] == "seat" and not m["params"] for m in moves)
    if typed:
        replayed = [m["action"] for m in moves]
        b, allowed, a = replay(case["model"], {"moves": replayed})
        result["independent_replay"] = all(allowed[:-1]) and not obligation_ok(
            target, replayed[-1], b, allowed[-1], a
        )
    else:
        result["independent_replay"] = False
    result["exact_frozen_witness"] = [m["action"] for m in moves] == case["witness"][
        "moves"
    ]
    expected_union = set().union(*gold)
    candidates = {
        tuple(p) for p in found.get("candidates", found["baseline_candidates"])
    }
    result["candidate_covers_expected_locations"] = expected_union.issubset(candidates)
    result["extra_candidate_locations"] = sorted(
        (list(p) for p in candidates - expected_union), key=repr
    )
    if found["minimal_sets"] is None:
        result["minimal_status"] = (
            "analyzer_error" if "analyzer_error" in found else "not_reported"
        )
        return result
    predicted = normalize(found["minimal_sets"])
    legal = {tuple(e["path"]) for e in case["interventions"]}
    within = {group for group in predicted if group.issubset(legal)}
    result.update(
        minimal_status="reported",
        missing=serialize(gold - predicted),
        extra=serialize(predicted - gold),
        strict_exact=(gold == predicted),
        within_frozen_path_family_exact=(gold == within),
        source_qualified=bool(found["complete"]),
    )
    audits = [
        verify_reported(case, i, [m["action"] for m in moves])
        for i in found["interventions"]
    ]
    verified_sites = normalize(
        [a["sites"] for a in audits if a["status"] == "verified"]
    )
    all_verified = bool(audits) and all(a["status"] == "verified" for a in audits)
    result.update(
        intervention_audits=audits,
        verified_minimal_sets=serialize(verified_sites),
        reported_sets_have_independent_evidence=all_verified
        and predicted == verified_sites,
        independent_exact=all_verified
        and predicted == verified_sites == gold
        and bool(found["complete"]),
    )
    return result


def distribution(values):
    if not values:
        return {"n": 0, "median": None, "p95": None, "max": None}
    ordered = sorted(values)
    return {
        "n": len(values),
        "median": median(values),
        "p95": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "max": ordered[-1],
    }


def costs(runs):
    products = [r["product"] for r in runs if "product" in r]
    measured = [w for data in products for w in data["findings"] if "analysis_ms" in w]
    return {
        "worker_wall_ms": distribution(
            [r["worker_wall_ms"] for r in runs if "worker_wall_ms" in r]
        ),
        "worker_peak_rss_bytes": distribution([p["peak_rss_bytes"] for p in products]),
        "demand_analysis_ms": distribution([w["analysis_ms"] for w in measured]),
        "demand_peak_rss_bytes": distribution([w["peak_rss_bytes"] for w in measured]),
        "demand_peak_rss_growth_bytes": distribution(
            [w["peak_rss_growth_bytes"] for w in measured]
        ),
    }


def snapshot(source, destination):
    """Freeze product-only Python files in the worker read root."""
    digest = sha256()
    for path in sorted((source / "rulebreak").rglob("*.py")):
        name = path.relative_to(source)
        data = path.read_bytes()
        digest.update(name.as_posix().encode() + b"\0" + data)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument(
        "--python",
        type=Path,
        help="product interpreter; default <repo>/.venv/bin/python",
    )
    parser.add_argument(
        "--analyzer",
        help="optional product module:function; absent collects legacy candidate locations",
    )
    parser.add_argument("--mode", choices=["intent", "rules", "both"], default="intent")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--require-exact", action="store_true")
    args = parser.parse_args()
    root = args.repo.resolve()
    python = (args.python or root / ".venv/bin/python").absolute()
    child = [
        str(python),
        "-I",
        "-B",
        str(HERE / "candidate_worker.py"),
        "--fence",
        str(HERE.parents[4] / "benchmarks/worker.py"),
    ]
    if args.analyzer:
        child.extend(["--analyzer", args.analyzer])
    env = {"PATH": os.defpath, "LANG": "C"}
    if args.out.exists():
        parser.error("Choose a fresh --out file.")
    modes = ["rules", "intent"] if args.mode == "both" else [args.mode]
    runs = []
    cases = read_cases()
    with tempfile.TemporaryDirectory(prefix="rb-cause-synthetic-worker-") as scratch:
        backend = Path(scratch) / "backend"
        backend_sha = snapshot(root / "backend", backend)
        child.extend(["--backend", str(backend)])
        empty_directory = Path(scratch) / "empty"
        empty_directory.mkdir()
        for mode in modes:
            for case in cases:
                try:
                    result = measure(
                        case, public_packet(case, mode), child, env, empty_directory
                    )
                except (ValueError, KeyError, subprocess.TimeoutExpired) as exc:
                    result = {"id": case["id"], "error": f"{type(exc).__name__}: {exc}"}
                runs.append({"mode": mode} | result)
    counters = Counter()
    for row in runs:
        for key in (
            "detected",
            "independent_replay",
            "exact_frozen_witness",
            "candidate_covers_expected_locations",
            "strict_exact",
            "within_frozen_path_family_exact",
            "source_qualified",
            "reported_sets_have_independent_evidence",
            "independent_exact",
        ):
            counters[key] += int(bool(row.get(key)))
        counters[row.get("minimal_status", "failed")] += 1
    output = {
        "protocol": "phase1-synthetic-tabletop-v1",
        "cases_sha256": CASE_HASH,
        "analyzer": args.analyzer,
        "product_backend_sha256": backend_sha,
        "evaluator_sha256": {
            name: sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("measure.py", "independent.py", "candidate_worker.py")
        },
        "worker_fence_sha256": sha256(
            (HERE.parents[4] / "benchmarks/worker.py").read_bytes()
        ).hexdigest(),
        "runs": runs,
        "denominator": len(runs),
        "counts": dict(counters),
    }
    output["costs"] = costs(runs)
    output["intervention_verdicts"] = dict(
        Counter(a["status"] for row in runs for a in row.get("intervention_audits", []))
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as destination:
        json.dump(output, destination, indent=2, ensure_ascii=False)
        destination.write("\n")
    print(json.dumps({"denominator": len(runs), "counts": dict(counters)}, indent=2))
    return bool(args.require_exact and counters["independent_exact"] != len(runs))


if __name__ == "__main__":
    sys.exit(main())

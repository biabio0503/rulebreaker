"""Capture blinded synthetic-v1 E1 rows in fresh fenced processes, then seal all arms."""

import argparse
import gzip
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

EXPERIMENT = Path("docs/optimization/2026-12-05")
BOUNDS = {"depth": 24, "states": 12_000, "transitions": 1_000_000, "seconds": 3}
ARMS = ("baseline", "off", "on")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def verify_manifest(base, manifest):
    for line in manifest.read_text().splitlines():
        expected, name = line.split("  ", 1)
        if sha((base / name).read_bytes()) != expected:
            raise ValueError("Frozen evaluator inputs changed")


def product_copy(repo, revision, destination):
    rev = subprocess.check_output(
        ["git", "rev-parse", "--verify", revision + "^{commit}"], cwd=repo, text=True
    ).strip()
    data = subprocess.check_output(
        ["git", "archive", rev, "backend/rulebreak"], cwd=repo
    )
    digest = hashlib.sha256()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for entry in sorted(archive.getmembers(), key=lambda item: item.name):
            if not entry.isfile() or not entry.name.endswith(".py"):
                continue
            path = Path(entry.name).relative_to("backend")
            source = archive.extractfile(entry).read()
            target = destination / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source)
            digest.update(str(path).encode() + b"\0" + source)
    return {"commit": rev, "backend_sha256": digest.hexdigest()}


def run(worker, backend, empty, source, on):
    request = {"mode": "rules", "bounds": BOUNDS}
    if on:
        request["symmetry_inference"] = True
    started = time.monotonic()
    try:
        process = subprocess.run(
            [sys.executable, "-I", "-B", str(worker), str(backend)],
            check=False,
            cwd=empty,
            env={"PATH": os.defpath, "LANG": "C"},
            timeout=18,
            input=canonical({"candidate": source, "request": request}),
            capture_output=True,
        )
        if process.returncode:
            result = {
                "status": "INCONCLUSIVE",
                "reason": "worker_error",
                "stderr": process.stderr.decode(errors="replace"),
            }
        else:
            result = json.loads(process.stdout)
            if not isinstance(result, dict) or not isinstance(
                result.get("findings"), list
            ):
                raise ValueError("Invalid result shape")
            if result.get("rss_bytes", 0) > 512 * 1024**2:
                result = {
                    "status": "INCONCLUSIVE",
                    "reason": "rss_limit",
                    "rss_bytes": result["rss_bytes"],
                }
    except subprocess.TimeoutExpired:
        result = {"status": "INCONCLUSIVE", "reason": "process_timeout"}
    except (ValueError, TypeError):
        result = {"status": "INCONCLUSIVE", "reason": "malformed_output"}
    return {
        "process_wall_ms": round((time.monotonic() - started) * 1000, 3),
        "product": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--baseline", default="ceb8405")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=("dev", "validation", "all"), required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    exp = repo / EXPERIMENT
    corpus = exp / "experiments/synthetic-v1"
    worker = repo / "benchmarks/v2/worker.py"
    verify_manifest(exp, exp / "metrics/protocol-v1.sha256")
    verify_manifest(corpus, corpus / "manifest.sha256")
    cases = [
        c
        for c in json.loads((corpus / "splits.json").read_bytes())["cases"]
        if args.split in ("all", c["split"])
    ]
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    # Capture is independent of the key and oracle. The product receives only model text
    # and its request, from a clean CWD with product source and interpreter read access.
    proof = {
        "arms": list(ARMS),
        "bounds": BOUNDS,
        "workers": 1,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "split": args.split,
        "source_digests": {c["case_id"]: c["sha256"]["input"] for c in cases},
        "e1_contract_sha256": sha((exp / "INFERENCE_BENCHMARK.md").read_bytes()),
        "manifest_sha256": sha((corpus / "manifest.sha256").read_bytes()),
        "capture_sha256": sha(Path(__file__).read_bytes()),
        "worker_sha256": sha(worker.read_bytes()),
        "fence_sha256": sha((repo / "benchmarks/worker.py").read_bytes()),
    }
    source_dir = Path(__file__).resolve().parent
    proof["scoring_files"] = {
        name: sha((source_dir / name).read_bytes())
        for name in ("collect_e1.py", "grade_e1.py", "graph_e1.py", "test_e1_score.py")
    }
    proof["oracle_files"] = {
        name: sha((repo / name).read_bytes())
        for name in (
            "benchmarks/oracle.py",
            "benchmarks/v2/adjudicate.py",
            "benchmarks/v2/evidence.py",
            str(EXPERIMENT / "experiments/audit_synthetic_v1.py"),
        )
    }
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="rb-e1-") as temp:
        root = Path(temp)
        empty = root / "empty"
        empty.mkdir()
        previous, candidate = root / "baseline", root / "candidate"
        proof["baseline"] = product_copy(repo, args.baseline, previous)
        proof["candidate"] = product_copy(repo, args.revision, candidate)
        for case in cases:
            source = (corpus / case["input"]).read_bytes()
            if sha(source) != case["sha256"]["input"]:
                raise ValueError("Candidate input digest mismatch")
            for arm in ARMS:
                output = run(
                    worker,
                    previous if arm == "baseline" else candidate,
                    empty,
                    source.decode(),
                    arm == "on",
                )
                rows.append({"case_id": case["case_id"], "arm": arm, **output})
    proof.update(count=len(rows), wall_ms=round((time.monotonic() - started) * 1000, 3))
    raw = gzip.compress(canonical(rows), mtime=0)
    (args.out / "raw.json.gz").write_bytes(raw)
    proof["raw_sha256"] = sha(raw)
    (args.out / "freeze.json").write_text(
        json.dumps(proof, sort_keys=True, indent=2) + "\n"
    )
    print(
        json.dumps(
            {"split": args.split, "sealed_rows": len(rows), "raw_sha256": sha(raw)}
        )
    )


if __name__ == "__main__":
    main()

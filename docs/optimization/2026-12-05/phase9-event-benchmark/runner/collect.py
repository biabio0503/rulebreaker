"""Capture 75 anonymous A/B inputs with the fixed V2 worker and isolated optional analyses."""

import argparse
import gzip
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parents[3]
REVISION = "4dd5ba2b830bafd845a8d8c4d591f9ea8a77836a"
BOUNDS = {"depth": 24, "states": 12000, "seconds": 3.0, "transitions": 1000000}
WALL_SECONDS = 18
RSS_BYTES = 512 * 1024**2


def canonical(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def provision(dest):
    archive = git(
        "archive",
        REVISION,
        "backend/rulebreak",
        "benchmarks/worker.py",
        "benchmarks/v2/worker.py",
    )
    digests = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        for member in bundle.getmembers():
            if member.isfile():
                data = bundle.extractfile(member).read()
                filename = dest / member.name
                filename.parent.mkdir(parents=True, exist_ok=True)
                filename.write_bytes(data)
                digests[member.name] = sha(data)
    (dest / "supplement.py").write_bytes((HERE / "supplement.py").read_bytes())
    (dest / "empty").mkdir()
    return digests


def parse_supplement(blob):
    result = {}
    for line in (blob or b"").splitlines():
        try:
            key, value = json.loads(line)
        except (ValueError, UnicodeError):
            # A wall kill may truncate the last line. Preserve earlier complete packets.
            result["truncated_message"] = True
            break
        if key == "analysis":
            result.setdefault("analyses", []).append(value)
        else:
            result[key] = value
    return result


def execute(payload, operation, stage):
    backend = str(stage / "backend")
    if operation == "e0":
        args = [str(stage / "benchmarks/v2/worker.py"), backend]
    else:
        args = [
            str(stage / "supplement.py"),
            backend,
            str(stage / "benchmarks/worker.py"),
            operation,
        ]
    start = perf_counter()
    reason = None
    error = None
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", *args],
            check=False,
            cwd=stage / "empty",
            env={"PATH": os.defpath, "LANG": "C"},
            input=payload,
            capture_output=True,
            timeout=WALL_SECONDS,
        )
        blob = proc.stdout
        if proc.returncode:
            reason, error = "worker_error", proc.stderr.decode(errors="replace")[-2000:]
    except subprocess.TimeoutExpired as exc:
        reason, blob = "process_timeout", exc.output
    wall_ms = round(1000 * (perf_counter() - start), 3)
    if operation == "e0":
        result = {}
        if reason is None:
            try:
                result = json.loads(blob)
                if not isinstance(result, dict):
                    raise TypeError("Expected a single result object")
            except (TypeError, ValueError, UnicodeError):
                reason, result = "malformed_worker_output", {}
    else:
        result = parse_supplement(blob)
        if operation == "cause":
            result.setdefault("analyses", [])
    if result.get("rss_bytes", 0) > RSS_BYTES:
        # Match the historical admission rule; a resource-limit packet is not a finding.
        result, reason = {"rss_bytes": result["rss_bytes"]}, "rss_limit"
    if reason:
        result.update(status="INCONCLUSIVE", reason=reason)
        if error:
            result["error"] = error
    return result, wall_ms


def make_payload(source, properties, mode):
    request = {"mode": {"A": "rules", "B": "intent"}[mode], "bounds": BOUNDS}
    if mode == "B":
        request["properties"] = properties
    return canonical({"candidate": source, "request": request})


def capture(stage, source, properties, mode):
    payload = make_payload(source, properties, mode)
    row = {"input_sha256": sha(payload), "cost": {}}
    for op in ("e0", "e1", "cause"):
        row[op], row["cost"][op + "_wall_ms"] = execute(payload, op, stage)
    return row


def clock():
    return datetime.now(UTC).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, default=BENCH / "inputs")
    args = parser.parse_args()
    ids = sorted(p.stem for p in (args.inputs / "models").glob("*.json"))
    contracts = sorted(p.stem for p in (args.inputs / "contracts").glob("*.json"))
    if len(ids) != 75 or ids != contracts:
        raise ValueError("Expected 75 anonymous model/contract input pairs")
    # Exclusive directory creation prevents replacement of a previously frozen capture.
    args.out.mkdir(parents=True, exist_ok=False)
    started = clock()
    rows = {}
    with tempfile.TemporaryDirectory(prefix="rb9-blind-") as tmp:
        stage = Path(tmp).resolve()
        product_hashes = provision(stage)
        for ident in ids:
            source = (args.inputs / "models" / (ident + ".json")).read_text()
            props = json.loads(
                (args.inputs / "contracts" / (ident + ".json")).read_text()
            )
            for mode in ("A", "B"):
                rows[ident + "/" + mode] = capture(stage, source, props, mode)
            print(f"{len(rows)}/150", flush=True)
    packed = gzip.compress(canonical(rows), mtime=0)
    (args.out / "predictions.json.gz").write_bytes(packed)
    env = {
        "started_utc": started,
        "finished_utc": clock(),
        "product": REVISION,
        "backend_git_tree": git("rev-parse", REVISION + ":backend").decode().strip(),
        "backend_source_manifest_sha256": sha(canonical(product_hashes)),
        "v2_worker_sha256": product_hashes["benchmarks/v2/worker.py"],
        "read_fence_sha256": product_hashes["benchmarks/worker.py"],
        "uv_lock_sha256": sha(git("show", REVISION + ":uv.lock")),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python_dependencies": {
            n: importlib.metadata.version(n)
            for n in ("pydantic", "pydantic-core", "PyYAML")
        },
        "workers": 1,
        "interpreter_flags": ["-I", "-B"],
        "worker_env": {"PATH": os.defpath, "LANG": "C"},
        "bounds": BOUNDS,
        "outer_process_wall_seconds": WALL_SECONDS,
        "rss_limit_bytes": RSS_BYTES,
        "rss_limit_policy": "peak RSS checked after worker return as in official V2",
        "cold_processes_per_mode_input": ["e0", "e1", "cause"],
        "mode_inputs": len(rows),
        "notes": "Supplementary E1 phases each use product search bounds, sharing a separate 18s process wall. Cause interventions use a separate 18s wall with a fresh E0 pass and per-witness product bounds. No additional contracts adopted.",
    }
    write(args.out / "environment.json", env)
    write(
        args.out / "freeze.json",
        {
            "product": REVISION,
            "collected": len(rows),
            "finished_utc": clock(),
            "input_sha256": {k: r["input_sha256"] for k, r in rows.items()},
            "predictions_sha256": sha(packed),
            "environment_sha256": sha((args.out / "environment.json").read_bytes()),
            "runner_sha256": {
                n: sha((HERE / n).read_bytes())
                for n in ("collect.py", "supplement.py", "compare.py")
            },
        },
    )


if __name__ == "__main__":
    main()

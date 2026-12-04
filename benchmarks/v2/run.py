"""Freeze blinded product predictions, then grade offline in a distinct process."""

import argparse
import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from inputs import payloads
from panels import BENCH

HERE = Path(__file__).resolve().parent
ROOT = BENCH.parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def worker(call):
    ident, payload, backend, cwd = call
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(HERE / "worker.py"), str(backend)],
            input=canonical(payload),
            capture_output=True,
            check=False,
            timeout=60 if payload.get("repair") else 18,
            cwd=cwd,
            env={"PATH": os.defpath, "LANG": "C"},
        )
    except subprocess.TimeoutExpired:
        return ident, {"status": "INCONCLUSIVE", "reason": "process_timeout"}
    if proc.returncode:
        return ident, {
            "status": "INCONCLUSIVE",
            "reason": "worker_error",
            "error": proc.stderr.decode(errors="replace")[-1200:],
        }
    try:
        result = json.loads(proc.stdout)
        if not isinstance(result, dict):
            raise TypeError("worker output must be an object")
    except (ValueError, UnicodeError, TypeError):
        return ident, {"status": "INCONCLUSIVE", "reason": "malformed_worker_output"}
    if result.get("rss_bytes", 0) > 512 * 1024**2:
        return ident, {
            "status": "INCONCLUSIVE",
            "reason": "rss_limit",
            "rss_bytes": result["rss_bytes"],
        }
    return ident, result


def collect(args):
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    if any((out / name).exists() for name in ("freeze.json", "raw.json.gz")):
        raise ValueError(
            "Choose a fresh output directory to preserve previous predictions"
        )
    data = payloads(args.panel, args.repair, getattr(args, "split", None))
    if not data:
        raise ValueError("No inputs in requested split")
    result = {}
    with tempfile.TemporaryDirectory(prefix="rb2-eval-") as tmp:
        folder = Path(tmp)
        backend = folder / "backend"
        cwd = folder / "empty"
        cwd.mkdir()
        digest = hashlib.sha256()
        if args.revision:
            rev = subprocess.check_output(
                ["git", "rev-parse", "--verify", args.revision + "^{commit}"],
                cwd=ROOT,
                text=True,
            ).strip()
            archive = subprocess.check_output(
                ["git", "archive", rev, "backend/rulebreak"], cwd=ROOT
            )
            with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                sources = sorted(
                    (Path(t.name).relative_to("backend"), tar.extractfile(t).read())
                    for t in tar.getmembers()
                    if t.isfile() and t.name.endswith(".py")
                )
        else:
            rev = None
            sources = [
                (p.relative_to(ROOT / "backend"), p.read_bytes())
                for p in sorted((ROOT / "backend" / "rulebreak").rglob("*.py"))
            ]
        for name, content in sources:
            copy = backend / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(content)
            digest.update(str(name).encode() + b"\0" + content)
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for ident, output in pool.map(
                worker, ((k, v, backend, cwd) for k, v in data.items())
            ):
                result[ident] = output
    packed = gzip.compress(canonical(result), mtime=0)
    (out / "raw.json.gz").write_bytes(packed)
    cert = sha((HERE / "eligibility.json").read_bytes())
    proof = {
        "panel": args.panel,
        "split": getattr(args, "split", None),
        "requested_revision": rev,
        "repair_requested": args.repair,
        "count": len(data),
        "contract_sha256": sha((ROOT / "BENCHMARK_V2.md").read_bytes()),
        "backend_sha256": digest.hexdigest(),
        "input_sha256": sha(canonical(data)),
        "eligibility_sha256": cert,
        "raw_sha256": sha(packed),
        "workers": args.jobs,
        "worker_sha256": sha((HERE / "worker.py").read_bytes()),
    }
    (out / "freeze.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps(proof), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("collect", "grade"))
    parser.add_argument("--panel", choices=("legacy", "new", "prose"), default="new")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=3)
    parser.add_argument("--split", choices=("dev", "validation", "final"))
    parser.add_argument("--grades", type=Path)
    parser.add_argument("--revision")
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    if args.stage == "collect":
        collect(args)
        return
    from adjudicate import grade

    grade(args.out, args.grades)


if __name__ == "__main__":
    main()

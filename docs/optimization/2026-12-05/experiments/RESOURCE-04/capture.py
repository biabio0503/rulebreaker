"""Collect blinded predictions from immutable backend revisions before offline grading."""

import argparse
import gzip
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import panel

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
E1 = HERE.parent / "SYM-02/e1"
sys.path.insert(0, str(E1))
from collect_e1 import BOUNDS, canonical, product_copy, run, sha


def inputs(part):
    if part == "public-dev":
        sys.path.insert(0, str(ROOT / "benchmarks/v2"))
        from inputs import payloads

        return {
            panel_name + "/" + key: payload["candidate"]
            for panel_name in ("legacy", "new")
            for key, payload in payloads(panel_name, False, "dev").items()
            if key.endswith("/rules")
        }
    if part.startswith("fixed-"):
        corpus = HERE.parent / "synthetic-v1"
        return {
            c["case_id"]: (corpus / c["input"]).read_text()
            for c in json.loads((corpus / "splits.json").read_bytes())["cases"]
            if c["split"] == part[6:]
        }
    return {c.identifier: c.source for c in panel.cases(part)}


def collect(args):
    sources = inputs(args.panel)
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.mkdir(parents=True)
    rows = []
    proof = {
        "bounds": BOUNDS,
        "workers": 1,
        "panel": args.panel,
        "arms": args.arms,
        "source_sha256": {k: sha(v.encode()) for k, v in sources.items()},
        "tools": {
            str(p.relative_to(ROOT)): sha(p.read_bytes())
            for p in (
                HERE / "PROTOCOL.md",
                HERE / "worker.py",
                ROOT / "benchmarks/v2/worker.py",
                HERE / "capture.py",
                HERE / "panel.py",
                HERE / "grade.py",
                ROOT / "benchmarks/worker.py",
                ROOT / "benchmarks/oracle.py",
                ROOT / "benchmarks/v2/adjudicate.py",
                ROOT / "benchmarks/v2/evidence.py",
                E1 / "collect_e1.py",
            )
        },
    }
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="rb4-capture-") as tmp:
        base = Path(tmp)
        empty = base / "empty"
        empty.mkdir()
        for version, rev in {
            "first": "ceb8405",
            "integrated": "b307b88",
            "candidate": args.revision,
        }.items():
            proof[version] = product_copy(ROOT, rev, base / version)
        for ident, source in sources.items():
            for arm in args.arms:
                if arm in {"first", "integrated", "off", "symmetry"}:
                    which = arm if arm in {"first", "integrated"} else "candidate"
                    output = run(
                        ROOT / "benchmarks/v2/worker.py",
                        base / which,
                        empty,
                        source,
                        arm == "symmetry",
                    )
                else:
                    tick = time.monotonic()
                    try:
                        proc = subprocess.run(
                            [
                                sys.executable,
                                "-I",
                                "-B",
                                str(HERE / "worker.py"),
                                str(base / "candidate"),
                                str(ROOT / "benchmarks/worker.py"),
                            ],
                            check=False,
                            cwd=empty,
                            env={"PATH": os.defpath, "LANG": "C"},
                            input=canonical(
                                {"candidate": source, "bounds": BOUNDS, "strategy": arm}
                            ),
                            capture_output=True,
                            timeout=18,
                        )
                        if proc.returncode:
                            product = {
                                "reason": "worker_error",
                                "error": proc.stderr.decode()[-1600:],
                            }
                        else:
                            product = json.loads(proc.stdout)
                            if product["rss_bytes"] > 512 * 1024**2:
                                product = {"reason": "rss_limit"}
                    except subprocess.TimeoutExpired:
                        product = {"reason": "process_timeout"}
                    output = {
                        "product": product,
                        "process_wall_ms": 1000 * (time.monotonic() - tick),
                    }
                rows.append({"id": ident, "arm": arm, **output})
    raw = gzip.compress(canonical(rows), mtime=0)
    proof.update(
        raw_sha256=sha(raw), rows=len(rows), wall_seconds=time.monotonic() - start
    )
    (args.out / "raw.json.gz").write_bytes(raw)
    (args.out / "freeze.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(args.panel, len(rows), proof["raw_sha256"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--panel",
        required=True,
        choices=["dev", "validation", "fixed-dev", "fixed-validation", "public-dev"],
    )
    parser.add_argument(
        "--arms",
        nargs="+",
        required=True,
        choices=[
            "first",
            "integrated",
            "off",
            "symmetry",
            "all",
            "leave_one",
            "majority",
            "family",
            "context",
            "exchange",
        ],
    )
    collect(parser.parse_args())

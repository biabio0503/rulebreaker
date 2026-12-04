"""Compare frozen reference-mode outputs against sealed labels in a separate evaluator."""

import argparse
import gzip
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

from reference_score import grade, independent_distance, summary

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPLITS = {"dev": 90, "validation": 30, "final": 30}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def records():
    # Only this evaluation process may load the labels. Workers receive two
    # anonymous documents, never paths, game/case IDs, traces, edits or roles.
    cases = []
    for split, count in SPLITS.items():
        group = [
            case
            for path in (HERE / "ground_truth" / split).glob("*.json")
            for case in json.loads(path.read_bytes())
            if case["split"] == split
        ]
        if len(group) != count:
            raise ValueError(f"Wrong denominator for {split}")
        cases.extend(group)
    if len({c["id"] for c in cases}) != sum(SPLITS.values()):
        raise ValueError("Duplicate evaluation IDs")
    return sorted(cases, key=lambda c: c["id"])


def detect(candidate, reference, backend, cwd):
    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(HERE / "reference_worker.py"),
                str(backend),
            ],
            input=json.dumps({"candidate": candidate, "reference": reference}),
            text=True,
            capture_output=True,
            check=False,
            cwd=cwd,
            timeout=18,
            env={"PATH": os.defpath, "LANG": "C"},
        )
    except subprocess.TimeoutExpired:
        return {"status": "INCONCLUSIVE", "reason": "worker_timeout"}
    if proc.returncode:
        return {
            "status": "INCONCLUSIVE",
            "reason": "worker_error",
            "error": proc.stderr[-1200:],
        }
    return json.loads(proc.stdout)


def archive(path, content):
    encoded = json.dumps(
        content, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    path.write_bytes(gzip.compress(encoded, compresslevel=9, mtime=0))
    return sha(path.read_bytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cases = records()
    inputs = {}
    raw = {}
    with tempfile.TemporaryDirectory(prefix="board-ref-") as tmp:
        backend = Path(tmp) / "backend"
        cwd = Path(tmp) / "empty"
        cwd.mkdir()
        engine_digest = hashlib.sha256()
        for path in sorted((ROOT / "backend").rglob("*.py")):
            rel = path.relative_to(ROOT / "backend")
            if rel.parts[0] != "rulebreak":
                continue
            content = path.read_bytes()
            copy = backend / rel
            copy.parent.mkdir(exist_ok=True, parents=True)
            copy.write_bytes(content)
            engine_digest.update(str(rel).encode() + b"\0" + content)
        for case in cases:
            cid = case["id"]
            candidate = (HERE / "mutations" / f"{cid}.yaml").read_text()
            reference = (HERE / "games" / case["game"] / "model.yaml").read_text()
            inputs[cid] = (candidate, reference)
            raw[cid] = detect(candidate, reference, backend, cwd)
            raw[cid]["source_sha256"] = {
                "candidate": sha(candidate.encode()),
                "reference": sha(reference.encode()),
            }
    raw_hash = archive(args.out / "outputs.json.gz", raw)
    print(
        f"Frozen {len(raw)} blinded outputs. Starting independent scoring.", flush=True
    )
    rows = []
    for c in cases:
        ca, re = inputs[c["id"]]
        rows.append(grade(c, raw[c["id"]], ca, re, independent_distance))
    rows_hash = archive(args.out / "grades.json.gz", rows)
    info = {
        "schema_version": 1,
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "python_backend_sha256": engine_digest.hexdigest(),
        "outputs_sha256": raw_hash,
        "grades_sha256": rows_hash,
        "files_sha256": {
            str(p.relative_to(ROOT)): sha(p.read_bytes())
            for p in [
                HERE / "reference_worker.py",
                HERE / "reference_run.py",
                HERE / "reference_score.py",
                HERE / "oracle.py",
                HERE / "worker.py",
            ]
        },
        "input_pair_set_sha256": sha(
            json.dumps(
                {cid: r["source_sha256"] for cid, r in raw.items()},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ),
        "limits": {"depth": 8, "states": 12000, "seconds": 3.0, "process_seconds": 18},
        "overall": summary(rows),
        "by_split": {s: summary([r for r in rows if r["split"] == s]) for s in SPLITS},
    }
    for key in ("elapsed_ms", "rss_bytes"):
        samples = sorted(r[key] for r in raw.values() if key in r)
        info[key] = {
            "n": len(samples),
            "p95": samples[math.ceil(0.95 * len(samples)) - 1] if samples else None,
        }
    (args.out / "summary.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(info["overall"], ensure_ascii=False))
    if args.report:
        from reference_score import render_report

        args.report.write_text(render_report(info))


if __name__ == "__main__":
    main()

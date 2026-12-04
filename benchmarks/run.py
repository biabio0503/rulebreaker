"""Generate, execute and score versioned board-game trials without sharing labels."""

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

from build import ROOT, build, save
from score import grade, summarize


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT.parent), *args])


def historical_backend(ref, destination):
    revision = git("rev-parse", "--verify", ref + "^{commit}").decode().strip()
    with tarfile.open(
        fileobj=io.BytesIO(git("archive", revision, "backend"))
    ) as archive:
        for member in archive.getmembers():
            if (
                member.isfile()
                and member.name.startswith("backend/")
                and ".." not in Path(member.name).parts
            ):
                dst = destination / member.name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(archive.extractfile(member).read())
    return destination / "backend", revision


def detect(source, backend, workdir):
    started = time.perf_counter()
    try:
        res = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "worker.py"), str(backend)],
            check=False,
            cwd=workdir,
            input=source,
            capture_output=True,
            text=True,
            env={"PATH": os.defpath, "LANG": "C", "PYTHONDONTWRITEBYTECODE": "1"},
            timeout=18,
        )
        if res.returncode:
            return {
                "status": "CRASH",
                "exit": res.returncode,
                "error": res.stderr[-1600:],
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
            }
        return json.loads(res.stdout)
    except subprocess.TimeoutExpired:
        return {
            "status": "TIMEOUT",
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
        }


def code_hash(backend):
    digest = hashlib.sha256()
    for file in sorted(backend.rglob("*.py")):
        digest.update(
            str(file.relative_to(backend)).encode() + b"\0" + file.read_bytes()
        )
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split",
        choices=(
            "dev",
            "validation",
            "final",
            "first-final",
            "archive-validation",
            "primary",
            "all",
        ),
        default="dev",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="reconstruct anonymous inputs and validate ground truth before running",
    )
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument(
        "--revision",
        help="run engine from a local Git commit; default is current worktree",
    )
    parser.add_argument(
        "--game", action="append", help="limit to named game(s) for diagnosis"
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=False,
        help="output directory (default temporary, prints location)",
    )
    args = parser.parse_args()
    groups = {
        "primary": ["dev", "validation", "final"],
        "all": ["dev", "validation", "final", "first-final", "archive-validation"],
    }
    splits = groups.get(args.split, [args.split])
    if args.build or args.build_only:
        build(splits)
    if args.build_only:
        return
    cases = sorted(
        (
            r
            for split in splits
            for p in (ROOT / "ground_truth" / split).glob("*.json")
            for r in json.loads(p.read_text())
            if r["split"] in splits and (not args.game or r["game"] in args.game)
        ),
        key=lambda x: x["id"],
    )
    if not cases:
        parser.error("No materialized cases for selection. Use --build.")
    if not args.game and len(cases) != sum(
        {
            "dev": 90,
            "validation": 30,
            "final": 30,
            "first-final": 30,
            "archive-validation": 2,
        }[s]
        for s in splits
    ):
        parser.error("Incomplete selection. Rebuild before measuring the split.")
    output = args.out or Path(tempfile.mkdtemp(prefix="rulebreak-results-"))
    output.mkdir(exist_ok=True, parents=True)
    rows = []
    corpus = hashlib.sha256()
    with tempfile.TemporaryDirectory(prefix="rulebreak-blind-") as temp:
        scratch = Path(temp)
        backend, version = (
            historical_backend(args.revision, scratch / "checkout")
            if args.revision
            else (ROOT.parent / "backend", "worktree")
        )
        cwd = scratch / "empty"
        cwd.mkdir()
        # Freeze all blind outputs before any scoring. Seed-free sorted input order.
        raw = {}
        for case in cases:
            source = (ROOT / "mutations" / (case["id"] + ".yaml")).read_text()
            digest = hashlib.sha256(source.encode()).hexdigest()
            if digest != case["sha256"]:
                raise ValueError("Input changed since validation: " + case["id"])
            corpus.update(case["id"].encode() + digest.encode())
            raw[case["id"]] = detect(source, backend, cwd)
        with (output / "evidence.json.gz").open("wb") as f:
            f.write(
                gzip.compress(
                    json.dumps(raw, ensure_ascii=False, separators=(",", ":")).encode(),
                    mtime=0,
                )
            )
        for case in cases:
            rows.append(grade(case, raw[case["id"]]))
        summary = {
            "revision": version,
            "backend_sha256": code_hash(backend),
            "corpus_sha256": corpus.hexdigest(),
            "limits": {
                "depth": 8,
                "max_states": 12000,
                "timeout_s": 3,
                "max_candidates": 16,
                "patch_s": 3,
            },
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
            },
            "overall": summarize(rows),
            "expressible": summarize([r for r in rows if r["status"] != "UNSUPPORTED"]),
        }
        save(output / "cases.json", rows)
        save(output / "summary.json", summary)
        print(output, json.dumps(summary["overall"], ensure_ascii=False))


if __name__ == "__main__":
    main()

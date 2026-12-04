"""Freeze, collect in isolated processes, and grade after all predictions are received."""

import argparse
import gzip
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from grade import grade
from panel import BENCH, HERE, dump, key, panel
from panels import BOUNDS

spec = spec_from_file_location("v2runner", BENCH / "v2" / "run.py")
runner = module_from_spec(spec)
spec.loader.exec_module(runner)
REVISIONS = ("ed42483", "c48c5fb", "17eebab", "5e3ee52")
MANIFEST = HERE / "manifest.json"


def sha(data):
    return sha256(data).hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def inputs(cases):
    data = {}
    for ident, case in cases.items():
        payload = {
            "candidate": dump(case[2].model),
            "request": {"mode": "rules", "bounds": BOUNDS},
        }
        data[ident] = payload
        data[ident + "/repair"] = {**payload, "repair": True}
    return data


def manifest(cases, calibration):
    required = [
        HERE / name
        for name in (
            "panel.py",
            "grade.py",
            "compile_probe.py",
            "trial.py",
            "CONTRACT.md",
        )
    ]
    required.extend([BENCH / "oracle.py", BENCH / "worker.py"])
    required.extend(
        [
            BENCH / "v2" / name
            for name in (
                "evidence.py",
                "repair_audit.py",
                "run.py",
                "panels.py",
                "worker.py",
            )
        ]
    )
    return {
        "product_commits": {
            r: subprocess.check_output(
                ["git", "rev-parse", r + "^{commit}"], cwd=BENCH, text=True
            ).strip()
            for r in REVISIONS
        },
        "evaluator_files": {
            str(p.relative_to(BENCH)): sha(p.read_bytes()) for p in required
        },
        "calibration_moves": calibration,
        "input_sha256": sha(key(inputs(cases)).encode()),
        "cases": {
            i: {
                "source": c[0],
                "feature": c[1],
                "candidate": sha(dump(c[2].model).encode()),
                "original": sha(dump(c[3].model).encode()),
                "positive": c[4],
            }
            for i, c in cases.items()
        },
    }


def compress(data):
    return gzip.compress(key(data).encode(), mtime=0)


def collect(out, revision, data, jobs, commit):
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="rb-a-sparse-") as tmp:
        root = Path(tmp)
        archive = subprocess.check_output(
            ["git", "archive", commit, "backend/rulebreak"], cwd=BENCH.parent
        )
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root, filter="data")
        cwd = root / "empty"
        cwd.mkdir()
        backend = root / "backend"
        original = {
            i: p["candidate"] for i, p in data.items() if not i.endswith("/repair")
        }
        probe = subprocess.run(
            [sys.executable, "-I", "-B", str(HERE / "compile_probe.py"), str(backend)],
            cwd=cwd,
            env={"PATH": os.defpath, "LANG": "C"},
            input=key(list(original.values())),
            capture_output=True,
            text=True,
            check=True,
            timeout=20,
        )
        compiled = dict(zip(original, json.loads(probe.stdout), strict=True))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            raw = dict(
                pool.map(runner.worker, ((i, p, backend, cwd) for i, p in data.items()))
            )
    packed = compress({"predictions": raw, "compile": compiled})
    (out / "raw.json.gz").write_bytes(packed)
    write(
        out / "freeze.json",
        {
            "revision": revision,
            "commit": commit,
            "manifest_sha256": sha(MANIFEST.read_bytes()),
            "input_sha256": sha(key(data).encode()),
            "backend_archive_sha256": sha(archive),
            "predictions": len(raw),
            "raw_sha256": sha(packed),
            "workers": jobs,
        },
    )
    print(revision, len(raw), "predictions frozen", flush=True)


def aggregate(rows):
    return {
        "all": len(rows),
        "positives": sum(r["positive"] for r in rows),
        "compiled": sum(r["compiled"] for r in rows),
        "duty_breaches": sum(r["declared_breach"] for r in rows),
        **{
            k: sum(r[k] for r in rows)
            for k in (
                "reproduced",
                "reported",
                "replayed_and_attributed",
                "offered",
                "accepted",
                "equivalent",
                "strict",
                "normal_checked",
                "normal_preserved",
            )
        },
        "accepted_all_normals_preserved": sum(
            r["accepted"]
            and r["normal_checked"] > 0
            and r["normal_preserved"] == r["normal_checked"]
            for r in rows
        ),
        "accepted_with_checked_normals": sum(
            r["accepted"] and r["normal_checked"] > 0 for r in rows
        ),
        "statuses": dict(Counter(r["status"] for r in rows)),
        "repair_statuses": dict(Counter(str(r["repair_status"]) for r in rows)),
        "compiler_results": dict(Counter(r["compiler_result"] for r in rows)),
    }


def audit(out, cases, expected):
    # Import sorting and narrowing the compatibility probe did not change any
    # inputs or scoring rules. Retain the original collection-time manifest.
    original = HERE / "manifest-original.json"
    compatible = {sha(MANIFEST.read_bytes())}
    archive = json.loads(original.read_text())
    if all(expected[k] == archive[k] for k in expected if k != "evaluator_files"):
        compatible.add(sha(original.read_bytes()))
    captures = {}
    for rev in REVISIONS:
        folder = out / rev
        proof = json.loads((folder / "freeze.json").read_text())
        packed = (folder / "raw.json.gz").read_bytes()
        assert proof["commit"] == expected["product_commits"][rev] and proof[
            "raw_sha256"
        ] == sha(packed)
        assert (
            proof["manifest_sha256"] in compatible
            and proof["input_sha256"] == expected["input_sha256"]
        )
        captures[rev] = json.loads(gzip.decompress(packed))
        assert set(captures[rev]["predictions"]) == set(inputs(cases))
    common = {
        i
        for i in cases
        if all(data["compile"][i] == "compiled" for data in captures.values())
    }
    summary = {}
    for rev, data in captures.items():
        raw = data["predictions"]
        rows = {i: grade(case, raw[i], raw[i + "/repair"]) for i, case in cases.items()}
        for i, row in rows.items():
            row["compiler_result"] = data["compile"][i]
            row["compiled"] = row["compiler_result"] == "compiled"
        (out / rev / "rows.json.gz").write_bytes(compress(rows))
        report = {
            "all": aggregate(rows.values()),
            "common_compiler_support": aggregate([rows[i] for i in common]),
        }
        for keyname in ("game", "feature"):
            report[keyname] = {
                tag: aggregate([r for r in rows.values() if r[keyname] == tag])
                for tag in sorted({r[keyname] for r in rows.values()})
            }
        summary[rev] = report
    write(out / "aggregates.json", summary)
    print(json.dumps({r: d["all"] for r, d in summary.items()}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "collect", "grade"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=3)
    parser.add_argument("--revision", choices=REVISIONS)
    args = parser.parse_args()
    cases, calibration = panel()
    expected = manifest(cases, calibration)
    if args.stage == "freeze":
        if MANIFEST.exists():
            raise ValueError("Manifest already exists")
        write(MANIFEST, expected)
        return
    if json.loads(MANIFEST.read_text()) != expected:
        raise ValueError("Manifest changed")
    if args.out is None:
        parser.error("An output directory is required")
    if args.stage == "grade":
        audit(args.out, cases, expected)
        return
    data = inputs(cases)
    for rev in (args.revision,) if args.revision else REVISIONS:
        collect(args.out / rev, rev, data, args.jobs, expected["product_commits"][rev])


if __name__ == "__main__":
    main()

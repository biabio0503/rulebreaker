"""Compare the frozen synthetic opportunity tables with a fixed product revision."""

import argparse
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
CORPUS = HERE.parent / "synthetic-v1"


def read(row, field):
    data = (CORPUS / row[field]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == row["sha256"][field]
    return data


def collect(rows, commit):
    sys.path.insert(0, str(ROOT / "benchmarks/v2"))
    from run import worker

    output = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        empty = work / "empty"
        empty.mkdir()
        archive = subprocess.check_output(
            ["git", "archive", commit, "backend"], cwd=ROOT
        )
        subprocess.run(["tar", "-xf", "-", "-C", tmp], input=archive, check=True)
        for row in rows:
            contract = json.loads(read(row, "contract"))
            request = {
                "mode": "intent",
                "properties": contract["properties"],
                "bounds": {
                    "depth": 24,
                    "states": 12000,
                    "transitions": 1000000,
                    "seconds": 3,
                },
            }
            key, result = worker(
                (
                    row["case_id"],
                    {"candidate": read(row, "input").decode(), "request": request},
                    work / "backend",
                    empty,
                )
            )
            output[key] = result
    return output


def grade(rows, predictions):
    counts = defaultdict(Counter)
    for row in rows:
        truth = json.loads(read(row, "key"))["coverage"]
        r = predictions[row["case_id"]]
        stats = counts[row["split"]]
        stats["models"] += 1
        reports = r["contract_coverage"]["dynamic"]
        assert reports.keys() == truth.keys()
        for name, key in truth.items():
            observed = reports[name]
            expected_status = (
                "vacuous"
                if key["vacuous"]
                else "violated"
                if key["violation_count"]
                else "exercised"
            )
            stats["duties"] += 1
            stats["status_exact"] += observed["status"] == expected_status
            stats["opportunities_exact"] += (
                observed["opportunities"] == key["scope_count"]
            )
            stats["applications_exact"] += (
                observed["applications"] == key["applicable_count"]
            )
            stats["checks_exact"] += observed["checks"] == key["applicable_count"]
            stats["violations_exact"] += (
                observed["violations"] == key["violation_count"]
            )
            stats["expected_" + expected_status] += 1
            stats["correct_" + expected_status] += observed["status"] == expected_status
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["collect", "grade"])
    parser.add_argument("capture", type=Path)
    parser.add_argument("--revision", default="b2bd696")
    args = parser.parse_args()
    cases = json.loads((CORPUS / "splits.json").read_text())["cases"]
    if args.stage == "collect":
        with args.capture.open("xb") as dest:
            dest.write(
                gzip.compress(
                    json.dumps(collect(cases, args.revision), sort_keys=True).encode(),
                    mtime=0,
                )
            )
    else:
        print(
            json.dumps(
                grade(cases, json.loads(gzip.decompress(args.capture.read_bytes()))),
                indent=2,
            )
        )

"""Measure paired worker time/RSS on a fixed public development-only sample."""

import argparse
import hashlib
import json
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "benchmarks/v2"))
from inputs import payloads
from run import worker


def summary(values):
    ordered = sorted(values)
    return {
        "median": statistics.median(ordered),
        "p95": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "max": ordered[-1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    args = parser.parse_args()
    sample = sorted(
        (key, value)
        for key, value in payloads("legacy", False, "dev").items()
        if key.endswith("/intent")
    )[::10]
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        empty = tmp / "empty"
        empty.mkdir()
        revs = {}
        for version, rev in vars(args).items():
            revs[version] = subprocess.check_output(
                ["git", "rev-parse", rev], text=True
            ).strip()
            git = subprocess.run(
                ["git", "archive", revs[version], "backend"],
                capture_output=True,
                check=True,
            )
            (tmp / version).mkdir()
            subprocess.run(
                ["tar", "-xf", "-", "-C", str(tmp / version)],
                input=git.stdout,
                check=True,
            )
        for repeat in range(3):
            for index, (key, payload) in enumerate(sample):
                order = list(revs)
                if (index + repeat) % 2:
                    order.reverse()
                for name in order:
                    _, output = worker((key, payload, tmp / name / "backend", empty))
                    rows.append(
                        {
                            "repeat": repeat + 1,
                            "case": hashlib.sha256(key.encode()).hexdigest()[:12],
                            "version": name,
                            "ms": output["elapsed_ms"],
                            "rss_bytes": output["rss_bytes"],
                            "states": output["states"],
                            "transitions": output["transitions"],
                            "reason": output["reason"],
                        }
                    )
    print(
        json.dumps(
            {
                "revisions": revs,
                "rows": rows,
                "summary": {
                    name: {
                        measure: summary(
                            [row[measure] for row in rows if row["version"] == name]
                        )
                        for measure in ["ms", "rss_bytes"]
                    }
                    for name in revs
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

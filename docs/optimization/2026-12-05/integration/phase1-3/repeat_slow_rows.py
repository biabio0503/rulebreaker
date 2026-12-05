"""Repeat only the prespecified cost outliers; keep product inputs anonymous."""

import gzip
import hashlib
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "benchmarks/v2"))
from run import payloads, worker


def main():
    selected = {}
    for record in gzip.decompress(
        (HERE / "case-deltas.jsonl.gz").read_bytes()
    ).splitlines():
        row = json.loads(record)
        if row["before"] == "baseline_rerun" and row["slower_2x_and_50ms"]:
            selected.setdefault(row["panel"], set()).add(row["case"])
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        empty = temp / "empty"
        empty.mkdir()
        for rev in ["ceb8405", "b307b88"]:
            (temp / rev).mkdir()
            data = subprocess.check_output(["git", "archive", rev, "backend"])
            subprocess.run(
                ["tar", "-xf", "-", "-C", temp / rev], input=data, check=True
            )
        for panel, ids in selected.items():
            suite, split = panel.split("-", 1)
            assert suite in ("v2", "crosswalk")
            for key, payload in payloads(
                "new" if suite == "v2" else "legacy", False, split
            ).items():
                case = hashlib.sha256(
                    json.dumps([panel, key], separators=(",", ":")).encode()
                ).hexdigest()[:16]
                if case not in ids:
                    continue
                for repeat in range(3):
                    order = ["ceb8405", "b307b88"]
                    for rev in order if repeat % 2 == 0 else order[::-1]:
                        _, r = worker((key, payload, temp / rev / "backend", empty))
                        rows.append(
                            {
                                "revision": rev,
                                "repeat": repeat + 1,
                                "case": case,
                                "ms": r["elapsed_ms"],
                                "states": r["states"],
                                "transitions": r["transitions"],
                                "reason": r["reason"],
                                "rss_bytes": r["rss_bytes"],
                            }
                        )
    assert len(rows) == 6 * sum(map(len, selected.values()))
    summary = {
        case: {
            rev: statistics.median(
                x["ms"] for x in rows if x["case"] == case and x["revision"] == rev
            )
            for rev in ["ceb8405", "b307b88"]
        }
        for ids in selected.values()
        for case in ids
    }
    (HERE / "repeat-slow-rows.json").write_text(
        json.dumps({"rows": rows, "median_ms": summary}, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()

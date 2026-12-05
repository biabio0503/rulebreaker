"""Compare frozen model-level outcomes against the previous integrated product."""

import argparse
import gzip
import json
from pathlib import Path

COSTS = {"elapsed_ms", "wall_ms", "rss_bytes"}


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def paired(before, after):
    if before.keys() != after.keys():
        raise ValueError("cohort or arm mismatch")
    return {
        "paired": len(before),
        "same": sum(before[key] == after[key] for key in before),
    }


def graded(folder, panel, identity, arm=None):
    grades = read(folder / panel / "grades.json.gz")
    rows = grades["rows"] if isinstance(grades, dict) else grades
    return {
        (row[identity], row["arm"]): {k: v for k, v in row.items() if k not in COSTS}
        for row in rows
        if arm is None or row["arm"] == arm
    }


def compare(current, historical):
    summary = {}
    for part in ("dev", "validation"):
        panel = f"e1-{part}"
        summary[panel] = paired(
            graded(historical, panel, "case_id"), graded(current, panel, "case_id")
        )
        panel = f"graph-{part}"
        previous, final = (
            read(folder / panel / "grades.json") for folder in (historical, current)
        )
        summary[panel] = paired(
            {r["case"]: r for r in previous["rows"]},
            {r["case"]: r for r in final["rows"]},
        )
        for strategy in ("off", "dependency"):
            panel = f"symmetry-{'test' if part == 'validation' else part}-{strategy}"
            previous, final = (
                read(folder / (panel + ".json")) for folder in (historical, current)
            )
            summary[panel] = paired(
                {r["label"]: r for r in previous["details"]},
                {r["label"]: r for r in final["details"]},
            )
    for part in ("dev", "validation", "fixed-dev", "fixed-validation", "public-dev"):
        panel = f"resource-{part}"
        previous = graded(historical, panel, "id", "exchange")
        final = graded(current, panel, "id", "exchange")
        summary[panel] = paired(previous, final)
        for field in ("hits", "causes"):
            old, new = (
                {(key, event) for key, row in rows.items() for event in row[field]}
                for rows in (previous, final)
            )
            summary[panel][f"{field}_gained"] = len(new - old)
            summary[panel][f"{field}_lost"] = len(old - new)
    for name in ("coverage", "coverage-frozen"):
        previous, final = (
            read(folder / (name + ".json")) for folder in (historical, current)
        )
        summary[name] = {"same": previous == final}
    previous, final = (read(folder / "cause.json") for folder in (historical, current))
    summary["cause"] = {
        "denominator": final["denominator"],
        "counts_equal": previous["counts"] == final["counts"],
    }
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path)
    parser.add_argument("historical", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    result = compare(args.current, args.historical)
    args.out.write_text(json.dumps(result, indent=2) + "\n")

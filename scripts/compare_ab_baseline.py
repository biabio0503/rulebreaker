"""Check public predictions and grades against the last submission, by trial ID."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

PANELS = (
    "v1-dev",
    "v1-validation",
    "v1-final",
    "v1-first-final",
    "v1-archive-validation",
    "crosswalk-dev",
    "crosswalk-validation",
    "crosswalk-final",
    "v2-dev",
    "v2-validation",
)
HISTORICAL = Path("docs/evidence/c-deadline/fix-official")
COST = {"elapsed_ms", "peak_rss_bytes", "rss_bytes"}
# These fields were empty on single-model executions in the original wire format.
RETIRED = {
    "reference_hash": None,
    "dependent_observations": {},
    "reference_initial": {},
    "reference_moves": [],
    "reference_trace": [],
}


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def normalize(value):
    if isinstance(value, list):
        return [normalize(item) for item in value]
    if isinstance(value, dict):
        return {
            key: normalize(item)
            for key, item in value.items()
            if not (key in RETIRED and item == RETIRED[key])
        }
    return value


def snapshot(folder, legacy):
    predictions = folder / ("evidence.json.gz" if legacy else "raw.json.gz")
    if not legacy:
        assert (
            read(folder / "freeze.json")["raw_sha256"]
            == hashlib.sha256(predictions.read_bytes()).hexdigest()
        )
    raw = read(predictions)
    grades = read(folder / ("cases.json" if legacy else "rows.json.gz"))
    indexed = {
        row["id"] if legacy else f"{row['id']}/{row['mode']}": row for row in grades
    }
    assert len(indexed) == len(grades) and set(indexed) == set(raw)
    return raw, indexed


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def compare(before, after):
    result = {"panels": {}, "different": []}
    for panel in PANELS:
        legacy = panel.startswith("v1-")
        old = snapshot(before / panel, legacy)
        new = snapshot(after / panel, legacy)
        counts = Counter()
        for label, left, right in zip(("predictions", "grades"), old, new, strict=True):
            keep = {
                key for key in left if legacy or key.endswith(("/rules", "/intent"))
            }
            assert keep == set(right), f"{panel}: public trial keys changed"
            for key in sorted(keep):
                a, b = [
                    normalize({k: v for k, v in row.items() if k not in COST})
                    for row in (left[key], right[key])
                ]
                if canonical(a) == canonical(b):
                    counts["matching_" + label] += 1
                else:
                    result["different"].append(
                        {
                            "panel": panel,
                            "trial": key,
                            "kind": label,
                            "fields": sorted(
                                k
                                for k in a.keys() | b.keys()
                                if k not in a
                                or k not in b
                                or canonical(a[k]) != canonical(b[k])
                            ),
                        }
                    )
            counts["rows"] = len(keep)
        result["panels"][panel] = dict(counts)
    assert sum(p["rows"] for p in result["panels"].values()) == 506
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--before", default=HISTORICAL, type=Path)
    args = parser.parse_args()
    comparison = compare(args.before, args.capture)
    print(json.dumps(comparison, indent=2))
    raise SystemExit(bool(comparison["different"]))

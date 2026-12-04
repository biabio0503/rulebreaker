"""Summarize both captures and the separate counters after packet verification."""

import argparse
import gzip
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(
        gzip.decompress(path.read_bytes())
        if path.suffix == ".gz"
        else path.read_bytes()
    )


def distribution(values):
    ordered = sorted(values)
    return (
        {
            "n": len(ordered),
            "mean": mean(ordered),
            "median": median(ordered),
            "p95": ordered[math.ceil(0.95 * len(ordered)) - 1],
            "max": max(ordered),
        }
        if ordered
        else {}
    )


def costs(packet, row, diag):
    # Frozen grader keeps one claim per (property, source locations, word), in
    # finding order. Require the word/property match before using its target.
    seen = set()
    claims = iter(row["claims"])
    confirmed, targets = [], {}
    for w, attempts in zip(packet["findings"], diag["finding_attempts"], strict=True):
        if w["certainty"] != "CONFIRMED":
            continue
        confirmed.append(attempts)
        key = json.dumps(
            [w[k] for k in ("property_id", "locations", "moves")], sort_keys=True
        )
        if key in seen:
            continue
        seen.add(key)
        claim = next(claims)
        assert (claim["property"], claim["word"]) == (w["property_id"], w["moves"])
        for target in claim["matched"]:
            targets[target] = min(attempts, targets.get(target, attempts))
    assert next(claims, None) is None
    return {
        "first_confirmed": min(confirmed) if confirmed else None,
        "first_target": min(targets.values()) if targets else None,
        "all_targets": max(targets.values()) if row["detected"] else None,
    }


def summarize(rows):
    legal = sum(r["legal"] for r in rows)
    duplicates = sum(r["duplicates"] for r in rows)
    return {
        "cases": len(rows),
        "elapsed_ms": distribution([r["elapsed_ms"] for r in rows]),
        "max_rss_mib": max(r["rss_bytes"] for r in rows) / 2**20,
        "states_sum": sum(r["states"] for r in rows),
        "states_max": max(r["states"] for r in rows),
        "attempts_sum": sum(r["transitions"] for r in rows),
        "legal": legal,
        "duplicates": duplicates,
        "duplicate_fraction": duplicates / legal,
        "max_depth": max(r["max_depth"] for r in rows),
        "reasons": Counter(r["reason"] for r in rows),
        "cost_attempts": {
            key: distribution([r[key] for r in rows if r[key] is not None])
            for key in ("first_confirmed", "first_target", "all_targets")
        },
        "positives": sum(r["positive"] for r in rows),
        "target_hits": sum(r["detected"] for r in rows),
        "exact_causes": sum(r["cause"] for r in rows),
    }


def diagnostics(panel):
    return {
        d["id"]: d
        for d in map(json.loads, (panel / "diagnostics.jsonl").read_text().splitlines())
    }


def historical_rows(panel):
    rows = []
    packets = load(panel / "evidence.json.gz")
    counts = diagnostics(panel)
    for r in load(panel / "cases.json"):
        d = counts[r["id"]]
        targets = [
            cost
            for claim, cost in zip(r["claims"], d["finding_attempts"], strict=True)
            if claim["matched"]
        ]
        rows.append(
            r
            | d
            | {
                "first_target": min(targets, default=None),
                "all_targets": min(targets) if r["detected"] else None,
                "first_confirmed": min(d["finding_attempts"], default=None),
                "reason": packets[r["id"]]["cutoff"] or "completed_within_depth",
                "positive": r["role"] == "mutant",
                "cause": r["identified"],
                "rss_bytes": r["peak_rss_bytes"],
            }
        )
    return rows


def read_version(version):
    by_mode = defaultdict(list)
    historical = []
    for split in ("dev", "validation"):
        historical += historical_rows(version / ("v1-" + split))
        for name in ("v2", "crosswalk"):
            panel = version / f"{name}-{split}"
            packets = load(panel / "raw.json.gz")
            diags = diagnostics(panel)
            for row in load(panel / "rows.json.gz"):
                key = row["id"] + "/" + row["mode"]
                diag = diags[key]
                by_mode[row["mode"]].append(row | diag | costs(packets[key], row, diag))
    by_mode["all_v2"] = [row for group in by_mode.values() for row in group]
    by_mode["v1"] = historical
    return {k: summarize(v) for k, v in by_mode.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=HERE)
    root = parser.parse_args().root
    print(
        json.dumps(
            {v: read_version(root / v) for v in ("before", "after")},
            indent=2,
            sort_keys=True,
        )
    )

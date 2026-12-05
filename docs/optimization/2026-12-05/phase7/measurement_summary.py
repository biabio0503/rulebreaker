"""Pool counts across public rows; nearest-rank tails and actual return-time counters."""

import gzip
import json
from collections import Counter
from pathlib import Path
from statistics import median

from measure import stats

HERE = Path(__file__).resolve().parent


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def summarize(rows):
    attempts = sum(r["search"].get("attempts", 0) for r in rows)
    inserted = sum(r["search"].get("insertions", 0) for r in rows)
    revisited = sum(r["search"].get("revisits", 0) for r in rows)
    roots = sum(bool(r["search"]) for r in rows)
    first = [
        r["search"]["first_witness_ms"]
        for r in rows
        if r["search"].get("first_verified")
    ]
    duties = {}
    for row in rows:
        for key, (n, ns) in row["search"].get("duties", {}).items():
            entry = duties.setdefault(key.split("/")[0], [0, 0])
            entry[0] += n
            entry[1] += ns
    return {
        "rows": len(rows),
        "measured_searches": roots,
        "unchanged": sum(r["same"] for r in rows),
        "attempts": attempts,
        "insertions_including_root": inserted,
        "revisits": revisited,
        "legal_successor_probes": inserted - roots + revisited,
        "revisit_fraction": revisited / (inserted - roots + revisited),
        "first_valid_count": len(first),
        "first_valid_ms": stats(first),
        "duties_calls_ns": duties,
        "instrumented_worker_ms": stats([r["instrumented_ms"] for r in rows]),
        "plain_worker_ms": stats([r["plain_ms"] for r in rows]),
        "peak_rss_mib": {
            name: max(r[name + "_rss"] for r in rows) / 2**20
            for name in ("plain", "instrumented")
        },
        "statuses": dict(Counter(r["status"] for r in rows)),
        "reasons": dict(Counter(str(r["reason"]) for r in rows)),
    }


def public_risk_counts():
    counts = Counter()
    for panel in sorted((HERE / "e0").iterdir()):
        if not (panel / "raw.json.gz").exists():
            continue
        packets = read(panel / "raw.json.gz")
        for grade in read(panel / "rows.json.gz"):
            packet = packets[f"{grade['id']}/{grade['mode']}"]
            risks = sum(w["certainty"] == "POTENTIAL_RISK" for w in packet["findings"])
            counts.update(
                rows=1,
                risk_warned=bool(risks),
                potential_risks=risks,
                controls=not grade["positive"],
                warned_controls=not grade["positive"] and bool(risks),
            )
    return counts


def main():
    (HERE / "e0-risk-counts.json").write_text(
        json.dumps(public_risk_counts(), indent=2) + "\n"
    )
    rows = read(HERE / "public-probe.json.gz")
    profiles = read(HERE / "final-trials.json")
    legacy = read(HERE / "v1-duties.json.gz")
    explicit_first = [
        r["search"]["first_witness_ms"]
        for r in rows
        if r["search"].get("first_verified")
        and r["search"].get("first_certainty") != "POTENTIAL_RISK"
    ]
    profiled = [r for r in profiles["rows"] if r["arm"] == "instrumented"]
    keys = [z[:2] for z in profiled[0]["profile"]]
    perf = {
        fn: {
            "calls": next(
                z[2] for z in profiled[0]["profile"] if z[:2] == [module, fn]
            ),
            "median_inclusive_ms": median(
                next(z[-1] for z in r["profile"] if z[:2] == [module, fn])
                for r in profiled
            ),
        }
        for module, fn in keys
    }
    out = {
        "public": {
            name: summarize(group)
            for name, group in [
                ("all", rows),
                ("v1", [r for r in rows if r["panel"].startswith("v1-")]),
                ("v2_ab", [r for r in rows if not r["panel"].startswith("v1-")]),
            ]
        },
        "independently_validated_first_confirmed": {
            "rows": len(explicit_first),
            "ms": stats(explicit_first),
        },
        "v1_supplementary_duty_timing": summarize(legacy),
        "development_profile": perf,
        "development_comparison": profiles["summary"],
    }
    (HERE / "measurement-summary.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()

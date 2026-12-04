"""Compare the non-cost public packets, grades and matched-work timing series."""

import argparse
import gzip
import hashlib
import json
import statistics
from pathlib import Path

from measure import CAPS, HERE, MODES, summary


def read(path):
    return json.loads(
        gzip.decompress(path.read_bytes())
        if path.suffix == ".gz"
        else path.read_bytes()
    )


def packet_key(row):
    return f"{row['panel']}/{row['id']}/{row['mode']}"


def public(directory):
    sides = []
    for side in ("base", "fix"):
        folder = directory / f"{side}-public"
        freeze = read(folder / "freeze.json")
        raw_path = folder / "raw.json.gz"
        assert hashlib.sha256(raw_path.read_bytes()).hexdigest() == freeze["raw_sha256"]
        grades = {packet_key(r): r for r in read(folder / "grades.json.gz")}
        sides.append((freeze, read(raw_path), grades))
    base, fix = sides
    for k in ("input_digests", "baseline_proofs", "scope"):
        assert base[0][k] == fix[0][k]
    output = {}
    for idx, name in [(1, "packets"), (2, "grades")]:
        a, b = base[idx], fix[idx]
        assert a.keys() == b.keys() == base[0]["input_digests"].keys() and len(a) == 486
        changes = {}
        for key in a:
            for field in (a[key].keys() | b[key].keys()) - {"elapsed_ms", "rss_bytes"}:
                if (
                    field not in a[key]
                    or field not in b[key]
                    or json.dumps(a[key][field], sort_keys=True)
                    != json.dumps(b[key][field], sort_keys=True)
                ):
                    changes.setdefault(key, []).append(field)
        output[name] = {
            "equal": len(a) - len(changes),
            "total": len(a),
            "changes": changes,
        }
    output["revisions"] = [s[0]["revision"] for s in sides]
    output["results"] = {}
    for side in ("base", "fix"):
        panels = read(directory / f"{side}-public/summary.json")["panels"]
        modes = output["results"][side] = {}
        for mode, metrics in panels["selected"].items():
            outside = [
                ms[mode]["augmented_recall"]
                for panel, ms in panels.items()
                if panel.endswith(("validation", "final"))
            ]
            modes[mode] = {
                k: metrics[k]
                for k in (
                    "augmented_recall",
                    "official_recall",
                    "official_normal_fp",
                    "normal_cases_with_automatic_difference",
                    "normal_automatic_reports",
                    "automatic_valid",
                    "official_claims",
                    "original_confirmed_witnesses_missing",
                    "worker_ms",
                    "rss_bytes",
                    "transitions",
                    "observation_limits",
                )
            }
            modes[mode]["outside_dev"] = [sum(x) for x in zip(*outside, strict=True)]
    return output


def timing(directory):
    result = {}
    primary_digests = {cap: set() for cap in CAPS}
    for side, kind, expected in [
        ("base", "native", 3),
        ("fix", "native", 3),
        ("base", "events", 2),
        ("fix", "events", 2),
        ("base", "no-buffer", 1),
    ]:
        files = sorted(directory.glob(f"{side}-{kind}*.json.gz"))
        assert len(files) == expected
        rows = []
        for file in files:
            series = read(file)
            assert series["kind"] == kind
            for row in series["rows"]:
                if row["cap"] in primary_digests:
                    primary_digests[row["cap"]].update(
                        row[m]["primary_sha256"] for m in MODES
                    )
            rows.extend(series["rows"])
        groups = summary(rows)
        for key, group in groups.items():
            samples = [r for r in rows if key == f"{r['budget_ms']}ms/{r['cap']}"]
            for m in MODES:
                group["modes"][m]["before_target"] = sum(
                    r[m]["attempts"] < 370 for r in samples
                )
            if kind != "native":
                deltas = [
                    r["focused"]["discovered_ms"] - r["off"]["discovered_ms"]
                    for r in samples
                    if all(r[m]["discovered_ms"] is not None for m in MODES)
                ]
                group["paired_discovery_delta_median_ms"] = (
                    statistics.median(deltas) if deltas else None
                )
        result[f"{side}-{kind}"] = groups
    assert all(len(digests) == 1 for digests in primary_digests.values())
    result["fixed_work_primary_sha256"] = {
        cap: next(iter(values)) for cap, values in primary_digests.items()
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=HERE)
    directory = parser.parse_args().directory
    out = {"timing": timing(directory), "public": public(directory)}
    (directory / "comparison.json").write_text(json.dumps(out, indent=2) + "\n")

"""Compare case IDs, semantic predictions, graded rows and costs on frozen captures."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "search-result"))
from compare_semantics import load, semantic

PANELS = (
    "v1-dev",
    "crosswalk-dev",
    "v2-dev",
    "v1-validation",
    "crosswalk-validation",
    "v2-validation",
    "v1-final",
    "crosswalk-final",
    "v1-first-final",
    "v1-archive-validation",
)


def capture(folder, panel):
    import hashlib

    folder = folder / panel
    v1 = panel.startswith("v1-")
    proof = load(folder, "summary.json" if v1 else "freeze.json")
    fields = (
        ("limits", "corpus_sha256")
        if v1
        else (
            "input_sha256",
            "worker_sha256",
            "contract_sha256",
            "eligibility_sha256",
            "count",
            "repair_requested",
        )
    )
    name = "evidence.json.gz" if v1 else "raw.json.gz"
    if not v1:
        assert (
            hashlib.sha256((folder / name).read_bytes()).hexdigest()
            == proof["raw_sha256"]
        )
    raw = load(folder, name)
    rows = load(folder, "cases.json" if v1 else "rows.json.gz")
    indexed = {(r["id"], r.get("mode", "V1")): r for r in rows}
    assert len(indexed) == len(rows) == len(raw)
    return {k: proof[k] for k in fields}, raw, indexed


def metrics(rows):
    positive = [r.get("positive", r.get("role") == "mutant") for r in rows]
    claims = [c for r in rows for c in r["claims"]]
    hits = sum(r["detected"] for r in rows)
    wrong = sum(
        bool(r["claims"]) and not r["detected"]
        if "role" in r
        else any(not c["matched"] for c in r["claims"])
        for r in rows
    )
    times = sorted(r["elapsed_ms"] for r in rows)
    return {
        "rows": len(rows),
        "recall": [hits, sum(positive)],
        "case_precision": [hits, hits + wrong],
        "normal_fp": [
            sum(not p and bool(r["claims"]) for r, p in zip(rows, positive)),
            positive.count(False),
        ],
        "target_warnings": [
            sum(
                bool(c["matched"])
                for r in rows
                if "role" not in r or r["status"] == "COMPLETE"
                for c in r["claims"]
            ),
            len(claims),
        ],
        "replayed": [sum(c["replayed"] for c in claims), len(claims)],
        "status": dict(Counter(r["status"] for r in rows)),
        "median_ms": median(times),
        "p95_ms": times[ceil(0.95 * len(times)) - 1],
        "sum_worker_s": round(sum(times) / 1000, 3),
    }


def compare(before, after, panels):
    changes = {k: [] for k in ("new", "lost", "new_normal_fp", "lost_normal_fp")}
    proofs = {}
    left, right = defaultdict(list), defaultdict(list)
    for panel in panels:
        a, x, old = capture(before, panel)
        b, y, new = capture(after, panel)
        assert a == b and old.keys() == new.keys() and x.keys() == y.keys(), panel
        proofs[panel] = {
            "input": a,
            "rows": len(old),
            "identical_non_time_predictions": sum(
                semantic(v) == semantic(y[k]) for k, v in x.items()
            ),
            "identical_non_time_grades": sum(
                semantic(v) == semantic(new[k]) for k, v in old.items()
            ),
        }
        for key, row in old.items():
            other = new[key]
            if row["detected"] != other["detected"]:
                changes["new" if other["detected"] else "lost"].append([panel, *key])
            if not row.get("positive", row.get("role") == "mutant") and bool(
                row["claims"]
            ) != bool(other["claims"]):
                changes[
                    "new_normal_fp" if other["claims"] else "lost_normal_fp"
                ].append([panel, *key])
            group = (
                "archive"
                if panel in ("v1-archive-validation", "v1-first-final")
                else "primary"
            )
            left[group, key[1]].append(row)
            right[group, key[1]].append(other)
    return {
        "panels": proofs,
        "changes": changes,
        "scores": {
            f"{g}/{m}": {"before": metrics(left[g, m]), "after": metrics(rows)}
            for (g, m), rows in right.items()
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--panels", choices=PANELS, nargs="+", default=PANELS)
    args = p.parse_args()
    print(json.dumps(compare(args.before, args.after, args.panels), indent=2))

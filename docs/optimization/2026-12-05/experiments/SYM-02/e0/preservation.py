"""Compare the same public trial IDs and witness observations before and after."""

import argparse
import collections
import gzip
import json
import sys
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def evidence(row, v1):
    if v1:
        return collections.Counter(canonical(item) for item in row.get("reports", []))
    observations = row.get("findings") or (
        [row["witness"]] if row.get("witness") else []
    )
    # Causes have a separate exact-source test below. Preserve every recorded
    # property, condition, actor, observed values, source locations, trace and graph.
    fields = (
        "actor",
        "actual",
        "basis",
        "certainty",
        "certificate",
        "condition",
        "expected",
        "first_violation_step",
        "initial",
        "kind",
        "locations",
        "loop_start",
        "moves",
        "observed",
        "property_id",
        "source",
        "trace",
    )
    return collections.Counter(
        canonical({f: w.get(f) for f in fields}) for w in observations
    )


def compare(root, before, after):
    sys.path.insert(0, str(root / "scripts"))
    from compare_ab_baseline import PANELS, snapshot

    groups = collections.defaultdict(collections.Counter)
    changed = []
    detail = []
    for panel in PANELS:
        v1 = panel.startswith("v1-")
        lraw, lgrade = snapshot(before / panel, v1)
        rraw, rgrade = snapshot(after / panel, v1)
        assert set(lraw) == set(rraw) and set(lgrade) == set(rgrade), panel
        for k in sorted(lraw):
            lg, rg = lgrade[k], rgrade[k]
            group = "V1" if v1 else {"rules": "A", "intent": "B"}[rg["mode"]]
            left, right = evidence(lraw[k], v1), evidence(rraw[k], v1)
            cause = "identified" if v1 else "cause"
            counts = {
                "rows": 1,
                "prior_detections": int(lg["detected"]),
                "prior_exact_causes": int(lg[cause]),
                "prior_witnesses": left.total(),
                "retained_witnesses": (left & right).total(),
                "lost_witnesses": (left - right).total(),
                "added_witnesses": (right - left).total(),
                "lost_detections": int(lg["detected"] and not rg["detected"]),
                "new_detections": int(rg["detected"] and not lg["detected"]),
                "lost_exact_causes": int(lg[cause] and not rg[cause]),
                "new_exact_causes": int(rg[cause] and not lg[cause]),
            }
            if any(
                counts[n]
                for n in (
                    "lost_witnesses",
                    "lost_detections",
                    "lost_exact_causes",
                    "new_exact_causes",
                    "new_detections",
                    "added_witnesses",
                )
            ):
                changed.append({"panel": panel, "key": k, **counts})
            groups[group].update(counts)
            groups["all"].update(counts)
            detail.append({"panel": panel, "trial": k, "group": group, **counts})
    assert groups["all"]["rows"] == 506
    return {"by_mode": groups, "changed": changed}, detail


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "before", "after", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    result, detail = compare(args.root, args.before, args.after)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    rows = args.out.with_suffix(".jsonl.gz")
    rows.write_bytes(
        gzip.compress("".join(canonical(r) + "\n" for r in detail).encode(), mtime=0)
    )
    print(json.dumps(result["by_mode"]["all"]))
    assert not any(
        result["by_mode"]["all"][n]
        for n in ("lost_detections", "lost_witnesses", "lost_exact_causes")
    )

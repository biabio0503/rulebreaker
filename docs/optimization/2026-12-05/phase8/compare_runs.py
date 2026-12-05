"""Compare all frozen rows, including zero-alarm rows, without changing the scorer."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "scripts"))
from compare_ab_baseline import COST, PANELS, snapshot


def compare(reference, candidate, dev):
    counts = Counter()
    by_mode = {}
    for panel in PANELS:
        if dev and not panel.endswith("-dev"):
            continue
        v1 = panel.startswith("v1")
        a, b = (snapshot(path / panel, v1) for path in (reference, candidate))
        assert a[0].keys() == b[0].keys()
        for key in a[0]:
            mode = "V1" if v1 else ("A" if key.endswith("/rules") else "B")
            row = Counter(rows=1)
            for field, rows in zip(
                ("prediction", "grade"), zip(a, b, strict=True), strict=True
            ):
                left, right = [
                    {k: v for k, v in m[key].items() if k not in COST} for m in rows
                ]
                row[field + "_equal"] = left == right
            for field in ("detected", "identified" if v1 else "cause"):
                old, new = bool(a[1][key][field]), bool(b[1][key][field])
                tag = "cause" if field == "identified" else field
                row[f"{tag}_after"] = new
                row[f"{tag}_gained"] = new and not old
                row[f"{tag}_lost"] = old and not new
            counts.update(row)
            by_mode.setdefault(mode, Counter()).update(row)
    assert counts["rows"] == (284 if dev else 506)
    return {"total": counts, "by_mode": by_mode}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--dev", action="store_true")
    args = parser.parse_args()
    print(json.dumps(compare(args.reference, args.candidate, args.dev), indent=2))

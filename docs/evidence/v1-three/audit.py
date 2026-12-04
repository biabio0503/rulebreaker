"""Check per-case search extent and summarize evidence from archived public runs."""

import argparse
import gzip
import json
from pathlib import Path


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def audit(before, after, selected):
    states = {"V1": 0, "V2": 0}
    v2_transitions = 0
    cases = {key: {} for key in selected}
    non_target_changes = {}
    v2_count = v1_count = 0
    for panel in sorted(before.iterdir()):
        if not panel.is_dir():
            continue
        other = after / panel.name
        if panel.name.startswith("v1-"):
            old = read(panel / "evidence.json.gz")
            new = read(other / "evidence.json.gz")
            assert old.keys() == new.keys()
            v1_count += len(old)
            old_grades = {r["id"]: r for r in read(panel / "cases.json")}
            new_grades = {r["id"]: r for r in read(other / "cases.json")}
            for key, report in old.items():
                assert report["visited"] == new[key]["visited"]
                states["V1"] += report["visited"]
                a, b = old_grades[key], new_grades[key]
                if key in cases:
                    cases[key]["V1"] = [a["detected"], b["detected"]]
                delta = sum(not c["matched"] for c in b["claims"]) - sum(
                    not c["matched"] for c in a["claims"]
                )
                if delta:
                    non_target_changes[panel.name + "/" + key] = delta
            continue
        old = read(panel / "raw.json.gz")
        new = read(other / "raw.json.gz")
        assert old.keys() == new.keys()
        v2_count += len(old)
        for key, left in old.items():
            right = new[key]
            assert {
                k: v for k, v in left.items() if k not in ("elapsed_ms", "rss_bytes")
            } == {
                k: v for k, v in right.items() if k not in ("elapsed_ms", "rss_bytes")
            }
            states["V2"] += right["states"]
            v2_transitions += right["transitions"]
        previous = {(r["id"], r["mode"]): r for r in read(panel / "rows.json.gz")}
        for r in read(other / "rows.json.gz"):
            key, mode = r["id"], r["mode"]
            if key in cases:
                raw = new[f"{key}/{mode}"]
                cases[key][mode] = {
                    "target_before_after": [
                        previous[key, mode]["detected"],
                        r["detected"],
                    ],
                    "status": raw["status"],
                    "checked": raw["coverage"],
                    "findings": [
                        [f["property_id"], f["certainty"]] for f in raw["findings"]
                    ],
                }
    assert (v1_count, v2_count) == (182, 486)
    return {
        "v1_predictions": v1_count,
        "identical_v2_predictions_excluding_time_and_rss": v2_count,
        "identical_visited_states": states,
        "identical_v2_transitions": v2_transitions,
        "v1_non_target_warning_changes": non_target_changes,
        "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    selected = [
        c["id"] for c in read(Path(__file__).with_name("history.json"))["cases"]
    ]
    print(
        json.dumps(audit(args.before, args.after, selected), sort_keys=True, indent=2)
    )

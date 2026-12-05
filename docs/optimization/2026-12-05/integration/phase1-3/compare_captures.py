"""Check frozen receipts by public row key. Publish opaque case identifiers and deltas."""

import gzip
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_ab_baseline import COST, PANELS, snapshot

BASE = HERE.parents[1]
EXP = BASE / "experiments"
SOURCES = {
    "historical": BASE / "capture",
    "phase1": EXP / "CAUSE-01/final-public",
    "phase2": EXP / "SYM-02/e0/capture",
    "phase3": EXP / "COVERAGE-03/official",
    "phase12": HERE / "phase12",
    "baseline_rerun": HERE / "baseline",
    "final": HERE / "final",
}
OUT = {"contracts": {}, "comparisons": {}, "extents": {}, "per_panel_cost": {}}
rows = []


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def evidence(raw, v1):
    if v1:
        return raw["reports"]
    return [{k: v for k, v in w.items() if k != "causes"} for w in raw["findings"]]


def main():
    for panel in PANELS:
        v1 = panel.startswith("v1-")
        cohort = {}
        for name, path in SOURCES.items():
            folder = path / panel
            meta = json.loads(
                (folder / ("summary.json" if v1 else "freeze.json")).read_text()
            )
            keys = (
                ("corpus_sha256", "limits")
                if v1
                else (
                    "input_sha256",
                    "contract_sha256",
                    "worker_sha256",
                    "eligibility_sha256",
                    "count",
                    "workers",
                    "repair_requested",
                )
            )
            contract = {k: meta[k] for k in keys}
            assert OUT["contracts"].setdefault(panel, contract) == contract, (
                name,
                panel,
            )
            cohort[name] = snapshot(folder, v1)
        final, grades = cohort["final"]
        assert all(set(a) == set(final) for a, b in cohort.values())
        for key, new in final.items():
            grade = grades[key]
            case = digest([panel, key])[:16]
            mode = "V1" if v1 else ("A" if key.endswith("/rules") else "B")
            extent = (
                ("partial" if new.get("cutoff") else "complete")
                if v1
                else new["search_extent"]
            )
            OUT["extents"].setdefault(mode, Counter())[extent] += 1
            for name, (raw, old_grades) in cohort.items():
                if name == "final":
                    continue
                old, prior = raw[key], old_grades[key]
                causes = "identified" if v1 else "cause"
                counts = OUT["comparisons"].setdefault(name, Counter())
                old_time, new_time = old["elapsed_ms"], new["elapsed_ms"]
                before_cov = old.get("contract_coverage")
                retained = lambda obj: {
                    k: v
                    for k, v in obj.items()
                    if k not in COST and k != "contract_coverage"
                }
                row = {
                    "panel": panel,
                    "mode": mode,
                    "case": case,
                    "before": name,
                    "detected_before": prior["detected"],
                    "detected_after": grade["detected"],
                    "cause_before": prior[causes],
                    "cause_after": grade[causes],
                    "witness_preserved": evidence(new, v1) == evidence(old, v1),
                    "existing_prediction_fields_equal": retained(old) == retained(new),
                    "existing_grades_equal": {
                        k: v for k, v in prior.items() if k not in COST
                    }
                    == {k: v for k, v in grade.items() if k not in COST},
                    "coverage_equal": before_cov == new.get("contract_coverage")
                    if before_cov is not None
                    else None,
                    "before_ms": old_time,
                    "after_ms": new_time,
                    "slower_2x_and_50ms": new_time > old_time * 2
                    and new_time - old_time > 50,
                }
                rows.append(row)
                counts["rows"] += 1
                counts["old_hits"] += int(prior["detected"])
                counts["hits_lost"] += int(prior["detected"] and not grade["detected"])
                counts["hits_gained"] += int(
                    grade["detected"] and not prior["detected"]
                )
                counts["cause_lost"] += int(prior[causes] and not grade[causes])
                counts["cause_gained"] += int(grade[causes] and not prior[causes])
                counts["witness_changed"] += not row["witness_preserved"]
                counts["prediction_changed"] += not row[
                    "existing_prediction_fields_equal"
                ]
                counts["grade_changed"] += not row["existing_grades_equal"]
                counts["coverage_compared"] += before_cov is not None
                counts["coverage_changed"] += row["coverage_equal"] is False
                counts["slower_2x_and_50ms"] += row["slower_2x_and_50ms"]
        OUT["per_panel_cost"][panel] = {
            name: statistics.median(v["elapsed_ms"] for v in a.values())
            for name, (a, _) in cohort.items()
        }
    OUT["protocol_fingerprint"] = digest(OUT["contracts"])
    (HERE / "row-comparison.json").write_text(json.dumps(OUT, indent=2) + "\n")
    with gzip.open(HERE / "case-deltas.jsonl.gz", "wt") as stream:
        for row in rows:
            stream.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()

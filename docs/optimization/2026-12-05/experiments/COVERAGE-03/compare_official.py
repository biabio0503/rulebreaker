"""Audit preservation by trial and summarize the additive B reporting field."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "scripts"))
from compare_ab_baseline import COST, PANELS, canonical, compare, snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    audit = compare(args.baseline, args.candidate)
    counts = Counter()
    limits = Counter()
    problems = []
    statuses = Counter()
    exposed = Counter()
    for panel in PANELS:
        v1 = panel.startswith("v1-")
        before, old_grades = snapshot(args.baseline / panel, v1)
        after, new_grades = snapshot(args.candidate / panel, v1)
        for key, prediction in after.items():
            previous = before[key]
            grade_pair = [
                canonical({k: v for k, v in row.items() if k not in COST})
                for row in (old_grades[key], new_grades[key])
            ]
            same_grade = grade_pair[0] == grade_pair[1]
            prior_fields = [
                canonical(
                    {
                        k: v
                        for k, v in row.items()
                        if k not in COST and k != "contract_coverage"
                    }
                )
                for row in (previous, prediction)
            ]
            identical = prior_fields[0] == prior_fields[1]
            counts["trials"] += 1
            counts["identical_prior_prediction_fields"] += identical
            counts["identical_grades"] += same_grade
            if not same_grade or not identical:
                problems.append(
                    {
                        "panel": panel,
                        "case": key,
                        "same_grade": same_grade,
                        "existing_fields_identical": identical,
                    }
                )
            report = prediction.get("contract_coverage")
            assert bool(report) == (not v1 and key.endswith("/intent"))
            if report:
                counts["B_reports"] += 1
                limits[prediction["reason"]] += 1
                for name in (
                    "unapplied_contracts",
                    "unverified_actions",
                    "unverified_variables",
                    "limited_contracts",
                    "additional_contract_actions",
                    "additional_contract_variables",
                ):
                    exposed[name] += bool(report[name])
                statuses.update(item["status"] for item in report["dynamic"].values())
                for row in report["dynamic"].values():
                    assert (
                        row["status"] != "exercised"
                        or row["applications"] > 0
                        and row["checks"] > 0
                    )
    print(
        json.dumps(
            {
                "preservation": counts,
                "B_duty_statuses": statuses,
                "B_reports_with": exposed,
                "B_reasons": limits,
                "changed_existing_fields_or_grades": problems,
                "full_diff": audit,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

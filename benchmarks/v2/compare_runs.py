"""Compare aggregate scores for two captures with the same preregistered inputs."""

import argparse
import json
from pathlib import Path

COMPATIBLE = (
    "panel",
    "split",
    "count",
    "repair_requested",
    "input_sha256",
    "contract_sha256",
    "eligibility_sha256",
    "worker_sha256",
)
RATES = (
    "all_recall",
    "eligible_recall",
    "precision",
    "finding_precision",
    "normal_fpr",
    "cause",
    "repair",
    "replay",
    "product_accepted_preservation",
    "uncertain_fraction",
)
COUNTS = (
    "cases",
    "positives",
    "negatives",
    "unadjudicated",
    "proposed",
    "product_accepted",
)


def read(directory, filename):
    return json.loads((directory / filename).read_text())


def compare(old, new):
    """Return score changes by split and mode without loading individual cases."""
    left, right = (read(directory, "freeze.json") for directory in (old, new))
    for name in COMPATIBLE:
        if left.get(name) != right.get(name):
            raise ValueError(f"Cannot compare captures with different {name}")
    before, after = (read(directory, "summary.json") for directory in (old, new))
    if before.keys() != after.keys():
        raise ValueError("Scored splits differ")
    splits = {}
    for split in sorted(before):
        if before[split].keys() != after[split].keys():
            raise ValueError(f"Scored modes differ for {split}")
        modes = {}
        for mode in before[split]:
            a, b = before[split][mode], after[split][mode]
            changes = {}
            counts = {}
            for name in RATES:
                rates = [group[name] for group in (a, b)]
                pairs = [[v["n"], v["d"]] if v else None for v in rates]
                counts[name] = pairs[1]
                if pairs[0] != pairs[1]:
                    changes[name] = pairs
            for name in (*COUNTS, "f1", "statuses", "repair_decisions", "stop_reasons"):
                if a[name] != b[name]:
                    changes[name] = [a[name], b[name]]
            modes[mode] = {"counts": counts, "changes": changes}
        splits[split] = modes
    return {
        "panel": left["panel"],
        "baseline": left["requested_revision"] or left["backend_sha256"],
        "candidate": right["requested_revision"] or right["backend_sha256"],
        "input_sha256": right["input_sha256"],
        "contract_sha256": right["contract_sha256"],
        "raw_sha256": [left["raw_sha256"], right["raw_sha256"]],
        "splits": splits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.baseline, args.candidate)
    except ValueError as error:
        parser.error(str(error))
    report = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.write_text(report)
    else:
        print(report, end="")


if __name__ == "__main__":
    main()

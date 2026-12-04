"""Check the immutable same-feature test and replay exact references on all public cases."""

import argparse
import gzip
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adjudicate import strict_closure
from oracle import Reference
from panels import panel_trials
from reference_repair_run import check_protected


def audit(folder):
    receipt = json.loads((folder / "freeze.json").read_text())
    packed = (folder / "raw.json.gz").read_bytes()
    if (
        receipt["panel"] != "legacy"
        or receipt["raw_sha256"] != hashlib.sha256(packed).hexdigest()
    ):
        raise ValueError("Expected intact public crosswalk predictions")
    outputs = json.loads(gzip.decompress(packed))
    cases = list(panel_trials("legacy"))
    controls = defaultdict(list)
    for trial in cases:
        if not trial.truth:
            controls[trial.game].append(trial.baseline)

    totals = defaultdict(Counter)
    for trial in cases:
        if not trial.truth:
            continue
        normal = Reference(yaml.safe_load(trial.reference))
        registered = controls[trial.game]
        designated_actions = {
            site.split(".")[1] for site in trial.edits if site.startswith("actions.")
        }
        protected_actions = {
            move if isinstance(move, str) else move["action"]
            for control in registered
            for move in control["witness"]
        }
        reaches_feature = bool(registered) and designated_actions <= protected_actions
        matches = [check_protected(normal, normal, control) for control in registered]
        proposals = outputs[trial.key + "/reference/repair"].get("candidates", [])
        accepted = bool(proposals and proposals[0].get("verification") == "PROVEN")
        comparison = None
        if accepted and not reaches_feature:
            candidate = Reference(yaml.safe_load(proposals[0]["source"]))
            comparison = strict_closure(candidate, normal, time.monotonic() + 60)
        groups = ["positive"] + (["accepted_C"] if accepted else [])
        for group in groups:
            for split in ("all", trial.split):
                count = totals[group + "/" + split]
                count["positions"] += 1
                count["same_feature_covered"] += reaches_feature
                count["same_feature_impossible"] += not reaches_feature
                count["exact_reference_all_traces_match"] += bool(matches) and all(
                    matches
                )
                count["exact_reference_traces_checked"] += len(matches)
                count["exact_reference_traces_match"] += sum(matches)
                if not reaches_feature:
                    count["missing_feature_exact_reference_checks"] += len(matches)
                    count["missing_feature_exact_reference_matches"] += sum(matches)
                    if group == "accepted_C":
                        count["submitted_patch_complete_equivalence"] += (
                            comparison is True
                        )
                        count["submitted_patch_behavior_differs"] += comparison is False
                        count["submitted_patch_inconclusive"] += comparison is None
    return {
        "product": receipt["requested_revision"],
        "contract_sha256": receipt["contract_sha256"],
        "counts": totals,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    print(json.dumps(audit(parser.parse_args().capture), indent=2))

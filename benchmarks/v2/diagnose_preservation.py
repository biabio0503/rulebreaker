"""Classify preservation failures on the public crosswalk without displaying case data."""

import argparse
import gzip
import hashlib
import json
import time
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import yaml
from adjudicate import strict_closure
from oracle import Reference
from panels import edited, panel_trials
from reference_repair_run import check_protected, trace
from reference_score import frame, key


def observe(model, control):
    variant = Reference(edited(model.model, control["edits"])[0])
    positions, decisions = variant.replay(control["witness"])
    terminals = [frame(variant, item)["terminal"] for item in positions]
    return positions, decisions, terminals


def diagnose(capture):
    proof = json.loads((capture / "freeze.json").read_text())
    packed = (capture / "raw.json.gz").read_bytes()
    if (
        proof["panel"] != "legacy"
        or proof["raw_sha256"] != hashlib.sha256(packed).hexdigest()
    ):
        raise ValueError("Expected an intact public legacy capture")
    raw = json.loads(gzip.decompress(packed))
    rows = json.loads(gzip.decompress((capture / "rows.json.gz").read_bytes()))
    trials = {t.key: t for t in panel_trials("legacy")}
    controls = defaultdict(list)
    for trial in trials.values():
        if not trial.truth:
            controls[trial.game].append(trial.baseline)
    results = defaultdict(Counter)
    for row in rows:
        repair = row["repair"]
        if not repair.get("product_accepted"):
            continue
        trial = trials[row["id"]]
        mode = row["mode"]
        tally = results[mode]
        tally["accepted"] += 1
        tally["missing_same_feature"] += not repair.get("same_feature_protected")
        normal = Reference(yaml.safe_load(trial.reference))
        original = Reference(yaml.safe_load(trial.candidate))
        top = raw[trial.key + "/" + mode + "/repair"]["candidates"][0]
        fixed = Reference(yaml.safe_load(top["source"]))
        for control in controls[trial.game]:
            before = check_protected(original, normal, control)
            after = check_protected(fixed, normal, control)
            tally["registered"] += 1
            tally["before_matches"] += before
            tally["after_matches"] += after
            tally["formerly_matching_lost"] += before and not after
            if after:
                continue
            actual, decisions, terminal = observe(fixed, control)
            wanted, allowed, expected_terminal = observe(normal, control)
            tally["previously_failed_record_still_fails"] += not before
            tally["expected_legal_but_denied"] += any(
                x and not y for x, y in zip(allowed, decisions, strict=True)
            )
            tally["expected_denied_but_legal"] += any(
                y and not x for x, y in zip(allowed, decisions, strict=True)
            )
            tally["terminal_differs"] += terminal != expected_terminal
            for category, fields in (
                ("state", normal.model["state"]),
                ("reward", ["reward"]),
                ("contribution", normal.model["contribution"]),
            ):
                tally[category + "_differs"] += any(
                    actual_position[actor].get(field) != normal_position[actor][field]
                    for actual_position, normal_position in zip(
                        actual, wanted, strict=True
                    )
                    for actor in normal_position
                    for field in fields
                )
    return results


def public_ambiguity(panel):
    groups = defaultdict(list)
    for trial in panel_trials(panel):
        groups[key(trial.input("rules"))].append(trial)
    result = Counter(
        opposite_truth_same_input=0,
        incompatible_complete_normal_models=0,
        common_protected_word_differs=0,
        either_protected_word_differs=0,
    )
    for group in groups.values():
        for a, b in combinations(group, 2):
            if bool(a.truth) == bool(b.truth):
                continue
            result["opposite_truth_same_input"] += 1
            left, right = (
                Reference(yaml.safe_load(a.reference)),
                Reference(yaml.safe_load(b.reference)),
            )
            result["incompatible_complete_normal_models"] += (
                strict_closure(left, right, time.monotonic() + 60) is False
            )
            aw, bw = set(map(key, a.protected)), set(map(key, b.protected))
            for label, words in (
                ("common_protected_word_differs", aw & bw),
                ("either_protected_word_differs", aw | bw),
            ):
                result[label] += any(
                    key(trace(left, json.loads(word)))
                    != key(trace(right, json.loads(word)))
                    for word in words
                )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            {
                "accepted_reference_trace_observations": diagnose(args.capture),
                "opposite_truth_input_collisions": {
                    panel: public_ambiguity(panel) for panel in ("legacy", "new")
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

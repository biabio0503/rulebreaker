"""Test what an exact historical edit label can distinguish without an earlier edition."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]

import reference_run
from oracle import Reference, expression
from panels import panel_trials


def reachable(edition):
    engine = Reference(edition)
    states = [engine.initial]
    for state in states:
        for move in engine.grounded():
            after, allowed = engine.step(state, move)
            if allowed and after not in states:
                states.append(after)
    return sorted(
        [state["player"]["left"], state["player"]["right"]] for state in states
    )


def two_histories():
    # Both predecessor editions have the same legal action and satisfy the same
    # invariant at every reachable position. A different single edit in each
    # produces exactly this candidate, including its invariant and source order.
    field = {"type": "bool", "scope": "shared", "initial": False}
    candidate = {
        "schema_version": 1,
        "id": "markers",
        "actors": ["player"],
        "state": {"left": field.copy(), "right": field.copy()},
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"plays": {"min": 0, "max": 0, "initial": 0}},
        "invariants": ["left == right"],
        "actions": [
            {
                "id": "mark",
                "effects": [
                    {"set": "left", "value": True},
                    {"set": "right", "value": False},
                ],
            }
        ],
        "normal_actions": ["mark"],
    }
    prior_states = []
    paths = []
    for index, value in enumerate((False, True)):
        prior = deepcopy(candidate)
        effect = prior["actions"][0]["effects"][index]
        effect["value"] = value
        positions = reachable(prior)
        assert all(a == b for a, b in positions)
        prior_states.append(positions)
        effect["value"] = not value
        assert prior == candidate
        paths.append(["actions", 0, "effects", index, "value"])
    engine = Reference(candidate)
    states, accepted = engine.replay(["mark"])
    assert accepted == [True]
    assert [
        expression(candidate["invariants"][0], state["player"]) for state in states
    ] == [True, False]
    return {
        "candidate_words": ["mark"],
        "candidate_reachable_left_right": reachable(candidate),
        "prior_editions_reachable_left_right": prior_states,
        "prior_to_candidate_single_edit_paths": paths,
        "max_exact_single_set_on_two_equiprobable_histories": [1, 2],
    }


def public_collisions(captures):
    groups = defaultdict(lambda: defaultdict(Counter))
    for split, count in (("dev", 90), ("validation", 30)):
        reference_run.SPLITS = {split: count}
        for name, panel in (("v2", "new"), ("crosswalk", "legacy")):
            with gzip.open(captures / f"{name}-{split}/rows.json.gz") as stream:
                rows = {(r["id"], r["mode"]): r for r in json.load(stream)}
            for trial in panel_trials(panel):
                if trial.split != split or not trial.truth:
                    continue
                for mode in ("rules", "intent", "reference"):
                    key = json.dumps(trial.input(mode), sort_keys=True)
                    sites = tuple(sorted(set(trial.edits)))
                    groups[mode + "_positives"][key][sites] += 1
                    if rows[trial.key, mode]["detected"]:
                        groups[mode + "_detected"][key][sites] += 1
    return {
        cohort: {
            "cases": sum(values.total() for values in group.values()),
            "distinct_inputs": len(group),
            "identical_inputs_conflicting_edit_sets": sum(
                len(values) > 1 for values in group.values()
            ),
        }
        for cohort, group in groups.items()
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "synthetic": two_histories(),
                "public": public_collisions(Path(sys.argv[1])),
            },
            sort_keys=True,
            indent=2,
        )
    )

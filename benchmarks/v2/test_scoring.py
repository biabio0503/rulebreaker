"""Adversarial oracle self-tests. Run with pytest benchmarks/v2/test_scoring.py."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from copy import deepcopy

import yaml
from adjudicate import observation, repair_grade
from evidence import evidence
from oracle import Reference
from panels import new_positions
from repair_audit import apply, defaults, exact_script


def sample():
    return next(t for t in new_positions() if t.key == "chess_choice")


def test_undeclared_edit_to_unreachable_metadata_or_normal_actions_rejected():
    trial = sample()
    base = yaml.safe_load(trial.candidate)
    patch = {
        "path": ["actions", 3, "guard"],
        "before": False,
        "after": "rank == 7",
        "cost": 1,
    }
    good = apply(defaults(base), [patch])
    assert exact_script(base, good, [patch])
    for path, value in ((["normal_actions"], []), (["id"], "unreported")):
        altered = deepcopy(good)
        altered[path[0]] = value
        assert not exact_script(base, altered, [patch])
    assert not exact_script(base, good, [patch | {"before": True}])
    assert not exact_script(base, good, [patch, patch])


def test_perfect_reference_copy_without_matched_counterexample_fails():
    t = sample()
    c, r = (
        Reference(yaml.safe_load(t.candidate)),
        Reference(yaml.safe_load(t.reference)),
    )
    offer = {
        "candidates": [
            {
                "source": t.reference,
                "verification": "PROVEN",
                "edits": [
                    {
                        "path": ["actions", 3, "guard"],
                        "before": False,
                        "after": "rank == 7",
                    }
                ],
            }
        ]
    }
    report = repair_grade(t, offer, c, r, {}, [])
    assert report["script_verified"] and report["reference_closure"]
    assert not report["counterexamples_resolved"] and not report["passed"]
    fixed = repair_grade(t, offer, c, r, {}, [{"word": ["knight"], "matched": [0]}])
    assert fixed["passed"]
    unverified = deepcopy(offer)
    unverified["candidates"][0]["verification"] = "NEEDS_PROTECTION_EVIDENCE"
    incomplete = repair_grade(
        t, unverified, c, r, {}, [{"word": ["knight"], "matched": [0]}]
    )
    assert (
        incomplete["proposed"]
        and not incomplete["passed"]
        and not incomplete["product_accepted"]
    )
    t.protected = []
    assert not repair_grade(t, offer, c, r, {}, [{"word": ["knight"], "matched": [0]}])[
        "passed"
    ]


def test_counterfeit_property_observation_and_basis_fail_independently():
    trial = sample()
    c = Reference(yaml.safe_load(trial.candidate))
    r = Reference(yaml.safe_load(trial.reference))
    p = next(p for p in trial.properties if p["id"] == "knight_available")
    w = {
        "moves": [{"action": "knight", "actor": "table", "params": {}}],
        "actor": "table",
        "kind": "permission",
        "basis": "intent",
        "condition": p,
        "property_id": p["id"],
        "source": p["source"],
        "observed": {"rank": 7, "turn": 0, "step_reason": "GUARD_FALSE"},
    }
    assert observation(trial, w, c, r, "intent")[:2] == (True, False)
    assert evidence(trial, w, c, r, "intent")
    assert not evidence(
        trial, w | {"observed": w["observed"] | {"rank": 6}}, c, r, "intent"
    )
    assert not evidence(trial, w | {"basis": "explicit"}, c, r, "intent")
    assert not evidence(trial, w | {"condition": p | {"expect": False}}, c, r, "intent")

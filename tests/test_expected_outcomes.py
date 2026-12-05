"""Verify that presentation constraints describe the same endpoint as the live engine."""

import json
from pathlib import Path

import pytest
import yaml
from rulebreak.api.detection_result import analysis_packet
from rulebreak.api.expectations import extract_expectation
from rulebreak.api.semantic import SemanticInput, fingerprint
from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.verify.semantic_types import SemanticWitness

SOURCE = """schema_version: 1
id: example
actors: [a]
state:
  x: {type: int, min: -5, max: 5, initial: 1}
  y: {type: bool, initial: false}
  z: {type: enum, values: [idle, ready], initial: idle}
contribution: {count: {min: 0, max: 4, initial: 0}}
reward: {min: 0, max: 5, initial: 0}
actions:
- id: f
  effects: [{set: x, value: -2}, {set: y, value: true}, {set: z, value: "'ready'"}]
normal_actions: [f]
"""


def packet(expect, kind="transition", source=SOURCE, version=2):
    prop = {"id": "p", "kind": kind, "action": "f", "expect": expect}
    data = {"source": source, "contract": {"mode": "intent", "properties": [prop]}}
    return json.loads(
        analysis_packet((SemanticInput.model_validate(data), data), True, version).body
    )


@pytest.mark.parametrize(
    ("expression", "kind", "expected", "actual", "inclusive"),
    [
        ("post_x == 0", "exact", 0, -2, None),
        ("post_x == pre_x - 2", "exact", -1, -2, None),
        ("post_x < -2", "upper", -2, -2, False),
        ("0 <= post_x", "lower", 0, -2, True),
        ("not post_y", "exact", False, True, None),
        ("post_z == 'idle'", "exact", "idle", "ready", None),
        ("post_z != 'ready'", "different", "ready", "ready", None),
    ],
)
def test_exact_and_one_sided_constraints(expression, kind, expected, actual, inclusive):
    result = packet(expression)["finding_details"][0]["expectation"]
    assert (
        result["kind"],
        result["expected"],
        result["actual"],
        result["inclusive"],
    ) == (kind, expected, actual, inclusive)
    if expression == "post_x == pre_x - 2":
        assert (
            result["expected_delta"],
            result["actual_delta"],
            result["difference"],
        ) == (-2, -3, -1)
    if isinstance(expected, bool) or kind != "exact":
        assert result["difference"] is None


def test_compound_constraints_preserve_alternatives_and_strict_range():
    result = packet("(-2 < post_x <= 1 or not post_y) and post_z == 'idle'")[
        "finding_details"
    ][0]["expectation"]
    assert result["kind"] == "all" and result["expected"] is None
    either, exact = result["children"]
    assert either["kind"] == "any" and exact["expected"] == "idle"
    bounds, flag = either["children"]
    assert bounds["kind"] == "range" and bounds["field"] == "x"
    assert [(c["kind"], c["expected"], c["inclusive"]) for c in bounds["children"]] == [
        ("lower", -2, False),
        ("upper", 1, True),
    ]
    assert flag["kind"] == "exact" and flag["expected"] is False


def test_permission_is_observed_decision_not_expression_truth():
    outcome = packet(False, kind="permission")["finding_details"][0]["expectation"]
    assert (outcome["kind"], outcome["expected"], outcome["actual"]) == (
        "permission",
        False,
        True,
    )


def test_relational_expression_has_no_unique_target():
    outcome = packet("post_x == post_reward")["finding_details"][0]["expectation"]
    assert outcome["kind"] == "condition" and outcome["field"] is None
    assert outcome["reason"] and outcome["difference"] is None


def test_no_numbers_when_bindings_are_missing_mistyped_or_from_a_different_frame():
    w = SemanticWitness.model_validate(
        packet("post_x == pre_x - 2")["analysis"]["witness"]
    )
    binder = PropertyBinder(compile_model(SOURCE).model)
    for changes in ({"pre_x": True}, {"pre_x": 0}, {"post_x": -1}, {}):
        witness = w.model_copy(deep=True)
        if changes:
            witness.observed.update(changes)
        else:
            del witness.observed["pre_x"]
        assert extract_expectation(binder, witness).kind == "unavailable"
    w.trace[-1].reason = "EVALUATION_ERROR"
    assert extract_expectation(binder, w).kind == "unavailable"


def test_public_refund_endpoint_numbers_and_unchanged_witness_receipt():
    inputs = (
        Path(__file__).resolve().parents[1]
        / "docs/optimization/2026-12-05/phase9-event-benchmark/inputs"
    )
    case = "p25092fcbf8.json"
    data = {
        "source": yaml.safe_dump(json.loads((inputs / "models" / case).read_text())),
        "contract": {
            "mode": "intent",
            "properties": json.loads((inputs / "contracts" / case).read_text()),
        },
    }
    live = json.loads(
        analysis_packet((SemanticInput.model_validate(data), data), True, 2).body
    )
    w = SemanticWitness.model_validate(live["analysis"]["witness"])
    d = live["finding_details"][0]
    assert d["evidence_sha256"] == fingerprint(w)
    assert [move.action for move in w.moves] == ["apply", "pay", "cancel"]
    assert [
        d["expectation"][k]
        for k in (
            "before",
            "expected",
            "actual",
            "expected_delta",
            "actual_delta",
            "difference",
        )
    ] == [1, 2, 4, 1, 3, 2]
    legacy = json.loads(
        analysis_packet((SemanticInput.model_validate(data), data), True, 1).body
    )
    assert "expectation" not in legacy["finding_details"][0]


def test_mixed_contract_keeps_predicate_text_and_value_for_each_relational_branch():
    outcome = packet("post_x == post_reward or not post_y")["finding_details"][0][
        "expectation"
    ]
    assert outcome["kind"] == "any"
    relation = outcome["children"][0]
    assert relation["kind"] == "condition" and relation["actual"] is False
    assert "post_x == post_reward" in relation["reason"]


def test_resource_totals_and_deltas_outside_javascript_precision_are_unavailable():
    from rulebreak.api.expectations import comparison

    assert comparison("exact", None, 2**53, 2**53 - 1).kind == "unavailable"
    assert comparison("exact", None, -(2**53 - 1), 2**53 - 1).kind == "unavailable"


def test_turn_rotation_and_separate_obligation_are_kept_together():
    model = yaml.safe_load(SOURCE)
    model["actors"] = ["a", "b"]
    model["state"]["turn"] = {
        "type": "enum",
        "scope": "shared",
        "values": ["a", "b"],
        "initial": "a",
    }
    prop = {
        "id": "p",
        "kind": "transition",
        "criterion": "turn_transition",
        "actor": "a",
        "action": "f",
        "rotation": {"field": "turn", "order": ["a", "b"]},
        "expect": "post_x == 0",
    }
    data = {
        "source": yaml.safe_dump(model),
        "contract": {"mode": "intent", "properties": [prop]},
    }
    report = json.loads(
        analysis_packet((SemanticInput.model_validate(data), data), True, 2).body
    )
    outcome = report["finding_details"][0]["expectation"]
    assert outcome["kind"] == "all"
    assert [(c["field"], c["expected"], c["actual"]) for c in outcome["children"]] == [
        ("turn", "b", "a"),
        ("x", 0, -2),
    ]


def test_author_labels_roundtrip_without_changing_execution_fingerprint():
    original = compile_model(SOURCE)
    data = yaml.safe_load(SOURCE)
    data["game"] = {
        "roles": {"a": "참가자"},
        "action_names": {"f": "참가 취소"},
        "state_names": {"x": "참가비 잔액"},
    }
    labeled = compile_model(yaml.safe_dump(data, allow_unicode=True))
    assert labeled.digest == original.digest
    assert labeled.model.game.model_dump(exclude_unset=True) == data["game"]

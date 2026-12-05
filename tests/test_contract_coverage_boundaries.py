"""Coverage must survive its JSON wire representation and preserve actual monitor scope."""

import json

from rulebreak.verify.semantic_types import SemanticResult
from rulebreak.verify.semantic_v2 import verify_semantic
from test_semantic_v2 import game, req


def test_report_with_candidate_pairs_roundtrips_through_a_parsed_document():
    prop = {"id": "allowed", "kind": "permission", "action": "go", "expect": True}
    model = game([{"id": "go", "effects": [{"set": "x", "value": 1}]}], actors=["p"])
    result = verify_semantic(
        model, req(prop, dict(prop, id="same"), dict(prop, id="deny", expect=False))
    )
    data = json.loads(result.model_dump_json())
    assert data["contract_coverage"]["static"]["duplicate_candidates"] == [
        ["allowed", "same"]
    ]
    assert SemanticResult.model_validate(data) == result


def test_observed_pre_state_of_disabled_move_and_depth_frontier():
    model = game(
        [
            {"id": "step", "guard": "x == 0", "effects": [{"set": "x", "value": 1}]},
            {"id": "locked", "guard": False, "effects": [{"set": "x", "value": 2}]},
        ],
        actors=["p"],
    )
    duty = {
        "id": "if_moved",
        "kind": "transition",
        "action": "locked",
        "when": "pre_x == 1",
        "expect": "post_x == 2",
    }
    for depth, status in ((1, "not_reached_within_bounds"), (4, "vacuous")):
        row = verify_semantic(
            model, req(duty, bounds={"depth": depth})
        ).contract_coverage.dynamic["if_moved"]
        assert row.related_state_reached
        assert row.executed_actions == [] and row.status == status
        assert (
            row.opportunities
            == row.antecedent_true
            == row.applications
            == row.checks
            == 0
        )


def test_postcondition_on_prior_state_constrains_occurrence_only():
    model = game([{"id": "go", "effects": [{"set": "x", "value": 1}]}], actors=["p"])
    duty = {"id": "ready", "kind": "transition", "action": "go", "expect": "pre_x == 0"}
    report = verify_semantic(model, req(duty)).contract_coverage
    assert report.dynamic["ready"].status == "violated"
    assert report.verified_actions == ["go"]
    assert report.verified_variables == []
    assert report.static.duties["ready"].constrained_effects == {}


def test_condition_repeated_in_prestate_conclusion_adds_no_target():
    model = game([{"id": "go", "effects": [{"set": "x", "value": 1}]}], actors=["p"])
    duty = {
        "id": "echo",
        "kind": "transition",
        "action": "go",
        "when": "x == 0",
        "expect": "pre_x == 0",
    }
    report = verify_semantic(model, req(duty)).contract_coverage
    assert report.dynamic["echo"].checks > 0
    assert report.verified_actions == report.verified_variables == []
    assert report.additional_contract_actions == ["go"]

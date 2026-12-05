"""Independent controls for underspecified rules and bounded cause interventions."""

import json

import pytest
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.cause_analysis import analyze_causes
from rulebreak.verify.semantic_v2 import semantic_trace, verify_semantic
from test_cause_intervention_controls import _duty, _garden


def readings(width, written, dual=False):
    effects = [{"set": "reading", "value": 0}] if written else []
    data = _garden([{"id": "sample", "effects": []}], []).model.model_dump(
        by_alias=True, exclude_none=True
    )
    data["state"]["reading"] = {"type": "int", "min": 0, "max": width, "initial": 0}
    data["actions"][0]["effects"] = effects
    expect = "post_reading == 6"
    if dual:
        data["actions"][0]["effects"].append({"set": "tag", "value": False})
        expect += " and post_tag"
    return compile_model(json.dumps(data)), _duty("sample", expect)


@pytest.mark.parametrize("written", [False, True])
@pytest.mark.parametrize("width", [9, 1000])
def test_single_site_proof_survives_value_enumeration_limit(width, written):
    model, request = readings(width, written)
    word = [BoardMove(actor="player", action="sample")]
    witness = semantic_trace(model, request, word)
    assert witness is not None
    analysis = analyze_causes(model, request, witness)
    site = (
        ["actions", 0, "effects", 0, "value"] if written else ["actions", 0, "effects"]
    )
    assert [[loc.path for loc in group] for group in analysis.minimal_sets] == [[site]]
    assert analysis.interventions[0].protected_scenarios > 0
    assert analysis.complete == (width == 9)
    if width == 1000:
        assert "value_domain_limit" in analysis.scope


def test_incomplete_singletons_cannot_certify_two_site_minimality():
    model, request = readings(1000, True, dual=True)
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="sample")]
    )
    assert witness is not None
    analysis = analyze_causes(model, request, witness)
    assert analysis.interventions_tested > 0
    assert not analysis.minimal_sets and not analysis.complete


def test_omitted_design_intent_has_observationally_identical_inputs():
    model, _ = readings(1000, True)
    common = _duty("sample", "post_reading >= 0")
    engine = Engine(model)
    step = engine.step(engine.initial, Move("player", "sample"))
    observed = engine.snapshot(step.after, "player")["state"]["reading"]
    assert observed == 0
    # Two independent specifications of this same instrument disagree on that reading.
    assert [observed == expected for expected in (0, 6)] == [True, False]
    supplied = verify_semantic(model, common)
    assert not supplied.findings
    for expected, violations in [(0, 0), (6, 1)]:
        result = verify_semantic(model, _duty("sample", f"post_reading == {expected}"))
        assert len(result.findings) == violations

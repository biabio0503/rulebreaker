"""A concrete follow-on breach can distinguish two traces of the same obligation."""

from rulebreak.verify.semantic_v2 import (
    replay_semantic_witness,
    verify_semantic,
)
from test_semantic_v2 import game, req


def inventory():
    return game(
        [
            {
                "id": "issue",
                "guard": "not issued and stock > 0",
                "effects": [
                    {"set": "issued", "value": True},
                    {"set": "stock", "value": "stock-1"},
                ],
            },
            {
                "id": "clear",
                "guard": "issued",
                "effects": [{"set": "issued", "value": False}],
            },
        ],
        {
            "issued": {"type": "bool", "initial": False},
            "stock": {"type": "int", "min": 0, "max": 2, "initial": 2},
        },
        actors=["p"],
        invariants=["(issued and 1 == stock) or (not issued and stock == 2)"],
    )


def test_reissued_stock_has_a_distinct_scalar_counterexample():
    model = inventory()
    result = verify_semantic(model, req())
    assert [[m.action for m in w.moves] for w in result.findings] == [
        ["issue", "clear"],
        ["issue", "clear", "issue"],
    ]
    assert all(replay_semantic_witness(model, req(), w) for w in result.findings)
    assert len(verify_semantic(model, req(bounds={"depth": 2})).findings) == 1


def test_hunt_keeps_first_trace_and_selects_the_independent_field_breach():
    from rulebreak.engine import Engine
    from rulebreak.search import run_hunt

    hunt = run_hunt(Engine(inventory()))
    key = "p.invariants.0"
    assert [m.action for m in hunt.violations[key]] == ["issue", "clear", "issue"]
    assert [m.action for m in hunt.shortest_violations[key]] == ["issue", "clear"]


def test_first_breach_outside_all_alternatives_finishes_immediately():
    model = game(
        [{"id": "go", "effects": [{"set": "x", "value": "x+1"}]}],
        actors=["p"],
        invariants=["x == 1 or x == 2"],
    )
    report = verify_semantic(model, req(bounds={"states": 2}))
    assert (report.states, report.transitions) == (1, 0)
    assert report.reason == "all_properties_have_counterexamples"


def test_studio_reports_onset_of_invariant_on_the_supplemental_trace():
    import json

    import yaml
    from rulebreak.api.detection_result import analysis_packet
    from rulebreak.api.semantic import SemanticInput

    body = {
        "source": yaml.safe_dump(inventory().model.model_dump(exclude_unset=True)),
        "contract": {"mode": "rules"},
    }
    packet = json.loads(
        analysis_packet((SemanticInput.model_validate(body), body), True).body
    )
    assert [detail["violation_step"] for detail in packet["finding_details"]] == [2, 2]


def test_declared_domain_prevents_an_impossible_supplemental_witness():
    model = game(
        [{"id": "advance", "effects": [{"set": "free", "value": "free+1"}]}],
        {
            "flag": {"type": "bool", "initial": False},
            "x": {"type": "int", "min": 1, "max": 2, "initial": 2},
            "free": {"type": "int", "min": 0, "max": 9, "initial": 0},
        },
        actors=["p"],
        invariants=["(flag and x == 2) or (not flag and x == 1)"],
    )
    result = verify_semantic(model, req(bounds={"states": 3}))
    assert (result.reason, result.transitions) == (
        "all_properties_have_counterexamples",
        0,
    )

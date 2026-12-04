"""Hand-enumerated outcomes of a two-player race from an asymmetric start."""

from copy import deepcopy

import pytest
import yaml
from rulebreak.dsl.compiler import CompileError, compile_model
from rulebreak.engine import Engine, Move
from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic


def race():
    return {
        "schema_version": 1,
        "id": "sprint",
        "actors": ["south", "north"],
        "state": {"position": {"type": "int", "min": 0, "max": 3, "initial": 0}},
        "reward": {"initial": 0, "min": 0, "max": 5},
        "contribution": {"work": {"initial": 0, "min": 0, "max": 5}},
        "actions": [
            {
                "id": "advance",
                "description": "Advance one space.",
                "effects": [{"set": "position", "value": "position + 1"}],
            }
        ],
        "normal_actions": ["advance"],
        "game": {"name": "Two-lane race", "roles": {"north": "challenger"}},
        "setup": {
            "south": {
                "state": {"position": 1},
                "reward": 2,
                "contribution": {"work": 1},
            }
        },
        "outcomes": [
            {"id": "finish", "result": "win", "when": "position == 2"},
            {"id": "closing_time", "result": "draw", "when": "position >= 2"},
        ],
    }


def build(tree):
    return compile_model(yaml.safe_dump(tree, sort_keys=False))


@pytest.mark.parametrize(
    "primary, expected",
    [("win", ("win", "loss")), ("loss", ("loss", "win")), ("draw", ("draw", "draw"))],
)
def test_asymmetric_setup_and_first_matching_global_outcome(primary, expected):
    tree = race()
    tree["outcomes"][0]["result"] = primary
    c = Engine(build(tree))
    assert c.snapshot(c.initial, "south") == {
        "state": {"position": 1},
        "reward": 2,
        "contribution": {"work": 1},
    }
    assert c.snapshot(c.initial, "north") == {
        "state": {"position": 0},
        "reward": 0,
        "contribution": {"work": 0},
    }
    assert c.outcome(c.initial, "south") is None
    final = c.step(c.initial, Move("south", "advance"))
    assert final.allowed
    for actor, result in zip(("south", "north"), expected, strict=True):
        assert c.outcome(final.after, actor) == result
        assert c.terminal(final.after, actor)
        assert c.step(final.after, Move(actor, "advance")).reason == "TERMINAL"


@pytest.mark.parametrize(
    "owner,group,name,value",
    [
        ("guest", "state", "position", 0),
        ("south", "state", "missing", 0),
        ("south", "state", "position", True),
        ("south", "state", "position", 4),
        ("south", "contribution", "work", 6),
        ("south", "contribution", "absent", 1),
        ("south", "state", "stock", 0),
    ],
)
def test_compile_locates_invalid_setup(owner, group, name, value):
    tree = race()
    tree["state"]["stock"] = {
        "scope": "shared",
        "type": "int",
        "min": 0,
        "max": 1,
        "initial": 1,
    }
    tree["setup"] = {owner: {group: {name: value}}}
    with pytest.raises(CompileError) as exc:
        build(tree)
    assert exc.value.path == (
        ("setup", owner) if owner == "guest" else ("setup", owner, group, name)
    )
    assert exc.value.span[0] > 1


def test_reference_mode_observes_inverted_winner_with_identical_terminal_and_steps():
    normal = race()
    changed = deepcopy(normal)
    changed["outcomes"][0]["result"] = "loss"
    request = SemanticRequest.model_validate(
        {"mode": "reference", "reference_policy": {"required": ["outcome"]}}
    )
    report = verify_semantic(build(changed), request, reference=build(normal))
    assert report.status == "CONFIRMED"
    witness = next(w for w in report.findings if w.actor == "south")
    assert witness.kind == "outcome"
    assert (witness.expected, witness.actual) == ("win", "loss")
    assert [(m.actor, m.action) for m in witness.moves] == [("south", "advance")]
    assert witness.trace[-1].after["south"].outcome == "loss"
    assert ["outcomes", 0, "result"] in [p.path for p in witness.causes]


@pytest.mark.parametrize(
    "prop, location",
    [
        ({"kind": "invariant", "expect": "ghost > 0"}, ("expect",)),
        ({"kind": "transition", "action": "missing", "expect": True}, ("action",)),
        (
            {"kind": "response", "actor": "absent", "expect": True, "within": 1},
            ("actor",),
        ),
        (
            {
                "kind": "permission",
                "action": "advance",
                "params": {"ghost": 1},
                "expect": True,
            },
            ("params", "ghost"),
        ),
        (
            {
                "kind": "action_limit",
                "action": "advance",
                "reset_action": "absent",
                "limit": 1,
            },
            ("reset_action",),
        ),
        ({"kind": "resource_conservation", "fields": ["unknown"]}, ("fields", 0)),
    ],
)
def test_embedded_property_errors_locate_the_exact_field_at_compile_time(
    prop, location
):
    tree = race()
    tree["obligations"] = [dict(id="check", **prop)]
    with pytest.raises(CompileError) as exc:
        build(tree)
    assert exc.value.path == ("obligations", 0, *location)
    assert exc.value.span[0] > 1


def test_user_intent_checks_result_and_replay_when_turn_order_and_finish_agree():
    tree = race()
    tree["outcomes"][0]["result"] = "loss"
    contract = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "winner",
                    "kind": "invariant",
                    "when": "position == 2",
                    "expect": "game_result == 'win'",
                }
            ],
        }
    )
    report = verify_semantic(build(tree), contract)
    assert report.status == "CONFIRMED"
    w = report.findings[0]
    assert w.observed["game_result"] == "loss"
    assert w.trace[-1].after[w.actor].terminal
    assert ["outcomes", 0, "result"] in [site.path for site in w.causes]


def test_protected_scenario_rejects_inverted_winner_at_otherwise_identical_finish():
    from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens

    tree = race()
    case = GoldenCase.from_data(
        {
            "id": "finish",
            "actor": "south",
            "actions": ["advance"],
            "expected": {
                "allowed": [True],
                "state": {"position": 2},
                "contribution": {"work": 1},
                "reward": 2,
                "terminal": True,
                "outcome": "win",
            },
        },
        "north",
    )
    assert evaluate_goldens(Engine(build(tree)), (case,))[0].passed
    tree["outcomes"][0]["result"] = "loss"
    result = evaluate_goldens(Engine(build(tree)), (case,))[0]
    assert not result.passed
    assert (result.actual["outcome"], result.expected["outcome"]) == ("loss", "win")


def test_evaluation_error_is_not_an_expected_permission_denial():
    from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens

    tree = race()
    tree["actions"][0]["guard"] = "position + 2147483647 > 0"
    case = GoldenCase.from_data(
        {
            "id": "permission",
            "actor": "south",
            "actions": ["advance"],
            "expected": {"allowed": [False], "contribution": {"work": 1}, "reward": 2},
        },
        "north",
    )
    assert not evaluate_goldens(Engine(build(tree)), (case,))[0].passed


@pytest.mark.parametrize(
    ("expression", "cause"),
    [
        ("game_result", ["actions", 0, "params", "game_result"]),
        ("pre_game_result == 'win'", ["outcomes"]),
        ("post_game_result == 'loss'", ["outcomes", 0, "result"]),
        ("post_game_result == 'win'", None),
    ],
)
def test_transition_outcome_binding_distinguishes_parameter_and_states(
    expression, cause
):
    from rulebreak.verify.board_types import BoardMove
    from rulebreak.verify.semantic_v2 import semantic_trace_findings

    tree = race()
    tree["actions"][0]["params"] = {"game_result": {"type": "bool", "initial": False}}
    candidate = compile_model(yaml.safe_dump(tree))
    req = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "outcome_check",
                    "kind": "transition",
                    "action": "advance",
                    "actor": "south",
                    "source": "Independent eligibility rule.",
                    "expect": expression,
                }
            ],
        }
    )
    # South wins on this move. The chosen Boolean parameter is false in the same move.
    matches = semantic_trace_findings(
        candidate,
        req,
        [BoardMove(actor="south", action="advance", params={"game_result": False})],
    )
    if cause is None:
        assert not matches
    else:
        locations = [c.path for c in matches[0].causes]
        assert cause in locations
        assert any(p[0] == "outcomes" for p in locations) == (cause[0] == "outcomes")


def test_invariant_may_read_a_declared_post_game_result_field():
    tree = race()
    tree["state"]["post_game_result"] = {"type": "bool", "initial": False}
    tree["obligations"] = [
        {"id": "flag", "kind": "invariant", "expect": "post_game_result"}
    ]
    result = verify_semantic(
        compile_model(yaml.safe_dump(tree)), SemanticRequest(mode="rules")
    )
    causes = [site.path for site in result.findings[0].causes]
    assert ["state", "post_game_result", "initial"] in causes
    assert not any(path[0] == "outcomes" for path in causes)

"""Small paired controls and violations for the verifier's binding boundaries."""

import pytest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_semantic_v2 import game, req


@pytest.mark.parametrize("mode", ["rules", "intent"])
@pytest.mark.parametrize("actor,other", [("first", "second"), ("second", "first")])
@pytest.mark.parametrize("scoped", [False, True])
def test_global_resource_condition_reads_actor_and_scoped_condition_reads_choice(
    actor, other, mode, scoped
):
    # Only moves naming the other seat are accepted.
    action = {
        "id": "take",
        "actors": [actor],
        "params": {
            "active_player": {
                "type": "enum",
                "values": ["first", "second"],
                "initial": other,
            }
        },
        "guard": f"active_player == '{other}'",
        "effects": [{"add_reward": 1}],
    }
    prop = {
        "id": "supply",
        "kind": "resource_growth",
        "when": "active_player == 'first'",
        "fields": ["reward"],
        **({"action": "take"} if scoped else {}),
    }
    model = game([action], obligations=[prop] if mode == "rules" else [])
    request = req() if mode == "rules" else req(prop)
    result = verify_semantic(model, request)
    if (other if scoped else actor) == "first":
        assert result.status == "CONFIRMED"
        assert result.witness.moves[0].actor == actor
        assert replay_semantic_witness(model, request, result.witness)
    else:
        assert result.reason == "unexercised_property" and not result.findings


@pytest.mark.parametrize("initial", [0, 1])
def test_unscoped_resource_balance_reads_real_field_named_pre_x(initial):
    field = {"type": "int", "scope": "shared", "min": 0, "max": 1}
    model = game(
        [{"id": "bank", "effects": [{"add_reward": 1}]}],
        {
            "x": {**field, "initial": 1 - initial},
            "pre_x": {**field, "initial": initial},
        },
    )
    request = req(
        {
            "id": "flow",
            "kind": "resource_conservation",
            "fields": ["reward"],
            "balance": "pre_x",
        }
    )
    result = verify_semantic(model, request)
    if initial:
        assert result.status == "PROVEN"
    else:
        assert (result.witness.expected, result.witness.actual) == (0, 1)
        assert replay_semantic_witness(model, request, result.witness)


@pytest.mark.parametrize("applicable", [True, False])
def test_missing_action_arguments_select_attempt_but_cannot_override_state(applicable):
    model = game([{"id": "wait", "effects": []}])
    request = req(
        {
            "id": "missing",
            "kind": "permission",
            "action": "absent",
            "params": {"x": 1, "pre_x": 2},
            "when": "x == 0 and pre_x == 0" if applicable else "x == 1",
            "expect": True,
        }
    )
    result = verify_semantic(model, request)
    if applicable:
        assert result.status == "CONFIRMED"
        w = result.witness
        assert w.moves[-1].params == {"x": 1, "pre_x": 2}
        assert w.trace[-1].reason == "UNKNOWN_ACTION" and w.observed["x"] == 0
        assert replay_semantic_witness(model, request, w)
    else:
        assert result.reason == "unexercised_property" and not result.findings

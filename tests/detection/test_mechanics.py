"""Independent accepted-action monitors on finite positions with no bookkeeping effects."""

import pytest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_semantic_v2 import game, req


@pytest.mark.parametrize(
    ("criterion", "extra", "path"),
    [
        ("action_order", {"prerequisite_actions": ["arm"]}, ["close"]),
        (
            "interaction",
            {"prerequisite_actions": ["arm"], "expect": "post_x == 1"},
            ["arm", "close"],
        ),
    ],
)
def test_history_is_part_of_state_even_when_actions_change_nothing(
    criterion, extra, path
):
    model = game([{"id": name, "effects": []} for name in ("arm", "close")])
    q = req(
        {
            "id": "duty",
            "kind": "transition",
            "criterion": criterion,
            "action": "close",
            **extra,
        }
    )
    result = verify_semantic(model, q)
    w = result.witness
    assert w and w.kind == criterion
    assert [m.action for m in w.moves] == path
    assert replay_semantic_witness(model, q, w)


def test_required_move_cannot_be_fulfilled_by_another_actor_or_a_noop():
    model = game([{"id": n, "effects": []} for n in ("ask", "answer")])
    q = req(
        {
            "id": "deadline",
            "criterion": "required_action",
            "kind": "response",
            "action": "ask",
            "fulfill_action": "answer",
            "within": 1,
            "expect": True,
        }
    )
    w = verify_semantic(model, q).witness
    assert w and w.kind == "required_action" and len(w.moves) == 2
    assert w.moves[0].action == "ask" and (w.moves[1].action, w.moves[1].actor) != (
        "answer",
        w.actor,
    )
    assert replay_semantic_witness(model, q, w)


def test_order_progress_belongs_to_actor_and_resets_only_on_accepted_move():
    from rulebreak.verify.board_types import BoardMove
    from rulebreak.verify.semantic_v2 import semantic_trace_findings

    model = game(
        [{"id": n, "effects": []} for n in ("unlock", "mark", "close", "reset")]
    )
    q = req(
        {
            "id": "sequence",
            "kind": "transition",
            "criterion": "action_order",
            "action": "close",
            "prerequisite_actions": ["unlock", "mark"],
            "reset_action": "reset",
        }
    )

    def check(names):
        path = [BoardMove(action=name, actor=actor) for actor, name in names]
        return bool(semantic_trace_findings(model, q, path))

    unlock, mark, close = [("first", n) for n in ("unlock", "mark", "close")]
    assert not check([unlock, mark, ("second", "reset"), close])
    assert check([mark, unlock, close])
    assert check([unlock, ("second", "mark"), close])
    assert check([unlock, mark, ("first", "reset"), close])


def test_victory_on_a_model_missing_its_finish_clause():
    model = game([{"id": "score", "effects": [{"set": "x", "value": 1}]}])
    q = req(
        {
            "id": "winner",
            "kind": "invariant",
            "criterion": "victory",
            "when": "x == 1",
            "expect": "game_result == 'win'",
        }
    )
    w = verify_semantic(model, q).witness
    assert w.observed["game_result"] == "undecided"
    assert replay_semantic_witness(model, q, w)


def test_invalid_metadata_points_to_binding_and_edition_roles_must_align():
    from rulebreak.dsl.compiler import CompileError

    action = {
        "id": "send",
        "params": {"number": {"type": "int", "initial": 0, "min": 0, "max": 1}},
        "effects": [],
    }
    with pytest.raises(CompileError) as error:
        game([{**action, "target_bindings": {"recipient": "missing"}}])
    assert error.value.path == ("actions", 0, "target_bindings", "recipient")
    a = game([{**action, "target_bindings": {"recipient": "number"}}])
    b = game([{**action, "target_bindings": {"sender": "number"}}])
    from rulebreak.verify.semantic_types import SemanticRequest

    r = verify_semantic(a, SemanticRequest(mode="reference"), reference=b)
    assert (r.status, r.search_extent, r.findings) == (
        "INCONCLUSIVE",
        "invalid_input",
        [],
    )


def test_rotation_detects_a_changed_but_skipped_seat_and_respects_exemption():
    state = {
        "seat": {
            "type": "enum",
            "scope": "shared",
            "values": ["red", "blue", "green"],
            "initial": "red",
        },
        "bonus": {"type": "bool", "scope": "shared", "initial": False},
    }
    actions = [{"id": "pass_turn", "effects": [{"set": "seat", "value": "'green'"}]}]
    model = game(actions, state, actors=["red", "blue", "green"])
    spec = {
        "id": "pass_duty",
        "kind": "transition",
        "criterion": "turn_transition",
        "action": "pass_turn",
        "rotation": {"field": "seat", "order": ["red", "blue", "green"]},
        "when": "not bonus",
    }
    q = req(spec)
    w = verify_semantic(model, q).witness
    assert (w.expected, w.actual, w.observed["previous_turn"]) == (
        "blue",
        "green",
        "red",
    )
    assert w.causes[0].path == ["actions", 0, "effects", 0, "value"]
    assert replay_semantic_witness(model, q, w)
    skipped = req({**spec, "when": "bonus"})
    assert verify_semantic(model, skipped).status == "INCONCLUSIVE"

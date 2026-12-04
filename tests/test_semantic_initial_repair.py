"""Repair a setup misprint from the game's own invariants and ordinary play."""

import pytest
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.semantic_preservation import check_preservation
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_v2 import verify_semantic
from test_semantic_v2 import game, req


def expedition(expect="rations == 3", *, setup=None, actions=None, state=None, **extra):
    return game(
        actions or [{"id": "pack", "effects": [{"set": "packed", "value": True}]}],
        state
        or {
            "rations": {"type": "int", "min": 0, "max": 5, "initial": 1},
            "packed": {"type": "bool", "initial": False},
        },
        setup=setup
        if setup is not None
        else {
            "first": {"state": {"rations": 2}, "reward": 1},
            "second": {"state": {"rations": 4}},
        },
        obligations=[
            {"id": "stores", "kind": "invariant", "actor": "first", "expect": expect}
        ],
        normal_actions=["pack"],
        **extra,
    )


def repair(model):
    result = verify_semantic(model, req())
    assert (
        result.status == "CONFIRMED" and result.witness and result.witness.moves == []
    )
    return repair_semantic(model, req())


def test_only_explicit_player_stock_changes_and_normal_play_is_independently_preserved():
    model = expedition(expect="rations > 2 and rations < 4")
    answer = repair(model)
    assert answer.status == "CANDIDATES"
    (candidate,) = answer.candidates
    assert candidate.verification == "PROVEN"
    assert candidate.original_steps == 0 and candidate.contract_steps > 0
    (edit,) = candidate.edits
    assert (edit.path, edit.before, edit.after) == (
        ("setup", "first", "state", "rations"),
        2,
        3,
    )
    fixed = Engine(compile_model(candidate.source))
    assert fixed.model.state["rations"].initial == 1
    assert fixed.snapshot(fixed.initial, "second")["state"]["rations"] == 4
    assert fixed.snapshot(fixed.initial, "first")["reward"] == 1
    for actor in fixed.actors:
        move = fixed.step(fixed.initial, Move(actor, "pack"))
        assert move.allowed and fixed.snapshot(move.after, actor)["state"]["packed"]
    assert verify_semantic(fixed.compiled, req()).status == "PROVEN"


@pytest.mark.parametrize(
    "setup", [{}, {"first": {"reward": 3}}, {"second": {"reward": 2}}]
)
def test_scoped_new_override_keeps_other_players_and_inherited_default(setup):
    (candidate,) = repair(expedition(setup=setup)).candidates
    assert candidate.verification == "PROVEN"
    fixed = Engine(compile_model(candidate.source))
    assert fixed.model.state["rations"].initial == 1
    assert fixed.snapshot(fixed.initial, "first")["state"]["rations"] == 3
    assert fixed.snapshot(fixed.initial, "second")["state"]["rations"] == 1
    for actor, seat in setup.items():
        assert fixed.snapshot(fixed.initial, actor)["reward"] == seat["reward"]


@pytest.mark.parametrize("field", ["reward", "plays"])
def test_ledger_and_reward_keep_named_player_and_numeric_domain(field):
    model = expedition(
        f"{field} == 3", setup={"first": {"reward": 2, "contribution": {"plays": 2}}}
    )
    answer = repair(model)
    assert answer.status == "CANDIDATES"
    (edit,) = answer.candidates[0].edits
    expected = (
        ("setup", "first", "reward")
        if field == "reward"
        else ("setup", "first", "contribution", "plays")
    )
    assert (edit.path, edit.before, edit.after) == (expected, 2, 3)


@pytest.mark.parametrize(
    "expect", ["rations >= 3", "rations == 6", "packed or rations == 3"]
)
def test_ambiguous_or_out_of_domain_start_is_not_silently_selected(expect):
    answer = repair(expedition(expect))
    assert not answer.candidates and answer.status == "NO_VERIFIED_CANDIDATE"


@pytest.mark.parametrize(
    "effects,guard",
    [
        ([{"set": "packed", "value": True}], "rations < 3"),
        ([{"add_reward": 1, "if": "rations < 3"}], True),
    ],
)
def test_corrected_setup_cannot_erase_a_legal_choice_or_change_unrelated_payout(
    effects, guard
):
    model = expedition(
        actions=[
            {"id": "pack", "effects": [{"set": "packed", "value": True}]},
            {"id": "inspect", "guard": guard, "effects": effects},
        ]
    )
    answer = repair(model)
    assert not answer.candidates and answer.status == "NO_VERIFIED_CANDIDATE"
    assert answer.rejections.get("original_setup_play_changed")


def test_even_a_second_players_unconstrained_setup_change_invalidates_the_proof():
    old = Engine(expedition())
    fixed = Engine(
        expedition(
            setup={
                "first": {"state": {"rations": 3}, "reward": 1},
                "second": {"state": {"rations": 5}},
            }
        )
    )
    errors = []
    assert check_preservation(old, fixed, req(), lambda: False, errors.append) is None
    assert "unprescribed_initial_observation" in errors


@pytest.mark.parametrize(
    ("field", "domain", "expected"),
    [
        (
            "position",
            {
                "type": "enum",
                "values": ["rear", "front"],
                "scope": "shared",
                "initial": "rear",
            },
            "'front'",
        ),
        (
            "permits",
            {"type": "int", "min": -50000, "max": 50000, "initial": 550},
            "-180",
        ),
        ("badge", {"type": "bool", "initial": False}, "true"),
    ],
)
def test_game_wide_invariant_repairs_global_initial_source(field, domain, expected):
    model = game(
        [{"id": "pack", "effects": [{"set": "packed", "value": True}]}],
        {field: domain, "packed": {"type": "bool", "initial": False}},
        invariants=[f"{field} == {expected}"],
        normal_actions=["pack"],
    )
    (candidate,) = repair(model).candidates
    (edit,) = candidate.edits
    assert (candidate.verification, edit.path) == (
        "PROVEN",
        ("state", field, "initial"),
    )
    assert compile_model(candidate.source).model.setup == {}


def test_conditional_duty_keeps_its_trigger_active_and_does_not_change_a_sibling():
    state = {
        "priority": {"type": "bool", "initial": False},
        "rations": {"type": "int", "min": 0, "max": 5, "initial": 1},
        "packed": {"type": "bool", "initial": False},
    }
    model = game(
        [{"id": "pack", "effects": [{"set": "packed", "value": True}]}],
        state,
        setup={"first": {"state": {"priority": True}}},
        obligations=[
            {
                "id": "priority_stores",
                "kind": "invariant",
                "when": "priority",
                "expect": "rations == 3",
            }
        ],
        normal_actions=["pack"],
    )
    (candidate,) = repair(model).candidates
    fixed = Engine(compile_model(candidate.source))
    assert fixed.snapshot(fixed.initial, "first")["state"] == {
        "priority": True,
        "packed": False,
        "rations": 3,
    }
    assert fixed.snapshot(fixed.initial, "second")["state"]["rations"] == 1


def test_initial_repair_may_rejoin_the_original_play():
    model = game(
        [
            {"id": "pack", "effects": [{"set": "packed", "value": True}]},
            {
                "id": "pool",
                "effects": [
                    {"set": "packed", "value": True},
                    {"set": "rations", "value": 0},
                ],
            },
        ],
        {
            "rations": {"type": "int", "min": 0, "max": 5, "initial": 2},
            "packed": {"type": "bool", "initial": False},
        },
        obligations=[
            {
                "id": "start",
                "kind": "invariant",
                "when": "not packed",
                "expect": "rations == 3",
            }
        ],
        normal_actions=["pack", "pool"],
    )
    (candidate,) = repair(model).candidates
    assert candidate.verification == "PROVEN"
    old = Engine(model)
    new = Engine(compile_model(candidate.source))
    moves = (Move("first", "pool"), Move("second", "pool"))
    for actor in old.actors:
        assert old.snapshot(old.replay(moves).final, actor) == new.snapshot(
            new.replay(moves).final, actor
        )


def test_paired_comparison_cannot_replace_one_winner_with_another():
    model = expedition(
        outcomes=[
            {"id": "small_cache", "when": "packed and rations < 3", "result": "loss"},
            {"id": "full_cache", "when": "packed", "result": "win"},
        ]
    )
    answer = repair(model)
    assert not answer.candidates and answer.rejections.get(
        "original_setup_play_changed"
    )


@pytest.mark.parametrize("bounds", [{"states": 7}, {"transitions": 15}])
def test_original_and_corrected_reachability_share_the_protection_budget(bounds):
    model = expedition()
    answer = repair_semantic(model, req(bounds=bounds))
    assert answer.status == "INCONCLUSIVE" and not answer.candidates


def test_no_explicit_normal_move_leaves_the_repair_waiting_for_evidence():
    model = game(
        [{"id": "pack", "effects": [{"set": "packed", "value": True}]}],
        {
            "packed": {"type": "bool", "initial": False},
            "token": {"type": "bool", "initial": False},
        },
        invariants=["token"],
    )
    (candidate,) = repair(model).candidates
    assert candidate.verification == "NEEDS_PROTECTION_EVIDENCE"
    assert candidate.original_steps == candidate.contract_steps == 0


def test_two_limits_can_force_one_value_in_a_wide_integer_domain():
    stock = {"type": "int", "min": -200000, "max": 200000, "initial": 0}
    model = expedition(
        "7300 <= rations and 7301 > rations",
        setup={},
        state={"rations": stock, "packed": {"type": "bool", "initial": False}},
    )
    (candidate,) = repair(model).candidates
    fixed = Engine(compile_model(candidate.source))
    assert candidate.verification == "PROVEN"
    assert fixed.snapshot(fixed.initial, "first")["state"]["rations"] == 7300
    assert fixed.snapshot(fixed.initial, "second")["state"]["rations"] == 0

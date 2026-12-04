"""The expected exchange is independent of the repair grammar."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.board import repair_board
from rulebreak.search import Bounds, run_hunt


def exchange():
    return {
        "schema_version": 1,
        "id": "exchange",
        "actors": ["p"],
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"plays": {"min": 0, "max": 0, "initial": 0}},
        "state": {
            k: {"type": "int", "min": 0, "max": 6, "initial": n}
            for k, n in [("left", 4), ("right", 0)]
        },
        "actions": [
            {
                "id": "take",
                "guard": "left > 0",
                "effects": [{"set": "left", "value": "left - 1"}],
            },
            {
                "id": "give",
                "guard": "right > 0",
                "effects": [
                    {"set": "left", "value": "left + 1"},
                    {"set": "right", "value": "right - 1"},
                ],
            },
        ],
        "invariants": ["left + right == 4"],
        "normal_actions": ["take", "give"],
        "terminal": "right == 4",
    }


def run(raw, **kwargs):
    compiled = compile_model(yaml.safe_dump(raw, sort_keys=False))
    hunt = run_hunt(Engine(compiled), Bounds(depth=8, max_states=500))
    return repair_board(compiled, hunt, **kwargs)


def test_repair_conditionally_transfers_stock_and_preserves_the_optional_pass():
    game = exchange()
    game["state"]["marker"] = {"type": "bool", "initial": False}
    take = game["actions"][0]
    take["params"] = {"send": {"type": "bool", "initial": False}}
    take["effects"][0]["if"] = "send"
    take["effects"].append({"set": "marker", "value": "not marker"})
    result = run(game)
    assert result.status == "CANDIDATES"
    assert result.candidates
    for candidate in result.candidates:
        engine = Engine(compile_model(candidate.source))
        for first in (False, True):
            for second in (False, True):
                trace = engine.replay(
                    [Move("p", "take", (("send", n),)) for n in (first, second)]
                )
                assert all(step.allowed for step in trace.steps)
                assert engine.snapshot(trace.final, "p")["state"] == {
                    "left": 4 - first - second,
                    "right": first + second,
                    "marker": False,
                }
        assert candidate.progress_moves > 0


def test_one_branch_fix_is_rejected_when_the_opposite_branch_breaks_conservation():
    game = exchange()
    take = game["actions"][0]
    take["params"] = {
        k: {"type": "bool", "initial": False} for k in ("debit", "credit")
    }
    take["effects"] = [
        {"set": "left", "value": "left - 1", "if": "debit"},
        {"set": "right", "value": "right + 1", "if": "credit"},
    ]
    result = run(game)
    assert result.status == "NO_VERIFIED_CANDIDATE"
    assert not result.candidates


def test_conditional_patch_keeps_the_players_choice_when_another_move_can_finish():
    game = exchange()
    game["state"]["marker"] = {"type": "bool", "initial": False}
    game["actions"][0].update(
        params={"send": {"type": "bool", "initial": False}},
        effects=[
            {"set": "left", "value": "left - 1", "if": "send"},
            {"set": "marker", "value": "not marker"},
        ],
    )
    game["actions"].append(
        {
            "id": "deliver",
            "guard": "left > 0",
            "effects": [
                {"set": "left", "value": "left - 1"},
                {"set": "right", "value": "right + 1"},
            ],
        }
    )
    proposals = run(game).candidates
    assert proposals
    for patch in proposals:
        engine = Engine(compile_model(patch.source))
        outcomes = set()
        for send in (False, True):
            step = engine.step(engine.initial, Move("p", "take", (("send", send),)))
            assert step.allowed
            outcomes.add(step.after)
        assert len(outcomes) == 2


def test_missing_transfer_repaired_without_denial_or_erasing_the_invariant():
    model = exchange()
    result = run(model)
    assert result.status == "CANDIDATES" and result.candidates
    for patch in result.candidates:
        repaired = Engine(compile_model(patch.source))
        assert repaired.model.invariants == model["invariants"]
        for taken in range(1, 5):
            trace = repaired.replay([Move("p", "take")] * taken)
            assert all(s.allowed for s in trace.steps)
            assert repaired.snapshot(trace.final, "p")["state"] == {
                "left": 4 - taken,
                "right": taken,
            }
            if taken < 4:
                assert repaired.step(trace.final, Move("p", "give")).allowed
        assert repaired.terminal(trace.final, "p")
        assert patch.progress_moves >= 1


def test_no_violation_and_impossible_constant_are_not_repairs():
    model = exchange()
    model["invariants"] = [True]
    assert run(model).status == "NO_WITNESS"
    model["invariants"] = [False]
    assert not run(model).candidates


def test_failed_protected_history_excludes_a_candidate():
    from rulebreak.patch import GoldenCase

    golden = GoldenCase(
        "special",
        "p",
        (Move("p", "take"),),
        (True,),
        0,
        (("plays", 0),),
        (("right", 0),),
    )
    assert not run(exchange(), goldens=(golden,)).candidates


def test_postcondition_guard_rejects_only_overflow_and_keeps_the_action_playable():
    model = exchange()
    model["actions"][0]["effects"].append({"set": "right", "value": "right + 1"})
    model["invariants"] = ["right <= 2"]
    model["terminal"] = False
    attempts = run(model)
    guarded = [c for c in attempts.candidates if c.edit.path[-1] == "guard"]
    assert guarded
    fixed = Engine(compile_model(guarded[0].source))
    trace = fixed.replay(
        [Move("p", "take")] * 3 + [Move("p", "give"), Move("p", "take")]
    )
    assert [s.allowed for s in trace.steps] == [True, True, False, True, True]

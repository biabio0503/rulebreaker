"""Engine acceptance comes from the fixed manual scenarios supplied with each fixture."""

import json
from pathlib import Path

import pytest
import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move

EXAMPLES = Path(__file__).parents[1] / "examples"


@pytest.mark.parametrize(
    "folder", sorted(EXAMPLES.glob("*/model.yaml")), ids=lambda p: p.parent.name
)
def test_golden_traces(folder):
    contract = json.loads(folder.with_name("contract.json").read_text())
    engine = Engine(compile_model(folder.read_text()))
    for golden in contract["goldens"]:
        actor = golden.get("actor") or contract["actor"]
        moves = [
            Move(actor, action)
            if isinstance(action, str)
            else Move(
                action["actor"],
                action["action"],
                tuple(action.get("params", {}).items()),
            )
            for action in golden["actions"]
        ]
        trace = engine.replay(moves)
        final = engine.snapshot(trace.final, actor)
        if "outcome" in golden["expected"]:
            assert (engine.outcome(trace.final, actor) or "undecided") == golden[
                "expected"
            ]["outcome"]
        if "terminal" in golden["expected"]:
            assert engine.terminal(trace.final, actor) == golden["expected"]["terminal"]
        assert [s.allowed for s in trace.steps] == golden["expected"]["allowed"]
        for key in ("state", "contribution", "reward"):
            assert final[key] == golden["expected"][key]
        assert trace == engine.replay([s.move for s in trace.steps])


def test_simultaneous_reads_and_no_partial_writes():
    raw = yaml.safe_load((EXAMPLES / "club-attendance/model.yaml").read_text())
    raw["reward"]["max"] = 30
    raw["actions"][2]["effects"].reverse()
    raw["patch_allowlist"] = []
    engine = Engine(compile_model(yaml.safe_dump(raw)))
    trace = engine.replay([Move("member", a) for a in ("join", "attend", "attend")])
    assert [s.allowed for s in trace.steps] == [True, True, False]
    assert engine.snapshot(trace.final, "member")["reward"] == 30
    assert trace.steps[2].before == trace.steps[2].after == trace.steps[1].after


def two_actor_source():
    return {
        "schema_version": 1,
        "id": "team-hours",
        "actors": ["zoe", "ada"],
        "state": {
            "color": {"type": "enum", "values": ["red", "blue"], "initial": "red"},
            "used": {"type": "int", "min": 0, "max": 2, "initial": 0},
            "total": {
                "type": "int",
                "min": 0,
                "max": 4,
                "initial": 0,
                "scope": "shared",
            },
        },
        "reward": {"min": -5, "max": 8, "initial": -1},
        "contribution": {"hours": {"min": 0, "max": 6, "initial": 0}},
        "actions": [
            {
                "id": "work",
                "guard": "amount > 0",
                "params": {
                    "amount": {"type": "int", "min": 0, "max": 2, "initial": 0},
                    "team": {
                        "type": "enum",
                        "values": ["red", "blue"],
                        "initial": "red",
                    },
                },
                "effects": [
                    {"set": "used", "value": "used + amount"},
                    {"set": "total", "value": "total + amount"},
                    {"set": "color", "value": "team"},
                    {"add_reward": "used + amount"},
                    {"add_contribution": "hours", "value": "amount"},
                ],
            },
            {
                "id": "view",
                "actors": ["ada"],
                "params": {"quiet": {"type": "bool", "initial": True}},
                "effects": [],
            },
        ],
        "normal_actions": ["work"],
        "context": ["color", "total"],
        "invariants": ["hours < 2"],
        "terminal": "used == 2",
        "endpoint": "hours > 0",
    }


def new_engine(source):
    return Engine(compile_model(yaml.safe_dump(source, sort_keys=False)))


def work(actor, n, team="blue"):
    return Move(actor, "work", (("team", team), ("amount", n)))


def test_shared_actor_parameters_invariants_endpoint_and_terminal():
    engine = new_engine(two_actor_source())
    assert engine.actors == ("ada", "zoe")
    assert sorted(engine.moves) == list(engine.moves)
    assert len(set(engine.moves)) == len(engine.moves) == 14
    assert all(m.actor == "ada" for m in engine.moves if m.action == "view")
    assert not engine.endpoint(engine.initial, "ada")
    steps = engine.replay([work("ada", 2), work("ada", 1), work("zoe", 1, "red")]).steps
    assert [s.reason for s in steps] == ["ALLOWED", "TERMINAL", "ALLOWED"]
    ada = engine.snapshot(steps[-1].after, "ada")
    zoe = engine.snapshot(steps[-1].after, "zoe")
    assert ada == {
        "state": {"color": "blue", "used": 2, "total": 3},
        "reward": 1,
        "contribution": {"hours": 2},
    }
    assert zoe == {
        "state": {"color": "red", "used": 1, "total": 3},
        "reward": 0,
        "contribution": {"hours": 1},
    }
    assert engine.invariants(steps[0].after) == ("ada.invariants.0",)
    assert engine.endpoint(steps[0].after, "ada")
    assert not engine.endpoint(steps[0].after, "zoe")
    ada["state"]["color"] = "red"
    assert engine.snapshot(steps[-1].after, "ada")["state"]["color"] == "blue"
    assert steps[0].before == engine.initial and steps[1].after is steps[0].after


@pytest.mark.parametrize(
    "move,reason",
    [
        (work("absent", 1), "UNKNOWN_ACTOR"),
        (Move("ada", "absent"), "UNKNOWN_ACTION"),
        (Move("zoe", "view", (("quiet", True),)), "ACTOR_RESTRICTED"),
        (Move("ada", "work"), "PARAMETER"),
        (Move("ada", "view", (("quiet", True), ("quiet", False))), "PARAMETER"),
        (Move("ada", "view", (("quiet", 0),)), "PARAMETER"),
        (work("ada", True), "PARAMETER"),
        (work("ada", 3), "PARAMETER"),
        (work("ada", 1, "green"), "PARAMETER"),
        (work("ada", 0), "GUARD_FALSE"),
    ],
)
def test_invalid_move_preserves_reference(move, reason):
    engine = new_engine(two_actor_source())
    step = engine.step(engine.initial, move)
    assert not step.allowed and step.reason == reason and step.detail
    assert step.before is step.after is engine.initial
    assert step.effects == ()


@pytest.mark.parametrize(
    "mutation,reason",
    [
        ({"set": "used", "value": "used + 3"}, "OUT_OF_RANGE"),
        ({"add_contribution": "hours", "value": "0 - amount"}, "NEGATIVE_CONTRIBUTION"),
        ({"add_reward": "2147483647 + amount"}, "EVALUATION_ERROR"),
        ({"add_contribution": "hours", "value": "6 + amount"}, "OUT_OF_RANGE"),
    ],
)
def test_overflow_or_invalid_late_effect_rolls_back(mutation, reason):
    source = two_actor_source()
    source["actions"][0]["effects"] = [{"add_reward": 1}, mutation]
    engine = new_engine(source)
    step = engine.step(engine.initial, work("ada", 1))
    assert not step.allowed and step.reason == reason and step.guard is True
    assert step.after is engine.initial and step.reward_delta == 0
    assert len(step.effects) == 2
    assert all(
        e.condition is True and not e.fired and not e.reward_delta for e in step.effects
    )
    assert all(not e.contribution_delta and e.assignment is None for e in step.effects)


def test_state_from_another_revision_is_never_replayed():
    source = two_actor_source()
    original = new_engine(source)
    source["reward"]["initial"] = 0
    updated = new_engine(source)
    rejected = updated.step(original.initial, work("ada", 1))
    assert rejected.reason == "STALE_REVISION" and rejected.after is original.initial
    assert updated.initial != original.initial


def test_effect_attribution_from_snapshot():
    engine = Engine(
        compile_model((EXAMPLES / "club-attendance/model.yaml").read_text())
    )
    trace = engine.replay(
        [
            Move("member", name)
            for name in ("join", "attend", "attend", "leave", "join", "attend")
        ]
    )
    expected = [(0, 0), (30, 1), (40, 2), (40, 2), (40, 2), (70, 3)]
    for i, (reward, count) in enumerate(expected):
        step = trace.steps[i]
        state = engine.snapshot(step.after, "member")
        assert (state["reward"], state["contribution"]["attended"]) == (reward, count)
        previous = expected[i - 1] if i else (0, 0)
        assert step.reward_delta == reward - previous[0]
        assert (
            sum(v for e in step.effects for _, v in e.contribution_delta)
            == count - previous[1]
        )
    first_bonus, second_bonus, returning_bonus = [
        trace.steps[i].effects[1] for i in (1, 2, 5)
    ]
    assert (
        first_bonus.rule_id
        == second_bonus.rule_id
        == returning_bonus.rule_id
        == "attend.effects.1"
    )
    assert [e.fired for e in (first_bonus, second_bonus, returning_bonus)] == [
        True,
        False,
        True,
    ]
    assert [e.reward_delta for e in (first_bonus, second_bonus, returning_bonus)] == [
        20,
        0,
        20,
    ]
    assert engine.initial == trace.steps[0].before and hash(trace.final) == hash(
        engine.replay(s.move for s in trace.steps).final
    )


def test_search_siblings_reuse_only_state_and_actor_inputs():
    compiled = compile_model(yaml.safe_dump(two_actor_source()))
    cached = Engine(compiled, reuse_step_inputs=True)
    source = cached.initial
    ordinary = Engine(compiled)
    # Visit sibling choices on one source, including a failed commit. Then
    # revisit an earlier source and switch actors on an actor-terminal world.
    one = cached.step(source, work("ada", 1)).after
    two = cached.step(source, work("ada", 2)).after
    for state, move, reason in (
        (one, work("ada", 2), "OUT_OF_RANGE"),
        (one, work("ada", 1, "red"), "ALLOWED"),
        (source, work("ada", 0), "GUARD_FALSE"),
        (source, work("ada", 2), "ALLOWED"),
        (two, work("ada", 3), "PARAMETER"),
        (two, work("ada", 1), "TERMINAL"),
        (two, work("zoe", 1), "ALLOWED"),
        (two, Move("zoe", "absent"), "UNKNOWN_ACTION"),
    ):
        actual = cached.step(state, move)
        assert actual.reason == reason
        assert actual == ordinary.step(state, move)
    assert source == ordinary.initial

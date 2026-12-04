"""Compare production search against every allowed path, without memoization.

The oracle shares the separately verified one-step engine. It does not call the
production search's signature, normal-prefix, tie-breaking, or ranking code.
"""

from collections import defaultdict
from itertools import product

import yaml
from hypothesis import given, settings
from hypothesis import strategies as st
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.search import Bounds, run_hunt


def model(
    actions,
    normal,
    *,
    state=None,
    actors=("one",),
    context=(),
    explicit=(),
    endpoint=True,
):
    return {
        "schema_version": 1,
        "id": "oracle-fixture",
        "actors": list(actors),
        "state": state or {},
        "reward": {"min": -3, "max": 100, "initial": 0},
        "contribution": {
            "books": {"min": 0, "max": 8, "initial": 0},
            "sessions": {"min": 0, "max": 8, "initial": 0},
        },
        "actions": actions,
        "normal_actions": normal,
        "normal_paths": [list(p) for p in explicit],
        "context": list(context),
        "endpoint": endpoint,
    }


def earn(name, reward, contribution="books", **options):
    return {
        "id": name,
        **options,
        "effects": [
            {"add_reward": reward},
            {"add_contribution": contribution, "value": 1},
        ],
    }


def sig(engine, path, final, actor):
    all_snapshots = [engine.snapshot(final, a) for a in sorted(engine.model.actors)]
    context = set(engine.model.context) | {
        name for name, field in engine.model.state.items() if field.scope == "shared"
    }
    schedule = tuple(m.actor for m in path)
    if not schedule:
        schedule = (actor,)
    elif len(set(schedule)) == 1:
        schedule = (schedule[0],)
    return (
        actor,
        schedule,
        tuple(
            tuple((k, s["state"][k]) for k in sorted(context)) for s in all_snapshots
        ),
        tuple(tuple(sorted(s["contribution"].items())) for s in all_snapshots),
    )


def compare_every_path(source, depth):
    engine = Engine(compile_model(yaml.safe_dump(source, sort_keys=False)))
    groups = defaultdict(lambda: {True: [], False: []})
    for length in range(depth + 1):
        for path in product(engine.moves, repeat=length):
            trace = engine.replay(path)
            if not all(s.allowed for s in trace.steps):
                continue
            names = [m.action for m in path]
            normal = (
                all(n in source["normal_actions"] for n in names)
                or names in source["normal_paths"]
            )
            # The closing action can be performed by a different actor than the beneficiary.
            for actor in source["actors"]:
                if engine.endpoint(trace.final, actor):
                    key = sig(engine, path, trace.final, actor)
                    reward = engine.snapshot(trace.final, actor)["reward"]
                    groups[key][normal].append((-reward, len(path), path))

    expected = {}
    comparable = 0
    for key, paths in groups.items():
        if not paths[True] or not paths[False]:
            continue
        comparable += 1
        n, a = min(paths[True]), min(paths[False])
        if a[0] < n[0]:
            expected[key] = (n[2], a[2], -n[0], -a[0], n[0] - a[0])
    result = run_hunt(engine, Bounds(depth=depth))
    assert result.status == "COMPLETE" and result.comparable == comparable
    assert result.missing_baseline == sum(
        1 for paths in groups.values() if not paths[True]
    )
    expected_normal = {
        key: min(paths[True]) for key, paths in groups.items() if paths[True]
    }
    observed_normal = {}
    for raw_key, witness in result.baselines.items():
        key = sig(
            engine, witness.moves, engine.replay(witness.moves).final, raw_key.actor
        )
        assert raw_key.schedule == key[1]
        assert key not in observed_normal
        observed_normal[key] = (-witness.reward, len(witness.moves), witness.moves)
    assert observed_normal == expected_normal
    observed = {}
    for pair in result.pairs:
        key = sig(engine, pair.normal, engine.replay(pair.normal).final, pair.actor)
        alternative_key = sig(
            engine, pair.alternative, engine.replay(pair.alternative).final, pair.actor
        )
        assert pair.signature.schedule == key[1]
        assert key == alternative_key and key not in observed
        observed[key] = (
            pair.normal,
            pair.alternative,
            pair.normal_reward,
            pair.alternative_reward,
            pair.gap,
        )
    assert observed == expected
    return result


def test_explicit_normal_path_has_distinct_future_despite_same_intermediate_state():
    bool_field = {"type": "bool", "initial": False}
    source = model(
        [
            {
                "id": "a_route",
                "guard": "not ready",
                "effects": [{"set": "ready", "value": True}],
            },
            {
                "id": "z_route",
                "guard": "not ready",
                "effects": [{"set": "ready", "value": True}],
            },
        ],
        ["ordinary"],
        explicit=[("z_route", "pay")],
        state={"ready": bool_field, "done": bool_field.copy()},
        context=["done"],
        endpoint="done",
    )
    for name, reward, guard in [
        ("ordinary", 2, "not ready"),
        ("pay", 8, "ready"),
        ("bonus", 10, "ready"),
    ]:
        action = earn(name, reward, guard=guard)
        action["effects"].append({"set": "done", "value": True})
        source["actions"].append(action)
    result = compare_every_path(source, 2)
    assert len(result.pairs) == 1
    pair = result.pairs[0]
    assert tuple(m.action for m in pair.normal) == ("z_route", "pay")
    assert tuple(m.action for m in pair.alternative) == ("a_route", "bonus")
    assert pair.gap == 2


def test_prefix_of_explicit_path_is_not_yet_a_normal_trace():
    source = model(
        [earn("base", 2), earn("step", 7), {"id": "confirm", "effects": []}],
        ["base"],
        explicit=[("step", "confirm")],
    )
    one = compare_every_path(source, 1)
    two = compare_every_path(source, 2)
    assert one.pairs[0].gap == 5
    assert any(p.normal_reward == 4 and p.alternative_reward == 14 for p in two.pairs)
    assert all(p.normal_reward != 2 for p in two.pairs)


def test_rejects_incomparable_context_and_uses_highest_ordinary_reward():
    source = model(
        [
            earn("book", 3),
            earn("book_evening", 5),
            earn("teach", 12, "sessions"),
            earn("bonus", 7),
            earn("closed_desk", 50),
            {"id": "audit", "effects": []},
        ],
        ["book", "book_evening", "teach"],
        state={"closed": {"type": "bool", "initial": False}},
        context=["closed"],
    )
    source["actions"][4]["effects"].append({"set": "closed", "value": True})
    result = compare_every_path(source, 1)
    assert len(result.pairs) == 1 and result.pairs[0].gap == 2


def test_duplicate_reward_state_with_distinct_ledgers_and_lexical_ties():
    source = model(
        [
            earn("b_base", 2),
            earn("a_base", 2),
            earn("other", 2, "sessions"),
            earn("y_bonus", 4),
            earn("z_bonus", 4),
            {"id": "wait", "effects": []},
        ],
        ["a_base", "b_base", "other", "wait"],
    )
    result = compare_every_path(source, 3)
    pair = next(p for p in result.pairs if p.normal_reward == 2)
    assert pair.normal == (Move("one", "a_base"),)
    assert pair.alternative == (Move("one", "y_bonus"),)


def test_multiple_actors_contributions_shared_fields_and_schedule():
    source = model(
        [earn("base", 2), earn("bonus", 5), earn("only_blue", 9, actors=["blue"])],
        ["base"],
        actors=["blue", "red"],
        state={"flag": {"type": "bool", "initial": False, "scope": "shared"}},
    )
    source["actions"][2]["effects"].append({"set": "flag", "value": True})
    result = compare_every_path(source, 3)
    assert {p.actor for p in result.pairs} == {"blue", "red"}
    assert any(len({m.actor for m in p.alternative}) > 1 for p in result.pairs)
    assert all(
        not any(m.action == "only_blue" for m in p.alternative) for p in result.pairs
    )


@settings(max_examples=32, deadline=None, derandomize=True)
@given(
    base=st.integers(-1, 3),
    high=st.integers(0, 4),
    other=st.integers(0, 8),
    book=st.booleans(),
    depth=st.integers(1, 3),
)
def test_generated_small_ledgers(base, high, other, book, depth):
    source = model(
        [
            earn("base", base),
            earn("extra", high, "books" if book else "sessions"),
            earn("slow", other, "sessions"),
            {"id": "skip", "effects": []},
        ],
        ["base", "slow", "skip"],
        explicit=[("skip", "extra")],
    )
    compare_every_path(source, depth)


def test_observer_baseline_records_actual_sole_actor_schedule():
    source = model(
        [
            {
                "id": "open",
                "actors": ["clerk"],
                "effects": [{"set": "opened", "value": True}],
            }
        ],
        ["open"],
        actors=["clerk", "observer"],
        endpoint="opened",
        state={"opened": {"type": "bool", "initial": False, "scope": "shared"}},
    )
    result = compare_every_path(source, 2)
    keys = {(key.actor, key.schedule) for key in result.baselines}
    assert keys == {("clerk", ("clerk",)), ("observer", ("clerk",))}

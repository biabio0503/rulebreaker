from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from rulebreak.blame import replay_pair
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.search import Bounds, run_hunt, signature

EXAMPLES = Path(__file__).parents[1] / "examples"


def example(case="club-attendance"):
    engine = Engine(compile_model((EXAMPLES / case / "model.yaml").read_text()))
    hunt = run_hunt(engine, Bounds())
    return engine, hunt, hunt.pairs[0]


@pytest.mark.parametrize("case", ["club-attendance", "quest-receipt"])
def test_replay_reward_sources_and_every_single_deletion(case):
    engine, hunt, pair = example(case)
    replay = replay_pair(engine, pair, baseline_hunt=hunt)
    assert replay.one_minimal and replay.status == "COMPLETE"
    assert tuple(s.move for s in replay.original_alternative.steps) == pair.alternative
    assert tuple(s.move for s in replay.original_normal.steps) == pair.normal
    assert sum(row.delta for row in replay.blame) == pair.gap
    for side, trace in [
        ("normal", replay.minimal_normal),
        ("alternative", replay.minimal_alternative),
    ]:
        path = tuple(s.move for s in trace.steps)
        for i in range(len(path)):
            trial = path[:i] + path[i + 1 :]
            test = engine.replay(trial)
            normal = {m.action for m in trial} <= set(engine.model.normal_actions) or [
                m.action for m in trial
            ] in engine.model.normal_paths
            if not all(s.allowed for s in test.steps) or normal != (side == "normal"):
                continue
            if signature(engine, test.final, trial, pair.actor) != pair.signature:
                continue
            amount = engine.snapshot(test.final, pair.actor)["reward"]
            assert (
                amount != pair.normal_reward if normal else amount <= pair.normal_reward
            )
    assert len(replay.minimal_alternative.steps) < len(
        replay.original_alternative.steps
    )
    gap = (
        engine.snapshot(replay.minimal_alternative.final, pair.actor)["reward"]
        - engine.snapshot(replay.minimal_normal.final, pair.actor)["reward"]
    )
    assert 0 < gap < pair.gap and sum(row.delta for row in replay.minimal_blame) == gap
    for row in replay.blame:
        assert row.line > 0 and engine.compiled.spans[row.path][0] == row.line


def test_partial_baseline_still_replays_but_cannot_certify_minimality():
    engine, _, pair = example()
    truncated = run_hunt(engine, Bounds(max_states=1))
    replay = replay_pair(engine, pair, truncated.bounds, baseline_hunt=truncated)
    assert replay.status == "INCONCLUSIVE" and not replay.one_minimal
    assert replay.minimal_alternative == replay.original_alternative
    with pytest.raises(ValueError):
        replay_pair(engine, pair, Bounds(), baseline_hunt=truncated)


def test_mismatched_revision_and_corrupt_recorded_reward_fail():
    engine, hunt, pair = example()
    renamed = engine.model.model_dump(by_alias=True)
    renamed["id"] = "other"
    different = Engine(compile_model(yaml.safe_dump(renamed)))
    with pytest.raises(ValueError):
        replay_pair(different, pair)
    with pytest.raises(ValueError):
        replay_pair(engine, replace(pair, normal_reward=0), baseline_hunt=hunt)
    with pytest.raises(ValueError):
        replay_pair(engine, replace(pair, alternative=pair.normal), baseline_hunt=hunt)


def test_named_actor_blame_and_highest_normal_baseline():
    model = {
        "schema_version": 1,
        "id": "study",
        "actors": ["a", "b"],
        "state": {},
        "reward": {"min": -10, "max": 100, "initial": -1},
        "contribution": {"done": {"min": 0, "max": 5, "initial": 0}},
        "actions": [
            {
                "id": name,
                "effects": [
                    {"add_reward": credit},
                    {"add_contribution": "done", "value": 1},
                ],
            }
            for name, credit in (("low", 1), ("high", 3), ("extra", 5))
        ],
        "normal_actions": ["low", "high"],
    }
    engine = Engine(compile_model(yaml.safe_dump(model)))
    bounds = Bounds(depth=2)
    hunt = run_hunt(engine, bounds)
    scheduled = [p for p in hunt.pairs if p.signature.schedule == ("a", "b")]
    assert {p.actor for p in scheduled} == {"a", "b"}
    target = next(p for p in scheduled if p.actor == "b")
    assert (target.normal_reward, target.alternative_reward, target.gap) == (2, 4, 2)
    assert tuple(m.actor for m in target.normal) == target.signature.schedule
    assert tuple(m.actor for m in target.alternative) == target.signature.schedule
    pair = replace(
        target,
        normal=(Move("a", "high"), Move("b", "high")),
        alternative=(Move("a", "extra"), Move("b", "extra")),
    )
    proof = replay_pair(engine, pair, bounds)
    assert proof.one_minimal
    assert sum(entry.delta for entry in proof.blame) == pair.gap == 2
    assert sum(entry.normal_reward for entry in proof.blame) == 3
    assert sum(entry.alternative_reward for entry in proof.blame) == 5
    weaker = replace(
        pair, normal=(Move("a", "high"), Move("b", "low")), normal_reward=0
    )
    with pytest.raises(ValueError, match="highest normal"):
        replay_pair(engine, weaker, bounds, baseline_hunt=hunt)
    with pytest.raises(ValueError, match="Stored paths"):
        replay_pair(engine, pair, Bounds(depth=1))

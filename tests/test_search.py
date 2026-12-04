"""Production search must agree with separately enumerated point-policy examples."""

import json
from pathlib import Path

import pytest

from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt

EXAMPLES = Path(__file__).parents[1] / "examples"


@pytest.mark.parametrize(
    "case", ["club-attendance", "quest-receipt", "volunteer-points"]
)
def test_finite_hunt_matches_designer_oracle(case):
    folder = EXAMPLES / case
    engine = Engine(compile_model((folder / "model.yaml").read_text()))
    contract = json.loads((folder / "contract.json").read_text())
    result = run_hunt(engine, Bounds(depth=8))
    assert result.status == "COMPLETE"
    assert result.comparable > 0
    assert (
        max((pair.gap for pair in result.pairs), default=0)
        == contract["expected_max_gap"]
    )
    assert not result.violations
    for pair in result.pairs:
        for moves, reward in [
            (pair.normal, pair.normal_reward),
            (pair.alternative, pair.alternative_reward),
        ]:
            trace = engine.replay(moves)
            assert all(s.allowed for s in trace.steps)
            assert engine.snapshot(trace.final, pair.actor)["reward"] == reward


def test_scope_is_not_an_interruption():
    engine = Engine(
        compile_model((EXAMPLES / "club-attendance/model.yaml").read_text())
    )
    full = run_hunt(engine, Bounds())
    assert full.depth_reached == 8
    assert run_hunt(engine, Bounds(max_states=full.visited)).status == "COMPLETE"
    assert run_hunt(engine, Bounds(max_states=full.visited - 1)).status == "PARTIAL"
    assert run_hunt(engine, Bounds(), cancelled=lambda: True).cutoff == "CANCELLED"


def test_positive_pairs_match_independent_z3_and_exhaustive_word_count():
    root = EXAMPLES.parent
    rows = json.loads(
        (root / "docs/evidence/round-1/comparison/enumerated.json").read_text()
    )[0]["rows"]
    expected = {
        row["attended"]: (
            row["normal"]["reward"],
            row["alternative"]["reward"],
            row["normal"]["path"],
            row["alternative"]["path"],
        )
        for row in rows
        if row["alternative"]
        and row["normal"]
        and row["alternative"]["reward"] > row["normal"]["reward"]
    }
    engine = Engine(
        compile_model((EXAMPLES / "club-attendance/model.yaml").read_text())
    )
    hunt = run_hunt(engine)
    actual = {
        p.signature.contributions[0][0]: (
            p.normal_reward,
            p.alternative_reward,
            [m.action for m in p.normal],
            [m.action for m in p.alternative],
        )
        for p in hunt.pairs
    }
    assert actual == expected


@pytest.mark.parametrize(
    "settings",
    [
        {"depth": -1},
        {"depth": 17},
        {"depth": True},
        {"max_states": 0},
        {"max_states": 200001},
        {"timeout_s": float("nan")},
        {"timeout_s": 61},
        {"timeout_s": 0},
    ],
)
def test_invalid_bounds(settings):
    with pytest.raises(ValueError):
        Bounds(**settings)

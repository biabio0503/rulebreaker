"""Replay every attempted action at each prefix against the fixture-only interpreter."""

from itertools import product

import pytest
import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from test_examples import CASES, EXAMPLES, FixtureInterpreter


@pytest.mark.parametrize("case", CASES)
def test_independent_step_oracle(case):
    source = (EXAMPLES / case / "model.yaml").read_text()
    model = yaml.safe_load(source)
    reference = FixtureInterpreter(model)
    engine = Engine(compile_model(source))
    actor = model["actors"][0]
    # Including invalid prefixes checks rejection and continuing from the unchanged state.
    for actions in product(reference.actions, repeat=4):
        actual = engine.replay(Move(actor, name) for name in actions)
        for n, step in enumerate(actual.steps, 1):
            expected, allowed = reference.replay(list(actions[:n]))
            assert step.allowed == allowed[-1]
            assert engine.snapshot(step.after, actor) == {
                "state": expected.state,
                "reward": expected.reward,
                "contribution": expected.contribution,
            }


def test_all_permutations_of_snapshot_effects_have_same_observable_result():
    from itertools import permutations

    source = yaml.safe_load((EXAMPLES / "club-attendance/model.yaml").read_text())
    source["patch_allowlist"] = []
    effects = source["actions"][2]["effects"]
    # Include a read of each flag which the same action later updates.
    effects[1]["if"] = "not attended_in_membership and not lifetime_attended"
    for order in permutations(effects):
        source["actions"][2]["effects"] = list(order)
        engine = Engine(compile_model(yaml.safe_dump(source)))
        result = engine.replay(Move("member", n) for n in ("join", "attend"))
        assert all(s.allowed for s in result.steps)
        assert engine.snapshot(result.final, "member") == {
            "state": {
                "joined": True,
                "attended_in_membership": True,
                "lifetime_attended": True,
            },
            "reward": 30,
            "contribution": {"attended": 1},
        }

"""Independent recomputation of the full finite candidate frontier and policy impacts."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from rulebreak.dsl.compiler import CompileError, compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch import GoldenCase, nondominated, synthesize
from rulebreak.search import Bounds, run_hunt
from test_examples import FixtureInterpreter

FOLDER = Path(__file__).parents[1] / "examples" / "club-attendance"


def membership():
    raw = yaml.safe_load((FOLDER / "model.yaml").read_text())
    expected = json.loads((FOLDER / "contract.json").read_text())
    cases = tuple(GoldenCase.from_data(g, "member") for g in expected["goldens"])
    return raw, expected, cases


def score(raw, cases, **kwargs):
    base = compile_model(yaml.safe_dump(raw, sort_keys=False))
    hunt = run_hunt(Engine(base))
    return synthesize(base, hunt, cases, **kwargs)


def test_every_candidate_vector_and_frontier_against_independent_oracle():
    raw, controls, cases = membership()
    raw["patch_allowlist"].append(
        {"action": "attend", "effect": 0, "rewards": [4, 10, 17]}
    )
    result = score(raw, cases)
    assert result.status == "COMPLETE"
    assert len(result.candidates) == 11
    vectors = {}
    for candidate in result.candidates:
        reference = FixtureInterpreter(yaml.safe_load(candidate.source))
        gap, _ = reference.exhaustive(controls["depth"])
        failed = 0
        loss = 0
        for case in controls["goldens"]:
            state, allowed = reference.replay(case["actions"])
            # Include exact original actor state, not just the reward field.
            actual = {
                "state": state.state,
                "allowed": allowed,
                "contribution": state.contribution,
                "reward": state.reward,
            }
            expected = case["expected"]
            failed += actual != expected
            loss += abs(actual["reward"] - expected["reward"])
        assert (
            candidate.residual_gap,
            candidate.failed_goldens,
            candidate.reward_loss,
        ) == (gap, failed, loss)
        # This grammar changes one leaf at each edited site.
        assert candidate.edit_cost == len(candidate.edits)
        vectors[candidate.sha256] = (gap, (failed, loss), len(candidate.edits))
    expected_hashes = set(vectors)
    for a, v in vectors.items():
        for b, w in vectors.items():
            if a != b and v != w and all(x >= y for x, y in zip(v, w, strict=True)):
                expected_hashes.discard(a)
    assert result.frontier == tuple(sorted(expected_hashes))
    limited = score(raw, cases, edit_budget=1)
    assert len(limited.candidates) == 5 and all(
        row.edit_cost == 1 for row in limited.candidates
    )


def test_lexicographic_collateral_precedes_loss_sum_and_keeps_ties():
    raw, _, cases = membership()
    row = score(raw, cases).candidates[0]
    rows = (
        replace(row, sha256="x", failed_goldens=1, reward_loss=100),
        replace(row, sha256="tied", failed_goldens=1, reward_loss=100),
        replace(row, sha256="y", failed_goldens=2, reward_loss=1),
        replace(row, sha256="missing", residual_gap=None),
        replace(
            row, sha256="ineligible", eligible=False, failed_goldens=0, reward_loss=0
        ),
    )
    assert nondominated(rows) == ("tied", "x")


@pytest.mark.parametrize("existing", [False, True])
def test_scoped_cap_is_atomic_per_actor_and_costs_all_changes(existing):
    raw, _, cases = membership()
    raw["actors"].append("guest")
    raw["patch_allowlist"] = [{"action": "attend", "effect": 1, "once_per_actor": True}]
    flag = "rb_once_attend_1"
    if existing:
        raw["state"][flag] = {"type": "bool", "initial": False}
    # Bound separately: two principals require their complete schedule in memoization.
    base = compile_model(yaml.safe_dump(raw))
    baseline = run_hunt(Engine(base), Bounds(depth=5))
    result = synthesize(base, baseline, cases, edit_budget=16)
    assert result.status == "COMPLETE" and len(result.candidates) == 1
    candidate = result.candidates[0]
    assert candidate.edit_cost == (7 if existing else 9)
    assert candidate.failed_goldens == 0
    engine = Engine(compile_model(candidate.source))
    actions = [Move("member", n) for n in ("join", "attend", "leave", "join", "attend")]
    actions.extend([Move("guest", "join"), Move("guest", "attend")])
    final = engine.replay(actions).final
    assert engine.snapshot(final, "member")["reward"] == 40
    assert engine.snapshot(final, "guest")["reward"] == 30
    assert (
        synthesize(
            base, baseline, cases, edit_budget=candidate.edit_cost - 1
        ).candidates
        == ()
    )


def test_old_revision_hash_survives_new_optional_permission():
    source = (FOLDER / "model.yaml").read_text()
    original = compile_model(source)
    raw = yaml.safe_load(source)
    raw["patch_allowlist"][0]["once_per_actor"] = False
    assert (
        compile_model(yaml.safe_dump(raw)).digest
        == original.digest
        == "b46528aa4e8c81f83da585719b3d8c0f2166f069a22e480e85b0aa153d686b04"
    )
    raw["patch_allowlist"][0]["once_per_actor"] = True
    assert compile_model(yaml.safe_dump(raw)).digest != original.digest
    raw["patch_allowlist"] = [{"action": "join", "effect": 0, "once_per_actor": True}]
    with pytest.raises(CompileError, match="reward effect"):
        compile_model(yaml.safe_dump(raw))


def test_new_invariant_violations_exclude_candidate():
    raw, _, cases = membership()
    raw["invariants"] = ["reward <= 140"]
    raw["patch_allowlist"] = [{"action": "attend", "effect": 0, "rewards": [90]}]
    result = score(raw, cases)
    assert not result.frontier and not result.candidates[0].eligible
    assert result.candidates[0].new_violations == ("member.invariants.0",)


def test_empty_comparison_is_unknown_and_partial_predicates_are_recorded():
    raw, _, cases = membership()
    raw["endpoint"] = "reward == 30"
    raw["patch_allowlist"] = [{"action": "attend", "effect": 0, "rewards": [90]}]
    result = score(raw, cases)
    assert result.candidates[0].residual_gap is None and not result.frontier
    raw["endpoint"] = "reward + 2147483500 >= 0"
    partial = score(raw, cases)
    assert partial.status == "PARTIAL" and partial.cutoff == "PREDICATE_ERROR"
    assert partial.candidates[0].old_witnesses_blocked is None and not partial.frontier

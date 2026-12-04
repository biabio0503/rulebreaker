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


def test_limits_revision_and_golden_contracts():
    raw, _, cases = membership()
    base = compile_model(yaml.safe_dump(raw))
    baseline = run_hunt(Engine(base))
    other = {**raw, "id": "changed"}
    with pytest.raises(ValueError, match="another revision"):
        synthesize(compile_model(yaml.safe_dump(other)), baseline, cases)
    for args in ({"timeout_s": 0}, {"max_candidates": True}, {"edit_budget": -1}):
        with pytest.raises(ValueError):
            synthesize(base, baseline, cases, **args)
    for corrupt in (
        (cases[0], cases[0]),
        (replace(cases[0], actor="missing"),),
        (replace(cases[0], allowed=(False,)),),
        (replace(cases[0], contribution=()),),
        (replace(cases[0], state=(("missing", False),)),),
    ):
        with pytest.raises(ValueError):
            synthesize(base, baseline, corrupt)
    timed = synthesize(base, baseline, cases, timeout_s=1e-9)
    assert (
        timed.status == "PARTIAL" and timed.cutoff == "TIMEOUT" and not timed.frontier
    )


def test_duplicate_noop_and_infeasible_scope_edits_are_bounded():
    raw, _, cases = membership()
    permission = raw["patch_allowlist"][0]
    permission["guards"] = [
        "not attended_in_membership",
        "not lifetime_attended",
        "(not lifetime_attended)",
    ]
    permission["rewards"] = []
    assert len(score(raw, cases, max_candidates=1).candidates) == 1
    # All 64 variables are in use; generating an extra cap would exceed the DSL limit.
    raw["state"].update(
        {f"unused{i}": {"type": "bool", "initial": False} for i in range(61)}
    )
    raw["patch_allowlist"] = [{"action": "attend", "effect": 1, "once_per_actor": True}]
    failed = score(raw, cases, edit_budget=16)
    assert len(failed.rejected) == 1 and not failed.candidates and not failed.frontier


def test_two_new_flags_get_separate_update_slots_and_preserve_other_state():
    raw, _, cases = membership()
    raw["state"]["rb_once_attend_0"] = {"type": "bool", "initial": True}
    raw["patch_allowlist"] = [
        {"action": "attend", "effect": i, "once_per_actor": True} for i in (0, 1)
    ]
    result = score(raw, cases, edit_budget=20)
    combined = next(row for row in result.candidates if len(row.edits) == 6)
    appended = [
        e.path[-1]
        for e in combined.edits
        if e.path[:3] == ("actions", 2, "effects") and len(e.path) == 4
    ]
    assert appended == [5, 6]
    source = yaml.safe_load(combined.source)
    assert source["state"]["rb_once_attend_0"]["initial"] is True
    assert source["state"]["rb_once_attend_0_1"]["initial"] is False

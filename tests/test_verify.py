"""Distinguish actual counterexamples, protected behavior and missing evidence."""

from dataclasses import replace

import yaml

from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt
from rulebreak.verify import verify
from test_patch import example


def changed(base, condition="not lifetime_attended", bonus=20, extra=False):
    raw = base.model.model_dump(by_alias=True, exclude_none=True)
    reward = raw["actions"][2]["effects"][1]
    reward["if"] = condition
    reward["add_reward"] = bonus
    if extra:
        raw["actions"][1]["effects"].append({"add_reward": 25})
    return compile_model(yaml.safe_dump(raw))


def test_club_pass_with_prior_and_fresh_evidence():
    base, cases = example()
    prior = run_hunt(Engine(base))
    result = verify(base, changed(base), prior, cases)
    assert result.verdict == "PASS"
    assert all(g.passed for g in result.goldens)
    assert len(result.old_pairs) == len(prior.pairs) and all(
        p.blocked or p.gap == 0 for p in result.old_pairs
    )
    assert result.fresh.status == "COMPLETE" and not result.fresh.pairs
    assert result.candidate_hash != base.digest


def test_absent_or_partial_evidence_yields_inconclusive():
    base, cases = example()
    fixed = changed(base)
    assert verify(base, fixed, run_hunt(Engine(base)), ()).verdict == "INCONCLUSIVE"
    assert (
        verify(base, fixed, run_hunt(Engine(base), Bounds(max_states=1)), cases).verdict
        == "INCONCLUSIVE"
    )
    assert (
        verify(
            base, fixed, run_hunt(Engine(base)), cases, cancelled=lambda: True
        ).verdict
        == "INCONCLUSIVE"
    )


def test_golden_loss_and_new_failure():
    base, cases = example()
    prior = run_hunt(Engine(base))
    loss = verify(base, changed(base, bonus=0), prior, cases)
    assert loss.verdict == "FAIL" and any(not g.passed for g in loss.goldens)
    new = verify(base, changed(base, extra=True), prior, cases)
    assert new.verdict == "FAIL" and new.fresh.pairs


def test_safe_fixture_and_mismatched_revision():
    safe, cases = example("volunteer-points")
    prior = run_hunt(Engine(safe))
    assert verify(safe, safe, prior, cases).verdict == "PASS"
    assert (
        verify(safe, safe, replace(prior, revision_hash="other"), cases).verdict
        == "INCONCLUSIVE"
    )


def test_fresh_search_finds_new_gap_even_when_goldens_and_all_old_pairs_pass():
    base, cases = example()
    raw = base.model.model_dump(by_alias=True, exclude_none=True)
    raw["actions"].append({"id": "receipt", "guard": "joined", "effects": []})
    old = compile_model(yaml.safe_dump(raw))
    prior = run_hunt(Engine(old))
    raw["actions"][2]["effects"][1]["if"] = "not lifetime_attended"
    raw["actions"][-1]["effects"] = [{"add_reward": 80}]
    result = verify(old, compile_model(yaml.safe_dump(raw)), prior, cases)
    assert all(g.passed for g in result.goldens) and all(
        p.gap == 0 for p in result.old_pairs
    )
    assert result.verdict == "FAIL" and result.reasons == ("FRESH_GAP",)


def test_scope_change_is_inconclusive_even_if_designer_expectations_survive():
    base, cases = example()
    raw = base.model.model_dump(by_alias=True, exclude_none=True)
    raw["normal_actions"].append("leave")
    result = verify(
        base, compile_model(yaml.safe_dump(raw)), run_hunt(Engine(base)), cases
    )
    assert result.verdict == "INCONCLUSIVE" and result.fresh is None

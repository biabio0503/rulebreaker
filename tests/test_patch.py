"""Known collateral and bounded frontier independently calculated for small policies."""

import json
from pathlib import Path

import pytest
import yaml

from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.patch import GoldenCase, synthesize
from rulebreak.search import Bounds, run_hunt


def example(case="club-attendance"):
    root = Path(__file__).parents[1] / "examples" / case
    compiled = compile_model((root / "model.yaml").read_text())
    contract = json.loads((root / "contract.json").read_text())
    cases = tuple(
        GoldenCase.from_data(g, contract["actor"]) for g in contract["goldens"]
    )
    return compiled, cases


def test_club_frontier_and_protected_reward():
    base, cases = example()
    before = base.model.model_dump(by_alias=True)
    result = synthesize(base, run_hunt(Engine(base)), cases)
    assert result.status == "COMPLETE"
    assert len(result.candidates) == 3
    by_edit = {row.edits[0].after: row for row in result.candidates}
    lifetime = by_edit["not lifetime_attended"]
    assert (
        lifetime.residual_gap == 0
        and lifetime.failed_goldens == 0
        and lifetime.reward_loss == 0
    )
    assert lifetime.edit_cost == 1 and result.frontier == (lifetime.sha256,)
    assert by_edit[0].failed_goldens > 0 and by_edit[10].residual_gap > 0
    assert base.model.model_dump(by_alias=True) == before


def test_bounds_and_missing_controls_do_not_produce_certified_candidates():
    base, cases = example()
    budget = run_hunt(Engine(base), Bounds(max_states=1))
    assert not synthesize(base, budget, cases).frontier
    assert not synthesize(base, run_hunt(Engine(base)), ()).frontier


def test_distinct_quest_repairs_with_identical_objectives_survive():
    base, cases = example("quest-receipt")
    # Two different guards, each a single name replacement, both block only
    # duplicate receipt awards. A second protected state flag stays false.
    raw = base.model.model_dump(by_alias=True, exclude_none=True)
    for name in ("manual_review", "appeal_open"):
        raw["state"][name] = {"type": "bool", "initial": False}
    raw["patch_allowlist"][0]["guards"] = ["manual_review", "appeal_open"]
    raw["patch_allowlist"][0]["rewards"] = []
    base = compile_model(yaml.safe_dump(raw))
    result = synthesize(base, run_hunt(Engine(base)), cases)
    assert len(result.frontier) == 2
    assert list(result.frontier) == sorted(result.frontier)
    assert {
        c.residual_gap for c in result.candidates if c.sha256 in result.frontier
    } == {0}


@pytest.mark.parametrize("case", ["club-attendance", "quest-receipt"])
def test_candidate_cap_records_unenumerated_work(case):
    base, cases = example(case)
    result = synthesize(base, run_hunt(Engine(base)), cases, max_candidates=1)
    assert result.status == "PARTIAL" and result.cutoff == "CANDIDATE_LIMIT"
    assert len(result.candidates) == 1 and not result.frontier

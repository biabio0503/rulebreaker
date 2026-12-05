"""Keep the eight preregistered development challenges in routine regression."""

import json
from pathlib import Path

import pytest
import yaml

from rulebreak.dsl.compiler import compile_model
from rulebreak.patch.scenarios import GoldenCase
from rulebreak.verify.cause_analysis import analyze_causes
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import verify_semantic

EXPERIMENT = (
    Path(__file__).resolve().parents[1]
    / "docs/optimization/2026-12-05/experiments/CAUSE-01"
)
CASES = json.loads((EXPERIMENT / "cases.json").read_text())["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
@pytest.mark.parametrize("mode", ["rules", "intent"])
def test_executable_minimal_sets(case, mode, monkeypatch):
    # Reuse the evaluator's public-input projection. The label stays in this test.
    monkeypatch.syspath_prepend(str(EXPERIMENT))
    from measure import normalize, public_packet

    packet = public_packet(case, mode)
    model = compile_model(yaml.safe_dump(packet["model"], sort_keys=False))
    request = SemanticRequest.model_validate(packet["request"])
    normal = tuple(
        GoldenCase.from_data(g, model.model.actors[0]) for g in packet["goldens"]
    )
    result = verify_semantic(model, request)
    witness = next(w for w in result.findings if w.property_id == case["target"]["id"])
    assert witness.certainty == "CONFIRMED"
    report = analyze_causes(model, request, witness, normal)
    assert report.complete, report.scope
    predicted = [[site.path for site in group] for group in report.minimal_sets]
    assert normalize(predicted) == normalize(case["expected_minimal_candidate_paths"])
    assert len(report.minimal_sets) == len(report.interventions)
    assert all(
        p.edits and p.protected_scenarios >= len(normal) for p in report.interventions
    )

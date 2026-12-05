"""Exercise the same reachable transition through explicit and inferred monitors."""

import json
import subprocess
import sys

import pytest
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.cause_analysis import analyze_causes
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_action_symmetry import NAMES, source


def permission(key, expect=True, **extra):
    return {
        "id": key,
        "kind": "permission",
        "action": NAMES[-1],
        "expect": expect,
        **extra,
    }


def intent(*properties, symmetry=True, **bounds):
    return SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": list(properties),
            "symmetry_inference": symmetry,
            "bounds": bounds,
        }
    )


@pytest.mark.parametrize(
    "guards,expect,risks",
    [
        (["count > 0", "count > 0", True], False, 1),
        (["count > 0", "count > 0", True], True, 1),
        (["count >= 0", "count >= 0", "count <= 2"], True, 0),
    ],
)
def test_parallel_obligations_keep_their_verdict_and_causal_evidence(
    guards, expect, risks
):
    model = compile_model(source(guards))
    req = intent(permission("first", expect), permission("second", expect))
    base = verify_semantic(model, req.model_copy(update={"symmetry_inference": False}))
    checked = verify_semantic(model, req)
    assert checked.contract_coverage == base.contract_coverage
    assert checked.symmetry.contract_status == base.status
    assert [w for w in checked.findings if w.basis != "inferred"] == base.findings
    inferred = [w for w in checked.findings if w.basis == "inferred"]
    assert len(inferred) == risks
    for finding in checked.findings:
        assert replay_semantic_witness(model, req, finding)
    for finding in inferred:
        proof = analyze_causes(model, req, finding)
        assert proof.first_violation_step == finding.first_violation_step == 1
        assert proof.direct_move == finding.moves[0]
        assert (
            proof.candidates == finding.causes
            and not proof.minimal_sets
            and not proof.complete
        )


def test_inferred_only_effect_has_no_explicit_coverage_or_minimum():
    actions = [
        {
            "id": name,
            "guard": "count >= 0",
            "effects": [{"set": "count", "value": 0}, {"set": "flag", "value": True}],
        }
        for name in NAMES
    ]
    actions[-1]["effects"].pop()
    model = compile_model(source([], actions=actions))
    req = intent(
        permission("asleep", when="count < 0"),
        {
            "id": "supposition",
            "basis": "inferred",
            "kind": "transition",
            "action": NAMES[0],
            "expect": "post_flag",
        },
    )
    run = verify_semantic(model, req)
    report = run.contract_coverage
    assert set(report.dynamic) == set(report.static.duties) == {"asleep"}
    assert report.dynamic["asleep"].status == "vacuous"
    assert not report.verified_variables and not report.verified_actions
    (risk,) = run.findings
    assert risk.kind == "transition" and risk.basis == "inferred"
    proof = analyze_causes(model, req, risk)
    assert proof.candidates == risk.causes and not proof.interventions


@pytest.mark.parametrize("bounds", [{"depth": 0}, {"transitions": 1}])
def test_unreached_contract_is_unknown_under_shared_limits(bounds):
    model = compile_model(source(["count > 0", "count > 0", True]))
    r = verify_semantic(model, intent(permission("asleep", when="count < 0"), **bounds))
    assert r.contract_coverage.dynamic["asleep"].status == "not_reached_within_bounds"
    assert not r.symmetry.complete and not r.findings


def test_initial_evaluation_error_before_any_symmetry_world():
    model = compile_model(source(["count > 0", "count > 0", True]))
    r = verify_semantic(
        model,
        intent(
            {
                "id": "overflow",
                "kind": "invariant",
                "expect": "2147483647 + count + 1 > 0",
            }
        ),
    )
    assert r.search_extent == "evaluation_error" and r.status == "INCONCLUSIVE"
    assert not r.symmetry.complete and not r.findings


def test_cli_and_api_agree_on_the_same_inferred_witness(tmp_path, lab):
    model = source(["count > 0", "count > 0", True])
    p = tmp_path / "board.json"
    p.write_text(model)
    cli = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                "-m",
                "rulebreak.verify",
                str(p),
                "--symmetry",
                "--cause-index",
                "0",
            ]
        )
    )
    client, _ = lab
    data = {"source": model, "contract": {"mode": "rules", "symmetry_inference": True}}
    report = client.post("/api/v1/semantic/analyze", json=data).json()
    for field in ("symmetry", "findings", "status"):
        assert cli[field] == report[field]
    detail = client.post(
        "/api/v1/semantic/causes",
        json={
            **data,
            "candidate_hash": report["candidate_hash"],
            "witness": report["findings"][0],
        },
    )
    assert detail.status_code == 200 and detail.json() == cli["cause_analysis"]


def test_two_peer_groups_after_a_producer_do_not_hide_two_contracts():
    # The first reachable mismatch requires open_gate. The two families differ
    # in parameter domain; their triggered state effects are deliberately alike.
    actions = [{"id": "open_gate", "effects": [{"set": "count", "value": 1}]}]
    for prefix, parameterized in [("basic", False), ("tagged", True)]:
        for index in range(3):
            action = {
                "id": f"{prefix}_{index}",
                "guard": "count == 2" if index < 2 else "count > 0",
                "effects": [{"set": "flag", "value": True}],
            }
            if parameterized:
                action["params"] = {"tag": {"type": "bool", "initial": True}}
            actions.append(action)
    model = compile_model(source([], actions=actions))
    properties = [
        {"id": x, "kind": "invariant", "expect": "not flag"}
        for x in ("safety", "separate_duty")
    ]
    req = intent(*properties)
    off = verify_semantic(model, req.model_copy(update={"symmetry_inference": False}))
    on = verify_semantic(model, req)
    assert off.contract_coverage == on.contract_coverage
    assert on.contract_coverage.verified_variables == ["flag"]
    confirmed = [w for w in on.findings if w.certainty == "CONFIRMED"]
    assert confirmed == off.findings and len(confirmed) == 2
    assert confirmed[0].moves == confirmed[1].moves
    detail = analyze_causes(model, req, confirmed[0])
    assert "open_gate" in [m.action for m in detail.predecessors]
    risks = [w for w in on.findings if w.basis == "inferred"]
    assert {w.condition.action for w in risks} == {"basic_2", "tagged_2"}
    for risk in risks:
        assert risk.moves[0].action == "open_gate" and replay_semantic_witness(
            model, req, risk
        )
        assert analyze_causes(model, req, risk).first_violation_step == 2


def test_deadline_during_sibling_scan_preserves_the_last_explicit_witness(monkeypatch):
    from rulebreak.verify import semantic_v2
    from rulebreak.verify.symmetry_observation import SymmetryChecks

    model = compile_model(source(["count > 0", "count > 0", True]))
    req = intent(permission("must_deny", False), permission("must_also_deny", False))
    clock = [0.0]
    monkeypatch.setattr(semantic_v2, "monotonic", lambda: clock[0])
    explicit = verify_semantic(
        model, req.model_copy(update={"symmetry_inference": False})
    )
    scan = SymmetryChecks.scan

    def scan_at_deadline(self, *args):
        clock[0] = req.bounds.seconds
        return scan(self, *args)

    monkeypatch.setattr(SymmetryChecks, "scan", scan_at_deadline)
    result = verify_semantic(model, req)
    assert len(explicit.findings) == 2 and result.findings == explicit.findings
    assert result.contract_coverage == explicit.contract_coverage
    assert result.symmetry.contract_status == "CONFIRMED"
    assert not result.symmetry.complete and result.symmetry.reason == "timeout"


def test_deadline_before_first_position_keeps_vacuity_unknown(monkeypatch):
    from rulebreak.verify import semantic_v2

    model = compile_model(source(["count > 0", "count > 0", True]))
    req = intent(permission("asleep", when="count < 0"))
    times = iter((0.0, req.bounds.seconds))
    monkeypatch.setattr(
        semantic_v2, "monotonic", lambda: next(times, req.bounds.seconds)
    )
    result = verify_semantic(model, req)
    assert result.reason == "timeout" and result.search_extent == "partial"
    assert not result.symmetry.complete and not result.findings
    assert (
        result.contract_coverage.dynamic["asleep"].status == "not_reached_within_bounds"
    )

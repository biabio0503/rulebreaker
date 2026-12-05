"""Revision-bound design review and independent finite transition oracles."""

import json
import subprocess
import sys

import pytest
from rulebreak.contracts.review import adopt_contract, review_contracts
from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic


def arena(*, delta=2, embedded=False):
    counter = {"type": "int", "min": 0, "max": 3, "initial": 0, "scope": "shared"}
    unit = {"min": 0, "max": 1, "initial": 0}
    doc = {
        "schema_version": 1,
        "id": "calibration",
        "actors": ["P"],
        "reward": unit,
        "contribution": {"work": unit},
        "normal_actions": [],
        "actions": [],
        "state": {"gate": {"type": "bool", "initial": True, "scope": "shared"}},
    }
    for name, obj, arg, rate in [
        ("ship", "stock", "size", 1),
        ("post", "spare", "lot", delta),
    ]:
        doc["state"][obj] = counter.copy()
        doc["actions"].append(
            {
                "id": name,
                "guard": f"{obj} <= 1 and gate",
                "params": {arg: {"type": "bool", "initial": True}},
                "target_bindings": {"unit": arg},
                "effects": [{"set": obj, "value": f"{obj} + {rate}", "if": arg}],
            }
        )
    if embedded:
        doc["obligations"] = [duty()]
    return doc


def duty(**extra):
    return {
        "id": "printed",
        "kind": "transition",
        "action": "ship",
        "actor": "P",
        "params": {"size": True},
        "when": "gate and pre_stock <= 1",
        "expect": "post_stock == pre_stock + 1",
        **extra,
    }


def run(doc, *props, risk=False, **kwargs):
    model = compile_model(json.dumps(doc))
    req = SemanticRequest.model_validate(
        {"mode": "intent" if props else "rules", "properties": list(props)}
    )
    return model, req, review_contracts(model, req, check_risks=risk, **kwargs)


@pytest.mark.parametrize("embedded", [False, True])
def test_finite_oracle_and_adoption(embedded):
    doc = arena(embedded=embedded)
    model, req, report = run(doc, *([] if embedded else [duty()]), risk=True)
    (suggestion,) = report.suggestions
    assert suggestion.proposed.basis == "inferred"
    assert (
        suggestion.proposed.params == {"lot": True} and suggestion.proposed.actor == "P"
    )
    assert suggestion.roles["stock"] == "spare" and suggestion.roles["size"] == "lot"
    bound = PropertyBinder(model.model).bind(suggestion.proposed)
    for start in range(4):
        for end in range(4):
            for gate in [True, False]:
                assert bound.when.evaluate({"gate": gate, "pre_spare": start}) == (
                    gate and start <= 1
                )
                assert bound.expect.evaluate(
                    {"pre_spare": start, "post_spare": end}
                ) == (end == start + 1)
    (risk,) = report.risk_check.findings
    assert risk.certainty == "POTENTIAL_RISK" and risk.observed["post_spare"] == 2
    assert replay_semantic_witness(model, report.risk_check.request, risk)
    assert not verify_semantic(model, req).findings
    adoption = adopt_contract(model, req, suggestion.token, "설계자가 같은 단위를 확인")
    assert req.properties == ([] if embedded else [suggestion.original])
    assert (
        adoption.original_contract_hash
        == report.contract_hash
        != adoption.adopted_contract_hash
    )
    after = verify_semantic(model, adoption.contract)
    assert after.witness.certainty == "CONFIRMED" and after.witness.moves == risk.moves
    assert after.contract_coverage.dynamic[suggestion.proposed.id].applications > 0
    assert {suggestion.proposed.id}.isdisjoint(
        verify_semantic(model, report.risk_check.request).contract_coverage.dynamic
    )
    assert not review_contracts(model, adoption.contract).suggestions
    with pytest.raises(ValueError):
        adopt_contract(model, adoption.contract, suggestion.token, "repeat")
    with pytest.raises(ValueError):
        adopt_contract(
            compile_model(json.dumps(arena(delta=1))), req, suggestion.token, "stale"
        )
    with pytest.raises(ValueError):
        adopt_contract(model, req, suggestion.token, "  ")


def test_extending_a_keeps_original_rules_evidence_and_ordinary_b_contract():
    doc = arena(embedded=True)
    doc["state"]["lit"] = {"type": "bool", "scope": "shared", "initial": True}
    doc["invariants"] = ["not lit"]
    doc["terminal"] = "not lit"
    model, original, review = run(doc, risk=True)
    original_result = verify_semantic(model, original)
    original_hit = next(w for w in original_result.findings if w.kind == "invariant")
    assert original_hit.basis == "explicit" and original_hit.certainty == "CONFIRMED"
    assert "include_rule_checks" not in original.model_dump()

    adopted = adopt_contract(model, original, review.suggestions[0].token, "reviewed")
    for request in (review.risk_check.request, adopted.contract):
        result = verify_semantic(model, request)
        assert original_result.coverage.keys() <= result.coverage.keys()
        retained = next(
            w for w in result.findings if w.property_id == original_hit.property_id
        )
        assert retained == original_hit
        assert replay_semantic_witness(model, request, retained)
        assert original_hit.property_id in result.contract_coverage.dynamic
        assert "closed_cycle" not in result.contract_coverage.dynamic

    historical = adopted.contract.model_dump(exclude={"include_rule_checks"})
    independent = SemanticRequest.model_validate(historical)
    assert independent.model_dump() == historical
    assert original_hit.property_id not in verify_semantic(model, independent).coverage


@pytest.mark.parametrize(
    "change",
    [
        "bounds",
        "scope",
        "guard",
        "actor",
        "binding",
        "write",
        "rate_kind",
        "unanchored",
    ],
)
def test_abstains_on_role_or_semantic_mismatch(change):
    doc = arena()
    target = doc["actions"][1]
    prop = duty()
    if change == "bounds":
        doc["state"]["spare"]["max"] = 4
    if change == "scope":
        doc["state"]["spare"]["scope"] = "actor"
    if change == "guard":
        target["guard"] = "spare <= 2 and gate"
    if change == "actor":
        doc["actors"].append("Q")
        target["actors"] = ["Q"]
    if change == "binding":
        target["target_bindings"] = {"box": "lot"}
    if change == "write":
        target["effects"][0]["if"] = "not lot"
    if change == "rate_kind":
        target["effects"][0]["value"] = "spare - 1"
    if change == "unanchored":
        prop["expect"] = "post_stock == pre_spare + 1"
    assert not run(doc, prop)[2].suggestions


@pytest.mark.parametrize(
    "extra",
    [
        {
            "action": "post",
            "params": {"lot": True},
            "when": True,
            "expect": "post_spare == pre_spare + 1",
        },
        {
            "action": "post",
            "params": {"lot": True},
            "when": True,
            "expect": "post_spare == pre_spare + 2",
        },
        {
            "kind": "invariant",
            "action": None,
            "params": {},
            "when": True,
            "expect": "spare <= 1",
        },
    ],
)
def test_existing_constraint_is_never_duplicated_or_overridden(extra):
    report = run(arena(), duty(), duty(id="other", **extra))[2]
    assert not any(s.proposed.action == "post" for s in report.suggestions)
    assert any(n.relation == "overlap_or_limit" for n in report.notes)


def test_no_tautological_or_impossible_new_duties():
    assert not run(arena(), duty(expect="post_stock == post_stock"))[2].suggestions
    assert not run(arena(), duty(when="gate and not gate"))[2].suggestions


def test_competing_inputs_and_distinct_channels():
    model, req, report = run(
        arena(), duty(), duty(id="different", expect="post_stock == pre_stock + 2")
    )
    assert not report.suggestions
    assert len(run(arena(), duty(), duty(id="same"))[2].suggestions) == 1
    inv = {
        "id": "excludes",
        "kind": "invariant",
        "when": "gate",
        "expect": "not (spare > 2)",
    }
    logic = run(arena(), inv, channels=frozenset({"logic"}))[2]
    assert not logic.suggestions
    assert {n.kind for n in logic.notes if n.relation == "converse"} == {"NEEDS_INTENT"}
    assert {n.relation for n in logic.notes if n.kind == "LOGICAL_CONSEQUENCE"} == {
        "mutual_exclusion",
        "contrapositive",
    }
    cov = run(arena(), inv, channels=frozenset({"coverage"}))[2]
    assert any(
        n.kind == "NEEDS_INTENT" and "ship" in n.targets and "post" not in n.targets
        for n in cov.notes
    )
    assert not review_contracts(model, req, channels=frozenset()).suggestions


def test_local_cli_and_api_use_same_decision(tmp_path, lab):
    source = json.dumps(arena(embedded=True))
    path = tmp_path / "sample.json"
    path.write_text(source)
    command = [sys.executable, "-m", "rulebreak.contracts", str(path)]
    cli = json.loads(subprocess.check_output([*command, "--check-risks"]))
    client, _ = lab
    body = {"source": source, "contract": {"mode": "rules"}}
    response = client.post(
        "/api/v1/semantic/contracts/review", json=body | {"check_risks": True}
    )
    assert response.status_code == 200 and cli == response.json()
    token = cli["suggestions"][0]["token"]
    adopted = client.post(
        "/api/v1/semantic/contracts/adopt",
        json=body | {"token": token, "reason": "단위 일치"},
    ).json()
    assert (
        json.loads(
            subprocess.check_output(
                [*command, "--adopt", token, "--reason", "단위 일치"]
            )
        )["contract"]
        == adopted["contract"]
    )
    assert (
        client.post(
            "/api/v1/semantic/analyze", json=body | {"contract": adopted["contract"]}
        ).json()["witness"]["certainty"]
        == "CONFIRMED"
    )


def test_permission_direction_and_e1_reentry():
    p = duty(kind="permission", criterion="precondition", when=True, expect="not gate")
    model, req, report = run(arena(), p, risk=True)
    (proposal,) = report.suggestions
    assert (
        proposal.proposed.criterion == "precondition"
        and proposal.proposed.kind == "permission"
    )
    assert any(n.relation == "necessary_sufficient" for n in report.notes)
    assert not review_contracts(model, report.risk_check.request).suggestions
    assert all(w.certainty == "POTENTIAL_RISK" for w in report.risk_check.findings)
    assert any(w.observed["gate"] is True for w in report.risk_check.findings)
    limited = req.model_copy(
        update={"bounds": req.bounds.model_copy(update={"transitions": 1})}
    )
    risk = review_contracts(model, limited, check_risks=True).risk_check
    assert risk.search_extent == "partial" and risk.transitions <= 1
    assert risk.reason == "transition_limit"


def test_logic_order_resource_and_terminal_stay_design_questions():
    doc = arena()
    doc["terminal"] = "stock == 3"
    p = duty(id="sequence", criterion="action_order", prerequisite_actions=["post"])
    report = run(doc, p)[2]
    assert not report.suggestions
    assert {"order", "resource_action", "termination_victory"} <= {
        n.relation for n in report.notes if n.kind == "NEEDS_INTENT"
    }


def test_conflicting_permission_and_global_shared_invariant():
    forbid = {"kind": "permission", "id": "ban", "action": "post", "expect": False}
    assert not run(arena(), duty(), forbid)[2].suggestions
    doc = arena()
    doc["actors"].append("Q")
    other = {"id": "shared", "kind": "invariant", "actor": "Q", "expect": "spare == 0"}
    assert not run(doc, duty(), other)[2].suggestions


def test_exclusion_does_not_imply_one_option_is_required():
    report = run(
        arena(),
        {"id": "exclusive", "kind": "invariant", "expect": "not (gate and spare > 0)"},
    )[2]
    (note,) = [n for n in report.notes if n.relation == "exclusion_exhaustiveness"]
    assert note.kind == "NEEDS_INTENT" and not report.suggestions

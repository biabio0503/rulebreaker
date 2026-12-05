"""Reachable symmetry observations, resource sharing, and revision-bound receipts."""

import json

import pytest

from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.expressions import BOOL, INT, parse_expression
from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import (
    replay_semantic_witness,
    semantic_trace_findings,
    verify_semantic,
)
from rulebreak.verify.symmetry import shape, symmetry_families

NAMES = ("weave", "stamp", "turn")
ACTOR = "visitor"


def source(guards, *, actions=None, **extra):
    actions = actions or [
        {"id": name, "guard": guard, "effects": [{"set": "flag", "value": True}]}
        for name, guard in zip(NAMES, guards, strict=True)
    ]
    unit = {"min": 0, "max": 2, "initial": 0}
    return json.dumps(
        {
            "schema_version": 1,
            "id": "sample",
            "actors": [ACTOR],
            "state": {
                "count": {"type": "int", **unit},
                "flag": {"type": "bool", "initial": False},
            },
            "actions": actions,
            "normal_actions": [],
            "reward": unit,
            "contribution": {"score": unit},
            **extra,
        }
    )


def request(**options):
    return SemanticRequest(mode="rules", symmetry_inference=True, **options)


@pytest.mark.parametrize(
    "guards,expected",
    [
        (["count >= 0", "0 <= count", "count > 0"], (True, False)),
        (["count > 0", "0 < count", "count >= 0"], (False, True)),
    ],
)
def test_renamed_family_comparison_both_directions(guards, expected):
    model = compile_model(source(guards))
    assert symmetry_families(model) == [NAMES]
    result = verify_semantic(model, request())
    assert result.symmetry.complete
    (w,) = result.findings
    assert (w.expected, w.actual) == expected
    assert w.condition.action == NAMES[-1]
    assert w.observed["peer_action"] in NAMES[:2]
    assert w.certainty == "POTENTIAL_RISK" and w.basis == "inferred"
    assert replay_semantic_witness(model, request(), w)
    changed = w.model_copy(update={"observed": w.observed | {"peer_allowed": w.actual}})
    assert not replay_semantic_witness(model, request(), changed)


def test_parameter_role_and_denial_omitted_by_standard_search_pruning():
    actions = []
    for name, arg in zip(NAMES, ("who", "which", "piece"), strict=True):
        actions.append(
            {
                "id": name,
                "params": {arg: {"type": "bool", "initial": True}},
                "target_bindings": {"object": arg},
                "guard": f"{arg} and count >= 0"
                if name != "turn"
                else f"{arg} and count > 0",
                "effects": [{"set": "flag", "value": arg}],
            }
        )
    model = compile_model(source([], actions=actions))
    w = verify_semantic(model, request()).witness
    assert w.actual is False and w.moves[-1].params == {"piece": True}
    assert w.observed["peer_param.who"] is True
    assert replay_semantic_witness(model, request(), w)


def test_state_only_dedup_does_not_merge_primary_history():
    model = compile_model(
        source(
            ["count > 0", "count > 0", True],
            obligations=[
                {
                    "id": "symmetry_2",
                    "kind": "action_limit",
                    "action": "turn",
                    "limit": 2,
                }
            ],
        )
    )
    old = verify_semantic(model, SemanticRequest(mode="rules"))
    checked = verify_semantic(model, request())
    assert old.findings == [w for w in checked.findings if w.certainty == "CONFIRMED"]
    assert len(old.witness.moves) == 3
    assert checked.states == old.states
    (risk,) = [w for w in checked.findings if w.certainty == "POTENTIAL_RISK"]
    assert risk.property_id == "symmetry_2_" and replay_semantic_witness(
        model, request(), risk
    )
    limited = verify_semantic(
        model,
        request(bounds=old.bounds.model_copy(update={"transitions": old.transitions})),
    )
    assert limited.witness == old.witness
    assert (
        not limited.symmetry.complete and limited.symmetry.reason == "transition_limit"
    )


def test_repeated_trace_records_first_observation():
    model = compile_model(source(["count > 0", "count > 0", True]))
    move = BoardMove(actor=ACTOR, action=NAMES[-1])
    (w,) = semantic_trace_findings(model, request(), [move, move])
    assert w.first_violation_step == 1
    assert replay_semantic_witness(model, request(), w)
    assert not replay_semantic_witness(
        model, request(), w.model_copy(update={"first_violation_step": 2})
    )


def test_equivalent_ast_and_short_circuit_errors():
    symbols = {"n": INT, "ok": BOOL}

    def tree(expr):
        return parse_expression(expr, symbols, BOOL)

    a, b = tree("ok and n + 1 > 0"), tree("n + 1 > 0 and ok")
    assert shape(a, {}) != shape(b, {})
    assert not a.evaluate({"n": 2**31 - 1, "ok": False})
    with pytest.raises(ValueError, match="32-bit"):
        b.evaluate({"n": 2**31 - 1, "ok": False})
    assert shape(tree("ok and n > 1"), {}) == shape(tree("1 < n and not not ok"), {})


def test_no_claim_for_unreachable_difference_or_rolled_back_effect():
    model = compile_model(source(["count >= 0", "count >= 0", "count <= 2"]))
    result = verify_semantic(model, request())
    assert (
        result.symmetry.candidates and result.symmetry.complete and not result.findings
    )
    actions = [
        {
            "id": name,
            "effects": [
                {"set": "flag", "value": True},
                {"set": "count", "value": "count + 3"},
            ],
        }
        for name in NAMES
    ]
    actions[-1]["effects"] = actions[-1]["effects"][:1]
    result = verify_semantic(compile_model(source([], actions=actions)), request())
    assert result.symmetry.candidates and not result.findings
    shallow = verify_semantic(model, request(bounds={"depth": 0}))
    assert not shallow.symmetry.complete and not shallow.findings


@pytest.mark.parametrize("version", [1, 2])
def test_public_packet_and_compact_replay(lab, version):
    client, _ = lab
    data = {
        "source": source(["count > 0", "count > 0", True]),
        "contract": {"mode": "rules", "symmetry_inference": True},
    }
    response = client.post(
        f"/api/v1/semantic/result?explanation_version={version}", json=data
    )
    assert response.status_code == 200
    report = response.json()["analysis"]
    (w,) = report["findings"]
    receipt = {k: w[k] for k in ("kind", "property_id", "actor", "moves")}
    payload = data | {
        "candidate_hash": report["candidate_hash"],
        "receipt": receipt | {"sha256": report["evidence_hashes"][0]},
    }
    assert client.post("/api/v1/semantic/replay", json=payload).json() == {
        "matched": True
    }

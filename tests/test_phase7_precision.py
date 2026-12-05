"""Regressions at the observation, evidence storage and temporal state boundaries."""

from itertools import product

import pytest
from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.cause_analysis import analyze_causes
from rulebreak.verify.semantic_v2 import (
    replay_semantic_witness,
    semantic_trace_findings,
    verify_semantic,
)
from test_semantic_v2 import game, req


@pytest.mark.parametrize("criterion", [None, "ownership", "precondition"])
def test_permission_attribution_keeps_final_grounding(criterion):
    model = game(
        [
            {
                "id": "choose",
                "params": {"variant": {"type": "bool", "initial": False}},
                "effects": [],
            }
        ]
    )
    prop = {
        "id": "permission_check",
        "kind": "permission",
        "action": "choose",
        "expect": False,
    }
    if criterion:
        prop["criterion"] = criterion
    request = req(prop)
    moves = [
        BoardMove(actor="first", action="choose", params={"variant": value})
        for value in (False, True)
    ]
    (witness,) = semantic_trace_findings(model, request, moves)
    assert witness.first_violation_step == 2
    assert replay_semantic_witness(model, request, witness)
    assert analyze_causes(model, request, witness).direct_move == moves[1]


def test_forged_absence_certificate_cannot_supply_cause_sites():
    model = game([{"id": "wait", "effects": []}])
    request = req({"id": "possible", "kind": "reachability", "expect": "x == 1"})
    witness = verify_semantic(model, request).witness.model_copy(deep=True)
    witness.certificate.digest = "mismatched"
    analysis = analyze_causes(model, request, witness)
    assert not analysis.candidates and not analysis.observation_sites
    assert "does not replay" in analysis.scope


def test_inferred_evidence_limit_preserves_later_explicit_witness(monkeypatch):
    from rulebreak.verify import semantic_v2

    monkeypatch.setattr(semantic_v2, "MAX_EVIDENCE_CELLS", 40)
    model = game(
        [{"id": "go", "effects": [{"set": "x", "value": "x+1"}]}],
        obligations=[{"id": "safety", "kind": "invariant", "expect": "x < 2"}],
    )
    request = req(
        {"id": "guess", "kind": "invariant", "basis": "inferred", "expect": "x == 0"}
    )
    result = verify_semantic(model, request)
    assert result.reason == "evidence_size_limit" and result.search_extent == "partial"
    assert result.witness.property_id == "safety"
    assert replay_semantic_witness(model, request, result.witness)


def test_monitor_product_matches_unmerged_words():
    from rulebreak.verify.liveness_capture import GraphCapture

    names = ["a", "b", "c", "r"]
    model = game([{"id": name, "actors": ["first"], "effects": []} for name in names])
    request = req(
        {
            "id": "quota",
            "kind": "action_limit",
            "actor": "first",
            "action": "a",
            "limit": 1,
            "reset_action": "r",
        },
        {
            "id": "due",
            "kind": "response",
            "criterion": "required_action",
            "action": "a",
            "actor": "first",
            "fulfill_action": "b",
            "when": True,
            "within": 2,
            "expect": True,
        },
        {
            "id": "order",
            "kind": "transition",
            "criterion": "action_order",
            "action": "c",
            "actor": "first",
            "prerequisite_actions": ["a", "b"],
            "reset_action": "r",
            "expect": True,
        },
    )
    capture = GraphCapture()
    result = verify_semantic(model, request, graph_capture=capture)

    def independent(history):
        count, age, phase = 0, -1, 0
        for move in history:
            count = 0 if move == "r" else min(2, count + (move == "a"))
            if move == "b":
                age = -1
            elif age >= 0 or move == "a":
                age = min(2, age + 1)
            if move == "r":
                phase = 0
            elif phase < 2 and move == ("a", "b")[phase]:
                phase += 1
        return count, age, phase

    edges = set()
    for length in range(1, 7):
        for word in product(names, repeat=length):
            edges.add((independent(word[:-1]), word[-1], independent(word)))
    actual = {
        (world[1], choice.candidate.action, capture.worlds[dest][1])
        for world, row in zip(capture.worlds, capture.edges, strict=True)
        for dest, choice in row
    }
    assert actual == edges and (result.states, result.transitions) == (13, 52)
    assert {w.property_id: len(w.moves) for w in result.findings} == {
        "order": 1,
        "quota": 2,
        "due": 3,
    }


def test_size_and_clock_limits_preserve_only_secured_evidence(monkeypatch):
    from rulebreak.verify import semantic_v2

    model = game([{"id": "go", "effects": [{"set": "x", "value": "x+1"}]}])
    risk = {"id": "guess", "kind": "invariant", "basis": "inferred", "expect": "x == 0"}
    request = req(risk, {"id": "safe", "kind": "invariant", "expect": "x < 8"})
    original = semantic_v2._Machine.attach
    attached = []

    def save(self, witness, *args, **kwargs):
        value = original(self, witness, *args, **kwargs)
        attached.append(value)
        return value

    monkeypatch.setattr(semantic_v2._Machine, "attach", save)
    result = verify_semantic(model, request, cancelled=lambda: bool(attached))
    assert result.search_extent == "partial" and result.reason == "cancelled"
    assert result.findings == attached and result.witness.property_id == "guess"
    monkeypatch.setattr(semantic_v2, "MAX_EVIDENCE_CELLS", 1)
    result = verify_semantic(model, req(risk))
    assert result.search_extent == "partial" and result.status == "INCONCLUSIVE"
    assert not result.findings


def test_old_grounding_marker_requires_a_matching_archived_receipt():
    from rulebreak.verify.semantic_v2 import prior_permission_receipts

    model = game(
        [
            {
                "id": "pick",
                "params": {"v": {"type": "bool", "initial": False}},
                "effects": [],
            }
        ]
    )
    request = req(
        {
            "id": "blocked",
            "kind": "permission",
            "criterion": "precondition",
            "action": "pick",
            "expect": False,
        }
    )
    word = [
        BoardMove(actor="first", action="pick", params={"v": value})
        for value in (False, True)
    ]
    (w,) = semantic_trace_findings(model, request, word)
    prior = w.model_copy(update={"first_violation_step": 1})
    assert prior in list(prior_permission_receipts(model, request, [w]))
    assert not replay_semantic_witness(model, request, prior)


def test_clock_expiring_during_inferred_attachment_keeps_same_edge_explicit(
    monkeypatch,
):
    from rulebreak.verify import semantic_v2

    clock = [0.0]
    monkeypatch.setattr(semantic_v2, "monotonic", lambda: clock[0])
    attach = semantic_v2._Machine.attach

    def advance_clock(machine, witness, *args, **kwargs):
        result = attach(machine, witness, *args, **kwargs)
        if witness.basis == "inferred":
            clock[0] = 20.0
        return result

    monkeypatch.setattr(semantic_v2._Machine, "attach", advance_clock)
    model = game(
        [{"id": "go", "effects": [{"set": "x", "value": 1}]}],
        obligations=[{"id": "safety", "kind": "invariant", "expect": "x == 0"}],
    )
    request = req(
        {"id": "guess", "kind": "invariant", "basis": "inferred", "expect": "x == 0"}
    )
    result = verify_semantic(model, request)
    assert result.reason == "timeout" and result.search_extent == "partial"
    assert [w.property_id for w in result.findings] == ["safety", "guess"]
    assert all(replay_semantic_witness(model, request, w) for w in result.findings)


def test_independent_writers_keep_unique_keys_after_risk_storage_reclamation(
    monkeypatch,
):
    import json

    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2

    data = game(
        [{"id": name, "effects": [{"set": "x", "value": True}]} for name in "abc"]
        + [{"id": "walk", "guard": "y < 4", "effects": [{"set": "y", "value": "y+1"}]}],
        {
            "x": {"type": "bool", "initial": False},
            "y": {"type": "int", "min": 0, "max": 4, "initial": 0},
        },
        obligations=[{"id": "safe", "kind": "invariant", "expect": "not x"}],
    ).model.model_dump(by_alias=True, exclude_unset=True)
    data["actors"] = ["first"]
    model = compile_model(json.dumps(data))
    request = req(
        {"id": "risk", "basis": "inferred", "kind": "invariant", "expect": "y < 4"},
        independent_invariant_causes=True,
    )
    for budget in (58, 60, 72, 1000):
        monkeypatch.setattr(semantic_v2, "MAX_EVIDENCE_CELLS", budget)
        result = verify_semantic(model, request)
        assert sorted(
            w.moves[-1].action for w in result.findings if w.property_id == "safe"
        ) == list("abc")
        assert all(replay_semantic_witness(model, request, w) for w in result.findings)

"""Property-language errors, exhausted progress and independent intent/edition boundaries."""

import pytest
from pydantic import ValidationError
from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.semantic_types import SemanticProperty, SemanticRequest
from rulebreak.verify.semantic_v2 import (
    replay_semantic_witness,
    semantic_trace_findings,
    verify_semantic,
)
from test_semantic_v2 import game, req


@pytest.mark.parametrize(
    "spec",
    [
        {"kind": "permission", "expect": True},
        {"kind": "invariant", "expect": True, "params": {"side": True}},
        {"kind": "response", "expect": "x > 1"},
        {"kind": "transition", "action": "sow", "expect": True, "within": 1},
        {"kind": "action_limit", "action": "sow", "limit": 1, "reset_action": "sow"},
        {"kind": "invariant", "expect": True, "limit": 1},
        {"kind": "resource_growth", "fields": ["x", "x"]},
        {"kind": "resource_growth", "fields": ["x"], "weights": {"y": 2}},
        {"kind": "invariant", "expect": True, "weights": {"x": 2}},
        {"kind": "invariant", "action": "sow", "expect": True},
        {"kind": "deadlock", "actor": "first"},
        {"kind": "reachability", "expect": True, "when": "x == 0"},
        {"kind": "resource_conservation", "fields": ["x"], "expect": False},
        {"kind": "terminal"},
    ],
)
def test_malformed_independent_requirements_are_rejected_before_exploration(spec):
    with pytest.raises(ValidationError):
        SemanticProperty.model_validate({"id": "duty", **spec})


@pytest.mark.parametrize(
    "request_data",
    [
        {"mode": "intent"},
        {"mode": "rules", "reference_policy": {"required": ["*"]}},
        {
            "mode": "intent",
            "properties": [
                {"id": "g", "kind": "deadlock"},
                {"id": "g", "kind": "closed_cycle"},
            ],
        },
        {
            "mode": "reference",
            "reference_policy": {"allowed": ["state.x"], "required": ["state.x"]},
        },
        {"mode": "reference", "reference_policy": {"allowed": ["*"]}},
    ],
)
def test_judgment_modes_keep_separate_inputs(request_data):
    with pytest.raises(ValidationError):
        SemanticRequest.model_validate(request_data)


@pytest.mark.parametrize(
    "prop",
    [
        {"kind": "transition", "action": "missing", "expect": True},
        {
            "kind": "permission",
            "action": "sow",
            "params": {"missing": 1},
            "expect": True,
        },
        {
            "kind": "permission",
            "action": "sow",
            "params": {"amount": 11},
            "expect": True,
        },
        {
            "kind": "permission",
            "action": "sow",
            "params": {"amount": True},
            "expect": True,
        },
        {
            "kind": "permission",
            "action": "sow",
            "params": {"from_bank": 1},
            "expect": True,
        },
        {
            "kind": "permission",
            "action": "sow",
            "params": {"color": "yellow"},
            "expect": True,
        },
        {"kind": "action_limit", "action": "sow", "limit": 3, "reset_action": "tax"},
        {"kind": "resource_conservation", "fields": ["absent"]},
        {"kind": "invariant", "actor": "guest", "expect": True},
    ],
)
def test_cannot_exercise_unknown_actor_action_target_or_type(prop):
    m = game(
        [
            {
                "id": "sow",
                "params": {
                    "amount": {"type": "int", "min": 1, "max": 2, "initial": 1},
                    "from_bank": {"type": "bool", "initial": True},
                    "color": {
                        "type": "enum",
                        "values": ["red", "blue"],
                        "initial": "blue",
                    },
                },
                "effects": [],
            }
        ]
    )
    r = verify_semantic(m, req({"id": "claim", **prop}))
    assert r.status == "INCONCLUSIVE" and r.witness is None


def test_missing_required_action_and_invalid_reported_trace_prefix():
    m = game([{"id": "wait", "effects": []}])
    q = req(
        {
            "id": "must_pay",
            "kind": "permission",
            "action": "pay",
            "params": {"color": "blue"},
            "expect": True,
        }
    )
    w = verify_semantic(m, q).witness
    assert not w.trace[-1].allowed and w.trace[-1].reason == "UNKNOWN_ACTION"
    assert w.causes[0].path == ["actions"]
    assert replay_semantic_witness(m, q, w)
    with pytest.raises(ValueError, match="rejected prefix"):
        semantic_trace_findings(
            m, q, [*w.moves, BoardMove(action="wait", actor="first")]
        )
    with pytest.raises(ValueError, match="unmodeled"):
        semantic_trace_findings(m, q, [BoardMove(action="forge", actor="first")])
    q.bounds.depth = 0
    assert not replay_semantic_witness(m, q, w)
    with pytest.raises(ValueError, match="depth"):
        semantic_trace_findings(m, q, w.moves)


def test_multistep_scc_and_nonterminal_deadlock_have_distinct_proofs():
    actions = [
        {"id": "enter", "guard": "x == 0", "effects": [{"set": "x", "value": 1}]},
        {"id": "advance", "guard": "x == 1", "effects": [{"set": "x", "value": 2}]},
        {
            "id": "return_token",
            "guard": "x == 2",
            "effects": [{"set": "x", "value": 1}],
        },
    ]
    demand = req({"id": "must_exit", "kind": "closed_cycle"})
    m = game(actions, terminal="x == 3")
    w = verify_semantic(m, demand).witness
    assert w.loop_start == 1 and w.certificate.members == 2
    assert [move.action for move in w.moves] == ["enter", "advance", "return_token"]
    assert replay_semantic_witness(m, demand, w)
    closed = game(actions[:1], terminal="x == 3")
    duty = req({"id": "must_move", "kind": "deadlock"})
    w = verify_semantic(closed, duty).witness
    assert w.moves[0].action == "enter" and w.observed["tested_choices"] == 2
    assert replay_semantic_witness(closed, duty, w)
    assert verify_semantic(closed, demand).status == "PROVEN"


def test_response_terminal_exemption_and_successful_discharge():
    acts = [
        {"id": "announce", "guard": "x == 0", "effects": [{"set": "x", "value": 1}]},
        {"id": "answer", "guard": "x == 1", "effects": [{"set": "x", "value": 2}]},
    ]
    p = {
        "id": "debt",
        "kind": "response",
        "action": "announce",
        "within": 1,
        "expect": "x == 2",
    }
    assert verify_semantic(game(acts), req(p)).status == "PROVEN"
    q = req(p)
    m = game(acts, terminal="x == 1")
    w = verify_semantic(m, q).witness
    assert w.observed["reason"] == "terminal" and replay_semantic_witness(m, q, w)
    assert (
        verify_semantic(m, req({**p, "exempt_when": "x == 1"})).status == "INCONCLUSIVE"
    )
    # A pending eventuality can also stop with no legal move and without a declared terminal.
    r = verify_semantic(game(acts[:1]), q)
    assert r.status == "INCONCLUSIVE" and r.reason == "pending_without_legal_successor"


def test_proof_cannot_reuse_a_shadowed_state_or_incompatible_reference_input():
    m = game(
        [{"id": "wait", "effects": []}],
        state={
            "x": {"type": "bool", "initial": False},
            "pre_x": {"type": "bool", "initial": True},
        },
    )
    q = req({"id": "gate", "kind": "permission", "action": "wait", "expect": "x"})
    assert verify_semantic(m, q).status == "INCONCLUSIVE"
    assert verify_semantic(m, req(), reference=m).status == "INCONCLUSIVE"
    assert (
        verify_semantic(m, SemanticRequest(mode="reference")).status == "INCONCLUSIVE"
    )
    embedded = game(
        [{"id": "wait", "effects": []}],
        obligations=[{"id": "duty", "kind": "deadlock"}],
    )
    assert (
        verify_semantic(
            embedded, req({"id": "duty", "kind": "reachability", "expect": True})
        ).status
        == "INCONCLUSIVE"
    )


def test_two_applicable_permission_requirements_can_conflict_in_a_reachable_position():
    m = game(
        [
            {"id": "advance", "guard": "x == 0", "effects": [{"set": "x", "value": 1}]},
            {"id": "select_token", "effects": []},
        ]
    )
    yes = {
        "id": "available",
        "kind": "permission",
        "action": "select_token",
        "when": "x == 1",
        "expect": True,
    }
    no = {
        "id": "locked",
        "kind": "permission",
        "action": "select_token",
        "when": "x >= 1",
        "expect": False,
    }
    q = req(yes, no)
    r = verify_semantic(m, q)
    conflicts = [w for w in r.findings if w.kind == "contradiction"]
    assert len(conflicts) == 1 and conflicts[0].basis == "structural"
    w = conflicts[0]
    assert [c.path for c in w.causes] == [["properties", 0], ["properties", 1]]
    assert len(w.moves) == 2 and replay_semantic_witness(m, q, w)
    # A suspected custom cannot turn a coherent confirmed policy into a confirmed contradiction.
    rq = req(yes, {**no, "basis": "inferred"})
    assert all(w.certainty == "POTENTIAL_RISK" for w in verify_semantic(m, rq).findings)
    separate = req(yes, {**no, "when": "x == 0"})
    assert not any(
        w.kind == "contradiction" for w in verify_semantic(m, separate).findings
    )


def test_bitmask_of_mandated_counters_explains_a_derived_terminal_observation():
    ref = game([{"id": "score", "effects": []}], terminal="reward > 0 and plays > 0")
    cand = game(
        [
            {
                "id": "score",
                "effects": [
                    {"add_reward": 1},
                    {"add_contribution": "plays", "value": 1},
                ],
            }
        ],
        terminal="reward > 0 and plays > 0",
    )
    q = SemanticRequest.model_validate(
        {"mode": "reference", "reference_policy": {"required": ["*"]}}
    )
    r = verify_semantic(cand, q, reference=ref)
    assert {w.kind for w in r.findings} == {"reward", "contribution"}
    assert r.dependent_observations["terminal[first]"] == [
        "contribution.plays",
        "reward",
    ]
    # A difference can be suppressed only by a substitution allowed in the candidate's domain.
    outside = game(
        [{"id": "score", "effects": []}],
        reward={"min": 0, "max": 10, "initial": 8},
        terminal="reward > 5",
    )
    inside = game([{"id": "score", "effects": []}], terminal="reward > 5")
    r = verify_semantic(inside, q, reference=outside)
    assert {w.kind for w in r.findings} >= {"reward", "terminal"}


def test_branched_shortcuts_do_not_imply_a_short_replayable_cycle():
    actions = [
        {
            "id": "enter",
            "params": {"to": {"type": "int", "min": 1, "max": 4, "initial": 1}},
            "guard": "x == 0",
            "effects": [{"set": "x", "value": "to"}],
        },
        {
            "id": "tick",
            "guard": "x > 0 and x < 4",
            "effects": [{"set": "x", "value": "x+1"}],
        },
        {"id": "wrap", "guard": "x == 4", "effects": [{"set": "x", "value": 1}]},
    ]
    m = game(actions, terminal="x == 5")
    duty = {"id": "progress", "kind": "closed_cycle"}
    short = verify_semantic(m, req(duty, bounds={"depth": 2}))
    assert (
        short.status == "BOUNDED_NO_FINDING" and short.reason == "witness_depth_limit"
    )
    long = verify_semantic(m, req(duty, bounds={"depth": 5}))
    assert long.witness.certificate.members == 4 and len(long.witness.moves) == 5


def test_failed_conjunct_traces_only_working_producers_and_marks_a_missing_effect():
    m = game([{"id": "trade", "effects": [{"set": "x", "if": False, "value": 2}]}])
    q = req(
        {
            "id": "outcome",
            "kind": "transition",
            "action": "trade",
            "expect": "pre_x >= 0 and post_x == 2",
        }
    )
    w = verify_semantic(m, q).witness
    assert w.causes[0].path == ["actions", 0, "effects", 0, "if"]
    assert replay_semantic_witness(m, q, w)
    missing = game([{"id": "trade", "effects": []}])
    w = verify_semantic(missing, q).witness
    assert w.causes[0].path == ["actions", 0, "effects"]
    assert replay_semantic_witness(missing, q, w)


def test_arithmetic_failure_in_each_model_cannot_be_counted_as_equivalence():
    broken = game([{"id": "add", "effects": [{"set": "x", "value": "2147483647 + 1"}]}])
    normal = game([{"id": "add", "effects": []}])
    q = SemanticRequest.model_validate(
        {"mode": "reference", "reference_policy": {"required": ["*"]}}
    )
    for a, b, first in ((broken, normal, "Candidate"), (normal, broken, "Reference")):
        r = verify_semantic(a, q, reference=b)
        assert r.status == "INCONCLUSIVE" and r.reason.startswith(first)


def test_shortest_closed_component_witness_considers_every_reachable_entry():
    # All three members are reachable in one move. Only the last has a self-loop.
    m = game(
        [
            {
                "id": "enter",
                "params": {"to": {"type": "int", "min": 1, "max": 3, "initial": 1}},
                "guard": "x == 0",
                "effects": [{"set": "x", "value": "to"}],
            },
            {
                "id": "step",
                "guard": "x > 0 and x < 3",
                "effects": [{"set": "x", "value": "x + 1"}],
            },
            {"id": "repeat", "guard": "x == 3", "effects": []},
            {
                "id": "wrap",
                "guard": "x == 3",
                "effects": [{"set": "x", "value": 1}],
            },
        ],
        terminal="x == 4",
    )
    for bound in (2, 6):
        request = req(
            {"id": "progress", "kind": "closed_cycle"}, bounds={"depth": bound}
        )
        w = verify_semantic(m, request).witness
        assert w and [move.action for move in w.moves] == ["enter", "repeat"]
        assert w.moves[0].params == {"to": 3} and w.loop_start == 1
        assert w.certificate.members == 3 and replay_semantic_witness(m, request, w)


def test_a_single_contract_can_explain_two_simultaneously_incorrect_writers():
    m = game(
        [{"id": "pack", "effects": [{"set": "x", "value": 3}, {"add_reward": 2}]}],
        terminal="x > 0",
    )
    q = req(
        {
            "id": "bag",
            "kind": "transition",
            "action": "pack",
            "expect": "post_x == 2 and post_reward == pre_reward + 1",
        }
    )
    w = verify_semantic(m, q).witness
    assert w and {tuple(p.path) for p in w.causes} == {
        ("actions", 0, "effects", 0, "value"),
        ("actions", 0, "effects", 1, "add_reward"),
    }
    assert replay_semantic_witness(m, q, w)


def test_report_keeps_search_extent_separate_from_finding_certainty():
    board = game([{"id": "move", "effects": [{"set": "x", "value": 1}]}])
    broken = {"id": "initial", "kind": "invariant", "expect": "x > 0"}
    valid = {"id": "limit", "kind": "invariant", "expect": "x <= 1"}
    limited = verify_semantic(board, req(broken, valid, bounds={"states": 1}))
    assert limited.status == "CONFIRMED" and limited.reason == "state_limit"
    assert limited.search_extent == "partial"
    assert replay_semantic_witness(board, req(broken, valid), limited.witness)
    complete = verify_semantic(board, req(broken, valid))
    assert complete.status == "CONFIRMED" and complete.search_extent == "exhaustive"
    assert verify_semantic(board, req(valid)).search_extent == "exhaustive"
    early = verify_semantic(board, req(broken))
    assert early.reason == "all_properties_have_counterexamples"
    assert early.search_extent == "partial"


def test_search_extent_distinguishes_incompatible_input_and_undefined_execution():
    action = {"id": "move", "effects": [{"set": "x", "value": "2147483647 + 1"}]}
    board = game([action])
    invalid = req({"id": "unknown", "kind": "invariant", "expect": "missing == 1"})
    failed = verify_semantic(board, invalid)
    assert failed.status == "INCONCLUSIVE" and failed.states == 0
    assert failed.search_extent == "invalid_input"
    undefined = verify_semantic(
        board, req({"id": "limit", "kind": "invariant", "expect": True})
    )
    assert undefined.status == "INCONCLUSIVE" and undefined.states == 1
    assert undefined.search_extent == "evaluation_error"

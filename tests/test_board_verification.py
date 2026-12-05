"""Independently designed two-player token-race rules with explicit behavior contracts."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board


def race():
    return {
        "schema_version": 1,
        "id": "relay",
        "actors": ["east", "west"],
        "state": {
            "tokens": {
                "type": "int",
                "min": 0,
                "max": 3,
                "initial": 0,
                "scope": "shared",
            }
        },
        "reward": {"min": 0, "max": 5, "initial": 0},
        "contribution": {"plays": {"min": 0, "max": 0, "initial": 0}},
        "normal_actions": [],
        "actions": [
            {
                "id": "take",
                "actors": ["east"],
                "guard": "tokens < 3",
                "effects": [{"set": "tokens", "value": "tokens + 1"}],
            },
            {"id": "pause", "effects": []},
        ],
        "terminal": "tokens == 3",
    }


def model(data):
    return compile_model(yaml.safe_dump(data, sort_keys=False))


def options(mode="intent", **kwargs):
    return BoardRequest.model_validate({"mode": mode, **kwargs})


def test_permission_requires_a_move_missing_entirely():
    m = model(race())
    req = options(
        "intent",
        properties=[
            {
                "id": "required",
                "kind": "permission",
                "action": "swap",
                "actor": "west",
                "expect": True,
            }
        ],
    )
    r = verify_board(m, req)
    assert r.status == "CONFIRMED" and r.witness.moves[-1].action == "swap"
    assert replay_board_witness(m, req, r.witness)


def test_nonvacuous_typed_intent_and_state_witness():
    props = [
        {
            "id": "take_delta",
            "kind": "transition",
            "action": "take",
            "expect": "post_tokens == pre_tokens + 1",
        },
        {
            "id": "only_east",
            "kind": "permission",
            "actor": "west",
            "action": "take",
            "expect": False,
        },
        {"id": "stop_at_three", "kind": "terminal", "expect": "tokens == 3"},
    ]
    r = verify_board(model(race()), options("intent", properties=props))
    assert r.status == "PROVEN" and min(r.coverage.values()) > 0
    data = race()
    data["actions"][0]["effects"][0]["value"] = "tokens + 2"
    req = options("intent", properties=props)
    r = verify_board(model(data), req)
    assert r.status == "CONFIRMED" and r.witness.property_id == "take_delta"
    assert replay_board_witness(model(data), req, r.witness)
    missing = options(
        "intent",
        properties=[
            {"id": "unused", "kind": "invariant", "when": "tokens < 0", "expect": False}
        ],
    )
    assert verify_board(model(race()), missing).status == "INCONCLUSIVE"


def test_intent_predicate_context_validation_and_empty_witness_location():
    m = model(race())
    req = options(
        "intent",
        properties=[{"id": "stock", "kind": "invariant", "expect": "tokens == 1"}],
    )
    w = verify_board(m, req).witness
    assert w.kind == "invariant" and w.moves == [] and w.observed == {"tokens": 0}
    assert any(
        loc.path == ["state", "tokens", "initial"] and loc.line for loc in w.locations
    )
    assert replay_board_witness(m, req, w)
    for p in [
        {"id": "a", "kind": "transition", "action": "missing", "expect": True},
        {
            "id": "untyped",
            "kind": "permission",
            "action": "take",
            "when": "unknown_field",
            "expect": True,
        },
        {"id": "other", "kind": "invariant", "actor": "nobody", "expect": True},
        {
            "id": "wrong_key",
            "kind": "permission",
            "action": "take",
            "params": {"undo": True},
            "expect": False,
        },
    ]:
        bad = verify_board(m, options("intent", properties=[p]))
        assert bad.status == "INCONCLUSIVE" and bad.witness is None
    assert verify_board(m, options("intent")).status == "INCONCLUSIVE"
    assert verify_board(m, options()).status == "INCONCLUSIVE"


def test_deadline_is_enforced_in_loop_and_evaluation_failure_is_unknown(monkeypatch):
    from rulebreak.verify import board

    m = model(race())
    clock = iter([1.0] * 5 + [12.0] * 10)
    monkeypatch.setattr(board, "monotonic", lambda: next(clock))
    result = verify_board(
        m, options(properties=[{"kind": "invariant", "id": "safe", "expect": True}])
    )
    assert (result.status, result.reason) == ("INCONCLUSIVE", "timeout")
    monkeypatch.undo()
    broken = race()
    broken["actions"][1]["guard"] = "2147483647 + tokens > 0"
    c = model(broken)
    unknown = verify_board(
        c, options(properties=[{"kind": "invariant", "id": "safe", "expect": True}])
    )
    assert unknown.status == "INCONCLUSIVE" and unknown.witness is None


def test_conditional_required_scope_and_overflowing_assertion():
    m = model(race())
    cond = {
        "id": "undo",
        "kind": "permission",
        "action": "pause",
        "actor": "west",
        "when": "tokens == 2",
        "expect": False,
    }
    req = options("intent", properties=[cond])
    w = verify_board(m, req).witness
    assert [s.action for s in w.moves] == ["take", "take", "pause"]
    assert w.actor == "west" and replay_board_witness(m, req, w)
    overflow = {
        "id": "sum_ok",
        "kind": "invariant",
        "expect": "tokens + 2147483647 > 0",
    }
    assert (
        verify_board(m, options("intent", properties=[overflow])).status
        == "INCONCLUSIVE"
    )

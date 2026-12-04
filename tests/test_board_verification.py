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


def options(mode="reference", **kwargs):
    return BoardRequest.model_validate({"mode": mode, **kwargs})


def test_shortest_allowed_difference_is_replayable_and_located():
    candidate = race()
    candidate["actions"][0]["guard"] = "tokens < 2"
    compiled, reference = model(candidate), model(race())
    req = options()
    result = verify_board(compiled, req, reference=reference)
    w = result.witness
    assert result.status == "CONFIRMED"
    assert w.kind == "permission"
    assert [(m.actor, m.action) for m in w.moves] == [("east", "take")] * 3
    assert w.actual is False and w.expected is True
    assert any(
        loc.side == "candidate" and loc.path == ["actions", 0, "guard"] and loc.line
        for loc in w.locations
    )
    assert replay_board_witness(compiled, req, w, reference=reference)
    assert not replay_board_witness(
        compiled, req, w.model_copy(update={"moves": w.moves[:-1]}), reference=reference
    )


def test_reference_fixed_point_depth_limit_and_cancellation():
    m = model(race())
    assert verify_board(m, options(), reference=m).status == "PROVEN"
    assert (
        verify_board(m, options(bounds={"depth": 1}), reference=m).status
        == "BOUNDED_NO_FINDING"
    )
    assert (
        verify_board(m, options(bounds={"states": 1}), reference=m).status
        == "INCONCLUSIVE"
    )
    assert (
        verify_board(m, options(), reference=m, cancelled=lambda: True).status
        == "INCONCLUSIVE"
    )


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


def test_explicit_renaming_and_ambiguous_alignment():
    data = race()
    data["actions"][0]["id"] = "collect"
    data["actors"][0] = "left"
    data["actions"][0]["actors"] = ["left"]
    data["state"]["tally"] = data["state"].pop("tokens")
    data["actions"][0].update(
        guard="tally < 3", effects=[{"set": "tally", "value": "tally + 1"}]
    )
    data["terminal"] = "tally == 3"
    c, r = model(data), model(race())
    req = options(
        alignment={
            "actors": {"east": "left"},
            "actions": {"take": "collect"},
            "fields": {"tokens": "tally"},
        }
    )
    assert verify_board(c, req, reference=r).status == "PROVEN"
    assert verify_board(c, options(), reference=r).status == "INCONCLUSIVE"


def test_manual_finite_state_oracle_of_relay_variants():
    # Ground truth is computed from a separate integer recurrence for this test game.
    ref = model(race())
    for maximum in range(4):
        for delta in range(3):
            for end in range(4):
                for depth in range(4):
                    data = race()
                    data["actions"][0]["guard"] = f"tokens < {maximum}"
                    data["actions"][0]["effects"][0]["value"] = f"tokens + {delta}"
                    data["terminal"] = f"tokens == {end}"
                    req = options(bounds={"depth": depth})
                    current = model(data)
                    res = verify_board(current, req, reference=ref)
                    distance = None
                    for t in range(depth + 1):
                        if (t == end) != (t == 3):
                            distance = t
                            break
                        if t < depth and t < 3:
                            can = t < maximum and t + delta <= 3 and t != end
                            if not can or delta != 1:
                                distance = t + 1
                                break
                    assert (res.status == "CONFIRMED") == (distance is not None)
                    if distance is not None:
                        assert len(res.witness.moves) == distance
                        assert replay_board_witness(
                            current, req, res.witness, reference=ref
                        )


def test_extra_missing_actions_shared_and_actor_outcomes():
    reference = race()
    missing = race()
    missing["actions"] = [missing["actions"][0]]
    for candidate, base, expected, actual in (
        (reference, missing, False, True),
        (missing, reference, True, False),
    ):
        c, r = model(candidate), model(base)
        w = verify_board(c, options(), reference=r).witness
        assert w.kind == "permission" and w.moves[-1].action == "pause"
        assert (w.expected, w.actual) == (expected, actual)
        assert replay_board_witness(c, options(), w, reference=r)
    for field, effect in (
        ("state", {"set": "tokens", "value": 2}),
        ("reward", {"add_reward": 1}),
        ("contribution", {"add_contribution": "plays", "value": 1}),
    ):
        b = race()
        b["contribution"]["plays"]["max"] = 3
        cdata = race()
        cdata["contribution"]["plays"]["max"] = 3
        cdata["actions"][1]["effects"] = [effect]
        c, r = model(cdata), model(b)
        w = verify_board(c, options(), reference=r).witness
        assert w.kind == field and len(w.moves) == 1 and w.actual != w.expected
        assert replay_board_witness(c, options(), w, reference=r)


def test_parameter_reordering_and_strict_bool_int_observations():
    a = race()
    a["actions"][1]["params"] = {
        "x": {"type": "int", "min": 0, "max": 0, "initial": 0},
        "b": {"type": "bool", "initial": False},
    }
    b = race()
    c, r = model(a), model(b)
    w = verify_board(c, options(), reference=r).witness
    # The first witness may come from either alphabet. Pick a state assertion that
    # must replay a specific two-parameter move.
    a["actions"][1]["effects"] = [{"set": "tokens", "value": 2}]
    req = options(
        "intent",
        properties=[
            {
                "id": "keep",
                "kind": "transition",
                "action": "pause",
                "params": {"x": 0, "b": False},
                "expect": "post_tokens == pre_tokens",
            }
        ],
    )
    c = model(a)
    w = verify_board(c, req).witness
    assert w.moves[0].params == {"b": False, "x": 0}
    moved = w.moves[0].model_copy(update={"params": {"x": 0, "b": False}})
    assert replay_board_witness(c, req, w.model_copy(update={"moves": [moved]}))
    a = race()
    a["state"]["flag"] = {"type": "bool", "initial": True}
    b = race()
    b["state"]["flag"] = {"type": "int", "min": 0, "max": 1, "initial": 1}
    w = verify_board(model(a), options(), reference=model(b)).witness
    assert w.moves == [] and w.actual is True and type(w.expected) is int
    forged = w.model_copy(update={"expected": True})
    assert not replay_board_witness(model(a), options(), forged, reference=model(b))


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
    result = verify_board(m, options(), reference=m)
    assert (result.status, result.reason) == ("INCONCLUSIVE", "timeout")
    monkeypatch.undo()
    broken = race()
    broken["actions"][1]["guard"] = "2147483647 + tokens > 0"
    c = model(broken)
    unknown = verify_board(c, options(), reference=c)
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

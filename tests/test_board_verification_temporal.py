"""New author-designed signal/acknowledgement game. No benchmark cases or labels."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board


def signal():
    return {
        "schema_version": 1,
        "id": "signals",
        "actors": ["one", "two"],
        "state": {
            "waiting": {"type": "bool", "initial": False},
            "ack": {"type": "bool", "initial": False},
        },
        "reward": {"min": 0, "max": 1, "initial": 0},
        "contribution": {"plays": {"min": 0, "max": 1, "initial": 0}},
        "actions": [
            {"id": "signal", "effects": [{"set": "waiting", "value": True}]},
            {"id": "pass_turn", "effects": []},
            {
                "id": "acknowledge",
                "guard": "waiting",
                "effects": [{"set": "ack", "value": True}],
            },
        ],
        "normal_actions": [],
        "terminal": False,
    }


def compiled(data):
    return compile_model(yaml.safe_dump(data, sort_keys=False))


def intent(n, **extras):
    prop = {
        "id": "timely",
        "kind": "response",
        "when": "waiting",
        "action": "signal",
        "within": n,
        "expect": "ack",
        **extras,
    }
    return BoardRequest.model_validate({"mode": "intent", "properties": [prop]})


def test_pending_obligation_distinguishes_self_loops_and_repeated_triggers():
    m = compiled(signal())
    for n in (1, 2, 3):
        req = intent(n)
        r = verify_board(m, req)
        assert r.status == "CONFIRMED"
        assert len(r.witness.moves) == n + 1 and r.witness.kind == "response"
        assert (
            r.witness.observed["age"] == n
            and r.witness.observed["reason"] == "deadline"
        )
        assert replay_board_witness(m, req, r.witness)
        assert r.coverage["timely"] > 0


def test_immediate_response_and_explicit_legitimate_loop_exception():
    data = signal()
    data["actions"][0]["effects"].append({"set": "ack", "value": True})
    m = compiled(data)
    assert verify_board(m, intent(1)).status == "PROVEN"
    req = intent(2, exempt_when="waiting")
    assert (
        verify_board(compiled(signal()), req).status == "INCONCLUSIVE"
    )  # all triggers exempt


def test_terminal_failure_does_not_require_more_allowed_moves():
    data = signal()
    data["terminal"] = "waiting"
    m = compiled(data)
    req = intent(5)
    w = verify_board(m, req).witness
    assert (
        len(w.moves) == 1
        and w.observed["reason"] == "terminal"
        and w.observed["age"] == 0
    )
    assert replay_board_witness(m, req, w)


def test_temporal_horizon_never_proves_pending_duties():
    m = compiled(signal())
    req = intent(3)
    req.bounds.depth = 1
    ret = verify_board(m, req)
    assert ret.status == "BOUNDED_NO_FINDING" and ret.witness is None


def test_only_accepted_moves_age_and_different_players_do_not_discharge_each_other():
    data = signal()
    # Acknowledging for player two cannot release player one's pending response.
    data["actions"] = [
        {
            "id": "signal",
            "actors": ["one"],
            "guard": "not waiting",
            "effects": [{"set": "waiting", "value": True}],
        },
        {"id": "help", "actors": ["two"], "effects": [{"set": "ack", "value": True}]},
        {"id": "invalid", "guard": False, "effects": []},
    ]
    m = compiled(data)
    req = intent(1, actor="one")
    r = verify_board(m, req)
    assert [(v.actor, v.action) for v in r.witness.moves] == [
        ("one", "signal"),
        ("two", "help"),
    ]
    assert r.witness.actor == "one" and replay_board_witness(m, req, r.witness)
    data["actions"][1]["guard"] = False
    blocked = verify_board(compiled(data), req)
    assert (blocked.status, blocked.reason) == (
        "INCONCLUSIVE",
        "pending_without_legal_successor",
    )


def test_permitted_exception_cancels_a_previous_duty_and_allows_valid_loop():
    data = signal()
    data["actors"] = ["one"]
    data["state"]["quiet"] = {"type": "bool", "initial": False}
    data["actions"] = [
        {
            "id": "signal",
            "guard": "not waiting",
            "effects": [{"set": "waiting", "value": True}],
        },
        {
            "id": "stand_down",
            "guard": "waiting",
            "effects": [{"set": "quiet", "value": True}],
        },
        {"id": "hold", "guard": "quiet", "effects": []},
    ]
    req = intent(1, exempt_when="quiet")
    result = verify_board(compiled(data), req)
    assert result.status == "PROVEN" and result.coverage["timely"] > 0
    broken = verify_board(compiled(data), intent(1))
    assert broken.witness.observed["reason"] == "deadline"


def test_initial_trigger_multiple_properties_stale_paths_and_unknown_parameters():
    data = signal()
    m = compiled(data)
    req = BoardRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "start",
                    "kind": "response",
                    "actor": "two",
                    "within": 1,
                    "when": True,
                    "expect": "ack",
                },
                {
                    "id": "later",
                    "kind": "response",
                    "actor": "one",
                    "within": 4,
                    "action": "signal",
                    "expect": True,
                },
            ],
        }
    )
    r = verify_board(m, req)
    assert (
        r.witness.actor == "two"
        and r.witness.property_id == "start"
        and len(r.witness.moves) == 1
    )
    assert replay_board_witness(m, req, r.witness)
    assert not replay_board_witness(
        m, req, r.witness.model_copy(update={"actor": "one"})
    )
    bad = verify_board(m, intent(2, params={"count": 1}))
    assert bad.status == "INCONCLUSIVE"


def test_parameters_limit_the_trigger_and_horizon_is_not_promoted():
    data = signal()
    data["actors"] = ["one"]
    data["actions"][0]["params"] = {"request": {"type": "bool", "initial": False}}
    req = intent(2, params={"request": True})
    m = compiled(data)
    w = verify_board(m, req).witness
    first = w.moves[0]
    assert first.action == "signal" and first.params == {"request": True}
    assert replay_board_witness(m, req, w)
    req.bounds.states = 1
    assert verify_board(m, req).status == "INCONCLUSIVE"
    assert verify_board(m, intent(2), cancelled=lambda: True).reason == "cancelled"

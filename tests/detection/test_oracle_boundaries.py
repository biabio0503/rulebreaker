"""Replay rejection, graph closure and oldest-pending response checks on the product API."""

from copy import deepcopy

import pytest
import yaml
from scenarios import scenario


def position(actions, actors=("east",), terminal=False):
    model, _ = scenario("invariant")
    model.update(actors=list(actors), actions=actions, terminal=terminal)
    return yaml.safe_dump(model, sort_keys=False)


def result(client, source, props, **bounds):
    data = {
        "source": source,
        "contract": {"mode": "intent", "properties": props, "bounds": bounds},
    }
    response = client.post(
        "/api/v1/semantic/result?include_violation_step=true", json=data
    )
    response.raise_for_status()
    return response.json()


def post_replay(client, packet, witness, **changes):
    return client.post(
        "/api/v1/semantic/replay",
        json={
            **packet["input"],
            "candidate_hash": packet["analysis"]["candidate_hash"],
            "witness": witness,
            **changes,
        },
    )


@pytest.mark.parametrize("limit", [1, 2, 4])
def test_oldest_trigger_deadline_even_when_same_physical_state_recurs(lab, limit):
    client = lab[0]
    # Every accepted action has the same physical before/after state. A second
    # request starts another clock without extending the older unfinished request.
    source = position(
        [{"id": "ask", "effects": []}, {"id": "deny", "guard": False, "effects": []}]
    )
    props = [
        {
            "id": "receipt",
            "kind": "response",
            "action": "ask",
            "within": limit,
            "expect": False,
        }
    ]
    short = result(client, source, props, depth=limit)
    assert (short["analysis"]["status"], short["analysis"]["search_extent"]) == (
        "BOUNDED_NO_FINDING",
        "partial",
    )
    exact = result(client, source, props, depth=limit + 1)
    w = exact["analysis"]["witness"]
    assert [(x["actor"], x["action"]) for x in w["moves"]] == [("east", "ask")] * (
        limit + 1
    )
    assert all(
        f["before"] == f["after"] == w["initial"] and f["allowed"] for f in w["trace"]
    )
    assert (w["observed"]["reason"], w["observed"]["age"], w["observed"]["within"]) == (
        "deadline",
        limit,
        limit,
    )
    assert exact["finding_details"][0]["violation_step"] == limit + 1
    assert post_replay(client, exact, w).json() == {"matched": True}
    for broken in (
        "initial",
        "middle",
        "wrong_observation",
        "other_property",
        "wrong_mode",
    ):
        claim = deepcopy(w)
        updates = {}
        if broken == "initial":
            claim["initial"]["east"]["reward"] = 1
        elif broken == "middle":
            claim["trace"][limit // 2]["after"]["east"]["reward"] = 1
        elif broken == "wrong_observation":
            claim["observed"]["age"] = limit - 1
        elif broken == "other_property":
            claim["property_id"] = "another"
        else:
            updates["contract"] = {"mode": "rules"}
        assert post_replay(client, exact, claim, **updates).json() == {"matched": False}


def test_closed_self_loop_needs_full_successor_graph_and_distinct_absence_check(lab):
    client = lab[0]
    enter = {
        "id": "enter",
        "guard": "stage == 0",
        "effects": [{"set": "stage", "value": 1}],
    }
    loop = {"id": "hold", "guard": "stage == 1", "effects": []}
    leave = {
        "id": "leave",
        "guard": "stage == 1",
        "effects": [{"set": "stage", "value": 2}],
    }
    props = [
        {"id": "exit", "kind": "closed_cycle"},
        {"id": "reachable", "kind": "reachability", "expect": "stage == 2"},
    ]
    closed = position([enter, loop], terminal="stage == 2")
    p = result(client, closed, props)
    ws = {w["kind"]: w for w in p["analysis"]["findings"]}
    assert set(ws) == {"closed_cycle", "reachability"}
    lasso, unseen = ws["closed_cycle"], ws["reachability"]
    assert [m["action"] for m in lasso["moves"]] == ["enter", "hold"]
    assert (
        lasso["loop_start"] == 1
        and lasso["trace"][1]["before"] == lasso["trace"][1]["after"]
    )
    assert (lasso["certificate"]["members"], lasso["certificate"]["edges"]) == (1, 1)
    assert unseen["moves"] == [] and (
        unseen["certificate"]["members"],
        unseen["certificate"]["edges"],
    ) == (2, 2)
    assert (
        result(client, position([enter, loop, leave], terminal="stage == 2"), props)[
            "analysis"
        ]["status"]
        == "PROVEN"
    )
    for w in ws.values():
        assert post_replay(client, p, w).json() == {"matched": True}
        for attr in ("members", "edges", "digest"):
            tampered = deepcopy(w)
            tampered["certificate"][attr] = (
                "f" * 64 if attr == "digest" else w["certificate"][attr] + 1
            )
            assert post_replay(client, p, tampered).json() == {"matched": False}
        for bound in ({"states": 1}, {"depth": 1}, {"transitions": 1}):
            assert post_replay(
                client, p, w, contract={**p["input"]["contract"], "bounds": bound}
            ).json() == {"matched": False}
        assert (
            post_replay(client, p, w, contract={"mode": "reference"}).status_code == 422
        )


def test_pending_named_response_ends_early_only_if_not_exempt(lab):
    client = lab[0]
    push = {
        "id": "ask",
        "guard": "stage == 0",
        "effects": [{"set": "stage", "value": 1}],
    }
    finish = {
        "id": "finish",
        "guard": "stage == 1",
        "effects": [{"set": "stage", "value": 2}],
    }
    locked = {"id": "stopped", "guard": False, "effects": []}
    prop = {
        "id": "receipt",
        "kind": "response",
        "criterion": "required_action",
        "action": "ask",
        "fulfill_action": "ack",
        "within": 4,
        "expect": True,
    }
    for ending, terminal, expected in (
        (locked, False, "INCONCLUSIVE"),
        (finish, "stage == 2", "CONFIRMED"),
    ):
        ack = {"id": "ack", "guard": False, "effects": []}
        p = result(client, position([push, ending, ack], terminal=terminal), [prop])
        assert p["analysis"]["status"] == expected
        if ending == finish:
            w = p["analysis"]["witness"]
            assert (w["observed"]["age"], w["observed"]["reason"]) == (1, "terminal")
            assert not w["observed"]["matched_response_move"]
            assert (
                result(
                    client,
                    position([push, ending, ack], terminal=terminal),
                    [{**prop, "exempt_when": "stage == 2"}],
                )["analysis"]["status"]
                == "PROVEN"
            )
        else:
            assert p["analysis"]["reason"] == "pending_without_legal_successor"

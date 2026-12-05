"""HTTP validation, source attribution and a repaired game through the public API."""

import yaml
from test_board_repair import exchange


def test_rules_only_and_reviewed_repair_round_trip(legacy_lab):
    client, _ = legacy_lab
    data = {"source": yaml.safe_dump(exchange()), "mode": "rules"}
    result = client.post("/api/v1/board/analyze", json=data)
    assert result.status_code == 200
    body = result.json()
    finding = body["findings"][0]
    assert body["status"] == "CONFIRMED" and finding["kind"] == "invariant"
    assert finding["simulation"]["steps"][-1]["after"]["state"]["left"] == 3
    assert any(p["line"] for p in finding["locations"])
    patches = client.post("/api/v1/board/repair", json=data).json()
    fixed = patches["candidates"][0]["source"]
    after = client.post("/api/v1/board/analyze", json={**data, "source": fixed}).json()
    assert after["status"] == "BOUNDED_NO_FINDING" and not after["findings"]
    assert (
        client.post(
            "/api/v1/board/analyze", json={**data, "reference": fixed}
        ).status_code
        == 422
    )


def test_intent_and_unexercised_condition(legacy_lab):
    client, _ = legacy_lab
    data = {
        "source": yaml.safe_dump(exchange()),
        "mode": "intent",
        "properties": [
            {
                "kind": "transition",
                "id": "transfer",
                "action": "take",
                "expect": "post_right == pre_right + 1",
            }
        ],
    }
    checked = client.post("/api/v1/board/analyze", json=data).json()
    candidates = client.post("/api/v1/board/repair", json=data).json()["candidates"]
    assert candidates and candidates[0]["rule"] == "intent"
    fixed = {**data, "source": candidates[0]["source"]}
    assert client.post("/api/v1/board/analyze", json=fixed).json()["status"] == "PROVEN"
    assert (
        checked["status"] == "CONFIRMED" and checked["findings"][0]["expected"] is True
    )
    assert checked["findings"][0]["observed"] == {
        "pre_right": 0,
        "post_right": 0,
        "step_reason": "ALLOWED",
    }
    data["properties"][0]["when"] = False
    assert (
        client.post("/api/v1/board/analyze", json=data).json()["status"]
        == "INCONCLUSIVE"
    )


def test_witness_keeps_value_of_a_state_field_named_step_reason(lab):
    client, _ = lab
    model = exchange()
    model["state"]["step_reason"] = {"type": "bool", "initial": False}
    result = client.post(
        "/api/v1/board/analyze",
        json={
            "mode": "intent",
            "source": yaml.safe_dump(model),
            "properties": [
                {
                    "kind": "transition",
                    "id": "flag",
                    "action": "take",
                    "expect": "step_reason",
                }
            ],
        },
    ).json()
    assert result["findings"][0]["observed"]["step_reason"] is False
    assert result["findings"][0]["simulation"]["steps"][0]["reason"] == "ALLOWED"

"""The editor preview, replay and repair share the same revision and contract."""

import yaml
from test_board_repair import exchange


def test_preview_replay_repair_and_recheck(legacy_lab):
    client, _ = legacy_lab
    raw = exchange()
    del raw["invariants"]
    payload = {
        "source": yaml.safe_dump(raw),
        "contract": {
            "mode": "intent",
            "properties": [
                {
                    "id": "total",
                    "source": "Pieces move between the two hands.",
                    "kind": "resource_conservation",
                    "fields": ["left", "right"],
                }
            ],
        },
    }
    report = client.post("/api/v1/semantic/analyze", json=payload).json()
    assert report["status"] == "CONFIRMED"
    w = report["witness"]
    assert w["basis"] == "intent" and w["actual"] == 3 and w["expected"] == 4
    replay = {**payload, "candidate_hash": report["candidate_hash"], "witness": w}
    assert client.post("/api/v1/semantic/replay", json=replay).json()["matched"]
    w["expected"] = 0
    assert not client.post("/api/v1/semantic/replay", json=replay).json()["matched"]
    replay["candidate_hash"] = "0" * 64
    assert client.post("/api/v1/semantic/replay", json=replay).status_code == 409
    repair = client.post("/api/v1/semantic/repair", json=payload).json()
    assert repair["status"] == "NEEDS_PROTECTION_EVIDENCE"
    assert repair["candidates"][0]["original_steps"] == 0
    payload["source"] = repair["candidates"][0]["source"]
    assert (
        client.post("/api/v1/semantic/analyze", json=payload).json()["status"]
        == "PROVEN"
    )


def test_evidence_is_confined_to_its_input_mode(lab):
    client, _ = lab
    source = yaml.safe_dump(exchange())
    for contract, reference in [
        ({"mode": "rules"}, source),
        (
            {
                "mode": "rules",
                "properties": [{"id": "x", "kind": "terminal", "expect": True}],
            },
            None,
        ),
        ({"mode": "reference"}, None),
    ]:
        r = client.post(
            "/api/v1/semantic/analyze",
            json={"source": source, "reference": reference, "contract": contract},
        )
        assert r.status_code == 422


def test_form_roundtrip_retains_explicit_true_obligation(lab):
    client, _ = lab
    raw = exchange()
    raw["obligations"] = [
        {
            "id": "ready",
            "kind": "permission",
            "action": "take",
            "when": "left > 0",
            "expect": True,
        }
    ]
    original = client.post(
        "/api/v1/validate", json={"source": yaml.safe_dump(raw)}
    ).json()
    rendered = client.post("/api/v1/render-model", json={"ast": original["ast"]})
    assert rendered.status_code == 200
    assert yaml.safe_load(rendered.json()["source"])["obligations"][0]["expect"] is True
    assert rendered.json()["sha256"] == original["sha256"]


def test_compact_replay_verifies_large_trace_and_rejects_changed_receipt(lab):
    import json

    from rulebreak.api.security import MAX_BODY

    client, _ = lab
    raw = exchange()
    raw["actors"] = ["one", "two", "three", "four"]
    raw["state"] = {
        "tick": {"type": "int", "scope": "shared", "min": 0, "max": 140, "initial": 0},
        **{
            f"individual_player_condition_card_{i}": {"type": "bool", "initial": False}
            for i in range(58)
        },
    }
    raw["actions"] = [
        {
            "id": "advance",
            "guard": "tick < 140",
            "effects": [{"set": "tick", "value": "tick + 1"}],
        }
    ]
    raw.update(terminal=False, normal_actions=["advance"], invariants=["tick < 140"])
    data = {
        "source": yaml.safe_dump(raw),
        "contract": {
            "mode": "rules",
            "bounds": {"depth": 145, "states": 300, "seconds": 5},
        },
    }
    result = client.post("/api/v1/semantic/analyze", json=data).json()
    witness = result["witness"]
    assert len(json.dumps(witness).encode()) > MAX_BODY
    receipt = {
        "sha256": result["evidence_hashes"][0],
        "moves": witness["moves"],
        "kind": witness["kind"],
        "actor": witness["actor"],
        "property_id": witness["property_id"],
    }
    compact = {**data, "candidate_hash": result["candidate_hash"], "receipt": receipt}
    assert len(json.dumps(compact).encode()) < 50000
    assert client.post("/api/v1/semantic/replay", json=compact).json() == {
        "matched": True
    }
    receipt["moves"] = receipt["moves"][:-1]
    assert client.post("/api/v1/semantic/replay", json=compact).json() == {
        "matched": False
    }


def test_separate_intent_yaml_file_compiles_without_changing_model(lab):
    client, _ = lab
    body = {
        "source": yaml.safe_dump(exchange()),
        "intent_source": "properties:\n  - id: stock\n    kind: invariant\n    expect: left >= 0\n",
    }

    def load():
        return client.post("/api/v1/semantic/intent-file", json=body)

    result = load()
    assert result.status_code == 200
    assert result.json()["properties"][0]["expect"] == "left >= 0"
    body["intent_source"] = body["intent_source"].replace("left", "missing")
    error = load()
    assert error.status_code == 400
    assert error.json()["path"] == ["properties", 0, "expect"]
    assert error.json()["details"]["line"] == 4


def test_report_distinguishes_unconfirmed_impact_and_explains_failed_repairs(
    legacy_lab,
):
    client, _ = legacy_lab
    rows = exchange()
    rows.pop("invariants", None)
    source = yaml.safe_dump(rows)
    desired = {
        "id": "balance",
        "kind": "resource_conservation",
        "fields": ["left", "right"],
    }
    body = {"source": source, "contract": {"mode": "intent", "properties": [desired]}}
    r = client.post("/api/v1/semantic/analyze", json=body).json()
    assert r["impacts"] == [
        {"severity": "medium", "reason": "observable_rule_violation"}
    ]
    body["contract"]["properties"][0]["basis"] = "inferred"
    review = client.post("/api/v1/semantic/analyze", json=body).json()
    assert review["impacts"] == [
        {"severity": "unrated", "reason": "intent_not_confirmed"}
    ]
    body["contract"]["properties"] = [
        {"id": "unachievable", "kind": "invariant", "expect": False}
    ]
    repair = client.post("/api/v1/semantic/repair", json=body).json()
    assert repair["candidates"] == []
    assert repair["rejections"]

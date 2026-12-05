"""Exercise the on-demand investigation with the original published witness bytes."""

from test_parallel_contract import fixture


def test_cause_analysis_validates_model_and_replays_archived_witness(lab):
    client, _ = lab
    archived = fixture("defect")
    report = archived["analysis"]
    witness = report["findings"][0]
    payload = {
        **archived["input"],
        "candidate_hash": report["candidate_hash"],
        "witness": witness,
    }
    endpoint = "/api/v1/semantic/causes"
    response = client.post(endpoint, json=payload)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["direct_move"]["action"] == witness["moves"][-1]["action"]
    assert result["scope"] and result["protected_checked"] == 0
    stale = client.post(endpoint, json={**payload, "candidate_hash": "0" * 64})
    assert stale.status_code == 409 and stale.json()["code"] == "STALE_WITNESS"
    forged = {**witness, "expected": "invented-expected-value"}
    invalid = client.post(endpoint, json={**payload, "witness": forged})
    assert invalid.status_code == 422 and invalid.json()["code"] == "INVALID_WITNESS"


def test_pre_inference_v2_source_ranking_replays_with_exact_receipt_and_witness(lab):
    client, _ = lab
    data = fixture("normal")["input"]
    data["source"] = (
        data["source"]
        .replace(
            "reward:",
            "  paired: {type: int, min: 0, max: 2, initial: 0, scope: shared}\nreward:",
        )
        .replace("invariants:", "  - set: paired\n    value: paired\ninvariants:")
        .replace("n <= 1", "n == paired")
    )
    live = client.post("/api/v1/semantic/analyze", json=data)
    live.raise_for_status()
    report = live.json()
    current = report["findings"][0]
    archived = {
        **current,
        "causes": [
            {
                "side": "candidate",
                "path": ["actions", 0, "effects", 0, "value"],
                "line": 29,
                "column": 12,
            }
        ],
    }
    assert current["causes"] != archived["causes"]
    # Captured on the original v2 implementation at 66bf2c8.
    receipt = {k: archived[k] for k in ("kind", "property_id", "actor", "moves")}
    receipt["sha256"] = (
        "23f38fbde7cbfd3714e6265fffac54bb9b0f7e241c6d4ece14b17179e16fdf6c"
    )
    replay = {**data, "candidate_hash": report["candidate_hash"]}
    for envelope, matches in (
        ({"witness": archived}, True),
        ({"receipt": receipt}, True),
        ({"receipt": {**receipt, "sha256": "0" * 64}}, False),
        ({"witness": {**archived, "causes": []}}, False),
    ):
        response = client.post("/api/v1/semantic/replay", json={**replay, **envelope})
        assert response.status_code == 200 and response.json() == {"matched": matches}

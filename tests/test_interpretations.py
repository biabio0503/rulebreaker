"""Independent comparison acceptance for malformed, single and incompatible models."""

from pathlib import Path

from fastapi.testclient import TestClient
from rulebreak.api.main import create_legacy_app


def test_incomparable_inputs_and_rejected_action(tmp_path: Path) -> None:
    api = "/api/v1"
    with TestClient(
        create_legacy_app(tmp_path / "db.sqlite3"), base_url="http://127.0.0.1:8000"
    ) as c:
        text = "출석할 때마다 10점, 첫 출석에 보너스 20점"
        a, b = c.post(api + "/draft", json={"text": text}).json()["candidates"]
        for left, right, moves in [
            (a["source"], a["source"], a["example_actions"]),
            ("broken YAML", b["source"], b["example_actions"]),
            (a["source"], b["source"], []),
            (a["source"], b["source"], [{"actor": "member", "action": "unmapped"}]),
            (a["source"], b["source"], [{"actor": "unknown", "action": "join"}]),
            (
                a["source"],
                b["source"],
                [{"actor": "member", "action": "join", "params": {"unexpected": 0}}],
            ),
        ]:
            response = c.post(
                api + "/interpretations/compare",
                json={"left": left, "right": right, "moves": moves},
            )
            assert response.status_code == 200
            result = response.json()
            assert not result["comparable"] and result["reason"]
            assert result["left"] is None and result["right"] is None
        # The variants differ semantically while their identical rejected attempt is observable as equal.
        m = [{"actor": "member", "action": "attend"}]
        comparison = c.post(
            api + "/interpretations/compare",
            json={"left": a["source"], "right": b["source"], "moves": m},
        ).json()
        assert comparison["comparable"] and comparison["first_divergence"] is None
        assert (
            not comparison["left"]["steps"][0]["allowed"]
            and c.get(api + "/projects").json() == []
        )

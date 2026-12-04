"""Independent checks of supported templates and explicit review semantics."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from rulebreak.api.main import create_legacy_app
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move

AMBIGUOUS = "출석할 때마다 10점, 첫 출석에 보너스 20점"


@pytest.fixture()
def c(tmp_path: Path):
    with TestClient(
        create_legacy_app(tmp_path / "data.sqlite3"), base_url="http://127.0.0.1:8000"
    ) as client:
        yield client


@pytest.mark.parametrize(
    ("text", "actions", "reward"),
    [
        ("출석할 때마다 7점", ["attend", "attend"], 14),
        (
            "Award 9 points per attendance, plus 13 points for the first attendance in each membership.",
            ["join", "attend", "leave", "join", "attend"],
            44,
        ),
        ("퀘스트를 처음 완료하면 21점", ["complete", "complete"], 21),
        ("Award 8 points per volunteer session.", ["volunteer", "volunteer"], 16),
        ("처음 2회 봉사에 회당 6점", ["volunteer", "volunteer", "volunteer"], 12),
    ],
)
def test_supported_templates(
    c: TestClient, text: str, actions: list[str], reward: int
) -> None:
    draft = c.post("/api/v1/draft", json={"text": text}).json()
    assert draft["text"] == text and draft["requires_confirmation"]
    assert draft["provider"] == "template" and len(draft["candidates"]) == 1
    candidate = draft["candidates"][0]
    compiled = compile_model(candidate["source"])
    assert candidate["sha256"] == compiled.digest
    for span in candidate["mapping"]:
        assert text[span["start"] : span["end"]] and span["field"]
    assert c.get("/api/v1/projects").json() == []
    engine = Engine(compiled)
    trace = engine.replay([Move("member", action) for action in actions])
    assert engine.snapshot(trace.final, "member")["reward"] == reward


def test_ambiguity_and_manual_fallback(c: TestClient) -> None:
    draft = c.post("/api/v1/draft", json={"text": AMBIGUOUS}).json()
    assert (
        len(draft["candidates"]) == 2
        and draft["questions"]
        and draft["requires_confirmation"]
    )
    a, b = draft["candidates"]
    assert a["sha256"] != b["sha256"] and a["example_actions"] == b["example_actions"]
    for moves, first, rewards in [
        (a["example_actions"][:2], None, [30, 30]),
        (a["example_actions"], 5, [60, 40]),
    ]:
        response = c.post(
            "/api/v1/interpretations/compare",
            json={"left": a["source"], "right": b["source"], "moves": moves},
        ).json()
        assert response["comparable"] and response["first_divergence"] == first
        assert [
            response[side]["final"]["member"]["reward"] for side in ("left", "right")
        ] == rewards
    for text in [
        "규칙이 없는 문장",
        "출석할 때마다 10점 그리고 임원은 200점",
        "Award -1 points per attendance.",
    ]:
        manual = c.post("/api/v1/draft", json={"text": text}).json()
        assert (
            manual["text"] == text and manual["candidates"] == [] and manual["message"]
        )
    assert c.get("/api/v1/projects").json() == []

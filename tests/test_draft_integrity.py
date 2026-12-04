"""Public draft endpoint checks for reward permissions and source attribution."""

from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_legacy_app
from rulebreak.drafts import local
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    with TestClient(
        create_legacy_app(tmp_path / "drafts.db"), base_url="http://127.0.0.1:8000"
    ) as app:
        yield app


def draft(client: TestClient, text: str, *, provider: str = "template") -> dict:
    response = client.post(
        "/api/v1/draft",
        json={
            "text": text,
            "provider": provider,
            "allow_local_model": provider == "ollama",
        },
    )
    assert response.status_code == 200
    result = response.json()
    assert result["text"] == text and result["requires_confirmation"]
    return result


@pytest.mark.parametrize(
    ("source", "qualifier", "points"),
    [
        ("  Award 37 points for the FIRST quest completion. ", "FIRST", 37),
        (" 퀘스트를 처음 완료하면 43점 ", "처음", 43),
    ],
)
def test_first_qualifies_the_reward_and_preserves_subsequent_completions(
    client: TestClient, source: str, qualifier: str, points: int
) -> None:
    result = draft(client, source)
    (candidate,) = result["candidates"]
    engine = Engine(compile_model(candidate["source"]))
    trace = engine.replay([Move("member", "complete")] * 3)
    assert [step.allowed for step in trace.steps] == [True, True, True]
    assert [
        engine.snapshot(step.after, "member")["reward"] for step in trace.steps
    ] == [points] * 3
    assert engine.snapshot(trace.final, "member")["contribution"] == {"quests": 3}
    mapped = {source[m["start"] : m["end"]]: m["field"] for m in candidate["mapping"]}
    assert mapped[qualifier] == "actions[0].effects[0].if"
    assert mapped[str(points)] == "actions[0].effects[0].add_reward"


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> list[dict]:
    # A real schema-valid DSL returned by the local protocol is insufficient
    # evidence that a provider preserved even the reward amount in a sentence.
    model = yaml.safe_load(
        draft(client, "Give 19 points per attendance.")["candidates"][0]["source"]
    )
    calls = []

    async def generate(host: str, port: int, name: str, body: dict) -> dict:
        calls.append(body)
        return model

    monkeypatch.setattr(local, "generate", generate)
    monkeypatch.setenv("RULEBREAK_OLLAMA_MODEL", "local-fixture")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    return calls


@pytest.mark.parametrize(
    "source",
    [
        "Give 19 points per attendance unless the lantern is unlit.",
        "예비 심판 승인 후에만 출석할 때마다 19점.",
        "Give 19 points per attendance. End the game after the bell rings.",
    ],
)
def test_partial_reward_fragment_is_not_a_rule_in_either_provider(
    client: TestClient, provider: list[dict], source: str
) -> None:
    for name in ("template", "ollama"):
        result = draft(client, source, provider=name)
        assert result["candidates"] == []
        assert result["mappings"] == []
        assert result["message"]
    assert provider == []


def test_local_provider_cannot_claim_an_untransmitted_qualifier_or_amount(
    client: TestClient, provider: list[dict]
) -> None:
    different = draft(client, "Give 83 points per attendance.", provider="ollama")
    assert different["candidates"] == [] and different["mappings"] == []
    matching = " Give 19 points per attendance. "
    same = draft(client, matching, provider="ollama")
    (candidate,) = same["candidates"]
    assert same["mappings"] == candidate["mapping"]
    assert [
        (matching[m["start"] : m["end"]], m["field"]) for m in same["mappings"]
    ] == [("19", "actions[0].effects[0].add_reward")]
    # An unparsed designer note is only a hypothesis: its source text is never
    # evidence for any provider-generated field.
    note = "💡 Lantern ledger: volunteer activity; pencil in 27 points."
    unparsed = draft(client, note, provider="ollama")
    (hypothesis,) = unparsed["candidates"]
    assert hypothesis["mapping"] == [] and unparsed["mappings"] == []
    assert unparsed["questions"] and "검증" in unparsed["message"]
    assert len(provider) == 3
    assert all("Lantern" not in request["prompt"] for request in provider)
    assert client.get("/api/v1/projects").json() == []


def test_ambiguous_first_scope_is_never_silently_chosen_by_a_provider(
    client: TestClient, provider: list[dict]
) -> None:
    source = "Give 19 points per attendance, plus 31 points for the first attendance."
    assert len(draft(client, source)["candidates"]) == 2
    result = draft(client, source, provider="ollama")
    assert result["questions"] and not result["candidates"]
    assert not result["mappings"] and not provider

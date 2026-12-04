"""Board LLM input contracts, grounding, and behavioral validation via the public API."""

from copy import deepcopy

import pytest
from rulebreak.drafts import local
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move

TEXT = "A basin contains six glass marbles. On a turn remove exactly two of them. Play ends when the basin is empty."
READING = {
    "status": "ready",
    "actors": ["p1"],
    "state": [
        {"name": "stock", "kind": "int", "initial": 6, "low": 0, "high": 6, "cite": [1]}
    ],
    "actions": [
        {
            "name": "withdraw",
            "guard": "stock >= 2",
            "cite": [2],
            "updates": [{"target": "stock", "value": "stock - 2"}],
        }
    ],
    "terminal": {"expr": "stock == 0", "cite": [3]},
    "observations": [
        {
            "moves": [{"action": "withdraw", "actor": "p1"}],
            "field": "stock",
            "value": 4,
            "allowed": True,
        }
    ],
}


@pytest.fixture
def board_model(legacy_lab, monkeypatch):
    client, _ = legacy_lab
    monkeypatch.setenv("RULEBREAK_OLLAMA_MODEL", "local-test")
    calls = []

    async def generate(_host, _port, _tag, body):
        calls.append(body)
        return deepcopy(board_model.output)

    board_model.output = READING
    monkeypatch.setattr(local, "generate", generate)
    return client, calls


def test_auto_consent_routes_board_ir_through_grounded_compiler(board_model):
    client, calls = board_model

    def draft(**kwargs):
        return client.post(
            "/api/v1/draft", json={"text": TEXT, "provider": "auto", **kwargs}
        ).json()

    assert not draft()["candidates"] and not calls
    result = draft(allow_local_model=True)
    assert result["route"] == "ollama-board" and result["decision"] == "CANDIDATE"
    assert result["model"] == "local-test" and result["semantic_checks"] >= 1
    assert isinstance(calls[0]["format"], dict)
    c = result["candidates"][0]
    assert len({TEXT[m["start"] : m["end"]] for m in c["mapping"]}) == 3
    e = Engine(compile_model(c["source"]))
    trace = e.replay([Move("p1", "withdraw")] * 4)
    assert [s.allowed for s in trace.steps] == [True, True, True, False]
    assert e.terminal(trace.final, "p1")
    controls = client.post(
        "/api/v1/draft",
        json={
            "text": "Give 3 points per attendance.",
            "provider": "auto",
            "allow_local_model": True,
        },
    ).json()
    assert controls["route"] == "template" and len(calls) == 1


@pytest.mark.parametrize(
    "mutation",
    [
        "unsupported",
        "missing_source",
        "foreign_citation",
        "invented_amount",
        "failed_replay",
        "invalid_target",
        "missing_observations",
        "unknown_key",
    ],
)
def test_malformed_or_ungrounded_model_cannot_be_applied(board_model, mutation):
    client, _ = board_model
    out = deepcopy(READING)
    if mutation == "unsupported":
        out = {"status": "unsupported", "message": "This position has a hidden deck."}
    elif mutation == "missing_source":
        del out["terminal"]
    elif mutation == "foreign_citation":
        out["actions"][0]["cite"] = [9]
    elif mutation == "invented_amount":
        out["actions"][0]["updates"][0]["value"] = "stock - 9"
    elif mutation == "failed_replay":
        out["observations"][0]["value"] = 6
    elif mutation == "invalid_target":
        out["actions"][0]["updates"][0]["target"] = "bonus"
    elif mutation == "missing_observations":
        out.pop("observations")
    elif mutation == "unknown_key":
        out["eval"] = True
    board_model_fixture = globals()["board_model"]
    board_model_fixture.output = out
    result = client.post(
        "/api/v1/draft",
        json={"text": TEXT, "provider": "ollama", "allow_local_model": True},
    ).json()
    assert not result["candidates"]
    assert result["decision"] == (
        "UNSUPPORTED" if mutation == "unsupported" else "INVALID_OUTPUT"
    )


def test_model_clarification_has_no_executable_model(board_model):
    client, _ = board_model
    globals()["board_model"].output = {
        "status": "clarify",
        "question": "How many marbles are initially in the basin?",
    }
    result = client.post(
        "/api/v1/draft",
        json={"text": TEXT, "provider": "ollama", "allow_local_model": True},
    ).json()
    assert (
        result["decision"] == "CLARIFY"
        and result["questions"]
        and not result["candidates"]
    )

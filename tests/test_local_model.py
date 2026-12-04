"""Provider consent, wire limits, fail-closed behavior and input minimization."""

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_legacy_app
from rulebreak.drafts import local

URL = "http://127.0.0.1:8000"
TEXT = "출석 활동 PRIVATE_TEST_MARKER 에 13점 지급"
MODEL = yaml.safe_load(
    (Path(__file__).parents[1] / "examples/club-attendance/model.yaml").read_text()
)
LOCAL_INFO = {
    "details": {"format": "gguf"},
    "model_info": {"general.architecture": "llama"},
}


def response(model: object = MODEL) -> httpx.Response:
    return httpx.Response(200, json={"done": True, "response": json.dumps(model)})


def test_no_contact_without_safe_local_consent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def forbidden(*args: Any) -> None:
        pytest.fail("unexpected provider connection")

    monkeypatch.setattr(local, "client_for", forbidden)
    with TestClient(create_legacy_app(tmp_path / "db"), base_url=URL) as c:
        for data, base, model in [
            ({"text": TEXT}, "http://127.0.0.1:11434", "local"),
            ({"text": TEXT, "provider": "ollama"}, "http://127.0.0.1:11434", "local"),
            (
                {"text": TEXT, "provider": "ollama", "allow_local_model": True},
                "http://untrusted.invalid",
                "local",
            ),
            (
                {"text": TEXT, "provider": "ollama", "allow_local_model": True},
                "http://127.0.0.1:11434",
                "",
            ),
            (
                {"text": TEXT, "provider": "ollama", "allow_local_model": True},
                "http://127.0.0.1:11434",
                "remote:cloud",
            ),
        ]:
            monkeypatch.setenv("OLLAMA_BASE_URL", base)
            monkeypatch.setenv("RULEBREAK_OLLAMA_MODEL", model)
            result = c.post("/api/v1/draft", json=data).json()
            assert (
                result["text"] == TEXT
                and not result["candidates"]
                and result["requires_confirmation"]
            )
        assert c.get("/api/v1/projects").json() == []


@pytest.mark.parametrize(
    ("answer", "ok"),
    [
        (response(), True),
        (response({"bad": "model"}), False),
        (response([]), False),
        (httpx.Response(302, headers={"Location": "https://untrusted.invalid"}), False),
        (
            httpx.Response(200, content=b"{}", headers={"Content-Length": "70000000"}),
            False,
        ),
        (httpx.Response(200, content=b"not JSON"), False),
        (
            httpx.Response(
                200,
                content=b"a" * (local.MAX_BODY + 1),
                headers={"Content-Length": "1"},
            ),
            False,
        ),
    ],
)
def test_local_input_minimization_and_bad_replies(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, answer: httpx.Response, ok: bool
) -> None:
    sent = []

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "127.0.0.1" and request.url.port == 11434
        sent.append((request.url.path, request.content))
        if request.url.path == "/api/show":
            return httpx.Response(200, json=LOCAL_INFO)
        return answer

    monkeypatch.setattr(
        local,
        "client_for",
        lambda url: httpx.AsyncClient(
            base_url=url, transport=httpx.MockTransport(handle)
        ),
    )
    monkeypatch.setenv("RULEBREAK_OLLAMA_MODEL", "example:latest")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    with TestClient(create_legacy_app(tmp_path / "db"), base_url=URL) as c:
        result = c.post(
            "/api/v1/draft",
            json={"text": TEXT, "provider": "ollama", "allow_local_model": True},
        ).json()
        assert (
            result["text"] == TEXT
            and result["requires_confirmation"]
            and bool(result["candidates"]) == ok
        )
        assert [path for path, _ in sent] == ["/api/show", "/api/generate"]
        assert b"PRIVATE_TEST_MARKER" not in b"".join(body for _, body in sent)
        prompt = json.loads(sent[-1][1])["prompt"]
        assert "attendance" in prompt and "13" in prompt and TEXT not in prompt
        assert c.get("/api/v1/projects").json() == []


def test_timeout_or_missing_service(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("RULEBREAK_OLLAMA_MODEL", "example:latest")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setattr(local, "TIMEOUT", 0.02)

    async def stalled(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(1)
        return response()

    async def absent(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("unavailable")

    with TestClient(create_legacy_app(tmp_path / "db"), base_url=URL) as c:
        for handler in (stalled, absent):
            monkeypatch.setattr(
                local,
                "client_for",
                lambda url, h=handler: httpx.AsyncClient(
                    base_url=url, transport=httpx.MockTransport(h)
                ),
            )
            result = c.post(
                "/api/v1/draft",
                json={"text": TEXT, "provider": "ollama", "allow_local_model": True},
            ).json()
            assert (
                not result["candidates"]
                and result["message"]
                and result["text"] == TEXT
            )


@pytest.mark.parametrize(
    "info",
    [
        {},
        {
            "remote_model": "remote",
            "remote_host": "https://untrusted.invalid",
            **LOCAL_INFO,
        },
    ],
)
def test_remote_alias_never_receives_generation_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, info: dict
) -> None:
    paths = []

    def handle(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        assert TEXT not in request.content.decode()
        return httpx.Response(200, json=info)

    monkeypatch.setattr(
        local,
        "client_for",
        lambda url: httpx.AsyncClient(
            base_url=url, transport=httpx.MockTransport(handle)
        ),
    )
    monkeypatch.setenv("RULEBREAK_OLLAMA_MODEL", "ordinary-name")
    with TestClient(create_legacy_app(tmp_path / "db"), base_url=URL) as c:
        result = c.post(
            "/api/v1/draft",
            json={"text": TEXT, "provider": "ollama", "allow_local_model": True},
        ).json()
        assert paths == ["/api/show"] and not result["candidates"]

"""Opt-in Ollama suggestions over a bounded literal-loopback HTTP connection."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import re
from threading import BoundedSemaphore
from typing import Any
from urllib.parse import urlsplit

import httpx

from rulebreak.dsl.schema import Model

from .templates import Draft, Mapping, candidate, manual

MAX_BODY = 256 * 1024
TIMEOUT = 30.0
SLOTS = BoundedSemaphore(1)
TOPICS = {
    "attendance": r"출석|attendance",
    "membership": r"가입|membership",
    "lifetime": r"평생|lifetime",
    "first": r"첫|최초|처음|first",
    "quest": r"퀘스트|quest",
    "volunteer": r"봉사|volunteer",
    "bonus": r"보너스|bonus",
}


def endpoint(url: str) -> tuple[str, int]:
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("local endpoint required")
    host = "127.0.0.1" if parsed.hostname == "localhost" else parsed.hostname
    if host is None or "%" in host or not ipaddress.ip_address(host).is_loopback:
        raise ValueError("literal loopback required")
    return host, parsed.port or 11434


def client_for(url: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=url,
        trust_env=False,
        follow_redirects=False,
        timeout=TIMEOUT,
        headers={"Accept-Encoding": "identity"},
    )


async def bounded_json(
    client: httpx.AsyncClient, path: str, data: dict[str, Any]
) -> dict[str, Any]:
    async with client.stream("POST", path, json=data) as response:
        if (
            response.status_code != 200
            or response.headers.get("content-encoding", "identity").lower()
            != "identity"
        ):
            raise ValueError("unsupported provider response")
        size = response.headers.get("content-length")
        if size is not None and (
            len(size) > 8 or not size.isdecimal() or int(size) > MAX_BODY
        ):
            raise ValueError("response too large")
        body = bytearray()
        async for piece in response.aiter_bytes(chunk_size=16384):
            if len(body) + len(piece) > MAX_BODY:
                raise ValueError("response too large")
            body.extend(piece)
        result = json.loads(body)
        if not isinstance(result, dict):
            raise TypeError("expected JSON object")
        return result


async def generate(
    host: str, port: int, model: str, request: dict[str, Any]
) -> dict[str, Any]:
    authority = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
    async with asyncio.timeout(TIMEOUT), client_for("http://" + authority) as client:
        info = await bounded_json(
            client, "/api/show", {"model": model, "verbose": False}
        )
        details = info.get("details")
        if (
            info.get("remote_host")
            or info.get("remote_model")
            or not isinstance(details, dict)
            or not details.get("format")
            or not info.get("model_info")
        ):
            raise ValueError("cannot attest local model metadata")
        envelope = await bounded_json(client, "/api/generate", request)
        if (
            envelope.get("remote_host")
            or envelope.get("remote_model")
            or envelope.get("done") is not True
            or not isinstance(envelope.get("response"), str)
        ):
            raise ValueError("incomplete local model response")
        result = json.loads(envelope["response"])
        if not isinstance(result, dict):
            raise TypeError("expected DSL object")
        return result


async def suggest(text: str, consent: bool) -> Draft:
    if not consent:
        return manual("로컬 모델 사용 동의가 필요합니다.")
    model = os.getenv("RULEBREAK_OLLAMA_MODEL", "")
    if not re.fullmatch(r"[A-Za-z0-9._:/-]{1,96}", model) or "cloud" in model.lower():
        return manual("서버에서 설치된 로컬 RULEBREAK_OLLAMA_MODEL을 지정하세요.")
    try:
        host, port = endpoint(os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    except ValueError:
        return manual("Ollama 주소를 로컬 루프백 HTTP 주소로 설정하세요.")
    topics = [
        tag
        for tag, pattern in TOPICS.items()
        if re.search(pattern, text, re.IGNORECASE)
    ]
    amounts = [
        int(m[1])
        for m in re.finditer(
            r"(?<![\w-])([0-9]{1,4})\s*(?:점|points?\b)", text, re.IGNORECASE
        )
    ]
    if not topics or not amounts or len(amounts) > 12:
        return manual("인식할 수 있는 활동과 지급 점수를 입력하세요.")
    # Only enumerated features are sent. Free text and arbitrary user words stay in the IDE.
    features = json.dumps({"topics": topics, "point_amounts": amounts})
    body = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "num_predict": 1600},
        "prompt": "Propose a finite reward rule as a single JSON object matching this schema. "
        "Keep actor member, ledger and guards explicit. Only use these domain features: "
        + features
        + "\nSchema: "
        + json.dumps(Model.model_json_schema(by_alias=True)),
    }
    if not SLOTS.acquire(blocking=False):
        return manual("로컬 모델이 다른 요청을 처리 중입니다.")
    try:
        proposed = await generate(host, port, model, body)
        parsed = Model.model_validate(proposed)
        item = candidate(
            "local",
            "로컬 모델 제안",
            parsed.model_dump(by_alias=True, exclude_none=True),
            [Mapping(0, len(text), "model")],
            [],
        )
        return Draft(
            [item],
            ["인식한 활동과 점수가 원래 의도에 맞는지 확인하세요."],
            "로컬 모델에 활동 분류와 점수만 전달했습니다. 전체 모델을 검토한 뒤 선택하세요.",
        )
    except (
        OSError,
        TimeoutError,
        ValueError,
        TypeError,
        RecursionError,
        httpx.HTTPError,
    ):
        return manual("로컬 모델에 연결할 수 없거나 유효한 규칙을 받지 못했습니다.")
    finally:
        SLOTS.release()

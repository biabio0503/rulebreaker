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

from . import structured_board
from .templates import Draft, candidate, contains_reward_clause, draft_text, manual

MAX_BODY = 256 * 1024
TIMEOUT = 30.0
BOARD_TIMEOUT = 120.0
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
    client: httpx.AsyncClient,
    path: str,
    data: dict[str, Any],
    *,
    timeout: float | None = None,
) -> dict[str, Any]:
    async with client.stream(
        "POST", path, json=data, timeout=timeout or TIMEOUT
    ) as response:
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
    timeout = BOARD_TIMEOUT if isinstance(request.get("format"), dict) else TIMEOUT
    async with asyncio.timeout(timeout), client_for("http://" + authority) as client:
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
        if isinstance(request.get("format"), dict) and "thinking" in info.get(
            "capabilities", []
        ):
            request = {**request, "think": False}
        envelope = await bounded_json(client, "/api/generate", request, timeout=timeout)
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


async def board_suggestion(host: str, port: int, model: str, text: str) -> Draft:
    if not SLOTS.acquire(blocking=False):
        return Draft(
            [],
            [],
            "로컬 모델이 다른 요청을 처리 중입니다.",
            decision="LIMIT",
            model=model,
        )
    try:
        body = structured_board.request(text, model)
        try:
            proposed = await generate(host, port, model, body)
        except (OSError, TimeoutError, httpx.HTTPError):
            return Draft(
                [],
                [],
                "로컬 모델이 응답하지 않았습니다. 서버와 모델 설치를 확인하세요.",
                decision="UNAVAILABLE",
                model=model,
            )
        return structured_board.translate(text, proposed, model)
    except (ValueError, TypeError, RecursionError) as exc:
        # ValidationError may include raw generated contents. Return only fixed
        # application diagnostics, never provider or validation stack details.
        message = (
            str(exc)
            if type(exc) is ValueError and str(exc).endswith("습니다.")
            else "구조화 응답의 스키마·출처·실행 검증에 실패했습니다."
        )
        return Draft([], [], message, decision="INVALID_OUTPUT", model=model)
    finally:
        SLOTS.release()


def reward_topics(text: str) -> list[str]:
    return [
        tag
        for tag, pattern in TOPICS.items()
        if re.search(pattern, text, re.IGNORECASE)
    ]


def is_reward_note(text: str) -> bool:
    return bool(
        set(reward_topics(text)) & {"attendance", "volunteer", "quest", "membership"}
    )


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
    if not is_reward_note(text):
        return await board_suggestion(host, port, model, text)
    topics = reward_topics(text)
    amounts = [
        int(m[1])
        for m in re.finditer(
            r"(?<![\w-])([0-9]{1,4})\s*(?:점|points?\b)", text, re.IGNORECASE
        )
    ]
    if not topics or not amounts or len(amounts) > 12:
        return manual("인식할 수 있는 활동과 지급 점수를 입력하세요.")
    interpreted = draft_text(text)
    if interpreted.questions:
        return Draft(
            [],
            interpreted.questions,
            "규칙의 적용 범위를 먼저 확인하세요. 내장 해석을 선택하면 후보를 비교할 수 있습니다.",
        )
    if not interpreted.candidates and contains_reward_clause(text):
        # A known clause plus additional words may reverse its permission or reward.
        # Those extra words would be absent from the feature-only provider request.
        return interpreted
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
            "원문 의미 미검증 · 로컬 모델 제안",
            parsed.model_dump(by_alias=True, exclude_none=True),
            [],
            [],
        )
        if interpreted.candidates:
            verified = next(
                (
                    expected
                    for expected in interpreted.candidates
                    if expected.sha256 == item.sha256
                ),
                None,
            )
            if verified is None:
                return manual(
                    "로컬 모델의 DSL과 원문으로 생성한 내장 DSL이 다릅니다. 내장 초안을 확인하세요."
                )
            return Draft(
                [verified],
                [],
                "로컬 모델의 DSL이 내장 해석과 일치합니다. 원문 매핑을 확인하세요.",
            )
        return Draft(
            [item],
            ["후보의 행동, 조건, 예외와 점수를 원문에서 직접 확인했나요?"],
            "로컬 모델에는 활동 분류와 점수만 전달했습니다. 원문의 의미는 검증되지 않았고 연결된 DSL 필드가 없습니다.",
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

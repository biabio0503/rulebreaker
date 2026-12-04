"""Validate request boundaries before FastAPI parses user-controlled payloads."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_BODY = 2 * 1024 * 1024
HOSTS = {"127.0.0.1", "localhost", "[::1]"}
ORIGINS = {f"http://{host}:{port}" for host in HOSTS for port in (5173, 4173, 8000)}


def diagnostic(
    status: int,
    code: str,
    message: str,
    request_id: str,
    path: list[Any] | None = None,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        {
            "code": code,
            "message": message,
            "path": path or [],
            "details": details or {},
            "request_id": request_id,
        },
        status_code=status,
    )


class Boundary:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        ident = uuid4().hex
        scope.setdefault("state", {})["request_id"] = ident
        headers = Headers(scope=scope)
        host = headers.get("host", "").lower()
        base, separator, port = host.rpartition(":")
        bare = base if separator and port.isascii() and port.isdecimal() else host
        if bare not in HOSTS or len(headers.getlist("host")) != 1:
            await diagnostic(403, "HOST", "Use a loopback host.", ident)(
                scope, receive, send
            )
            return
        if "origin" in headers and (
            headers["origin"] not in ORIGINS or len(headers.getlist("origin")) != 1
        ):
            await diagnostic(403, "ORIGIN", "Use the local RuleBreak frontend.", ident)(
                scope, receive, send
            )
            return
        if scope["method"] not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return
        raw_size = headers.get("content-length")
        if raw_size is not None and (
            len(raw_size) > 12
            or not raw_size.isascii()
            or not raw_size.isdecimal()
            or int(raw_size) > MAX_BODY
        ):
            await diagnostic(
                413, "BODY_LIMIT", "Send a JSON request up to 2 MiB.", ident
            )(scope, receive, send)
            return
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            piece = event.get("body", b"")
            if len(body) + len(piece) > MAX_BODY:
                await diagnostic(
                    413, "BODY_LIMIT", "Send a JSON request up to 2 MiB.", ident
                )(scope, receive, send)
                return
            body.extend(piece)
            if not event.get("more_body", False):
                break
        if (
            body
            and headers.get("content-type", "").partition(";")[0].strip().lower()
            != "application/json"
        ):
            await diagnostic(415, "CONTENT_TYPE", "Send application/json.", ident)(
                scope, receive, send
            )
            return
        data = bytes(body)
        consumed = False

        async def bounded_receive() -> Message:
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": data, "more_body": False}

        await self.app(scope, bounded_receive, send)

"""Loopback API for validated rule projects, immutable revisions and worker results."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, cast

import yaml
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from rulebreak.api.analysis import router as analysis_router
from rulebreak.api.board import router as board_router
from rulebreak.api.contract_review import router as contract_review_router
from rulebreak.api.detection_result import router as detection_router
from rulebreak.api.examples import CATALOG, load_example
from rulebreak.api.expressions import router as expression_router
from rulebreak.api.liveness import router as liveness_router
from rulebreak.api.models import (
    Create,
    Error,
    Example,
    Golden,
    Job,
    JobSummary,
    Location,
    Parent,
    Project,
    Render,
    Revision,
    RevisionSummary,
    Save,
    Source,
    Validated,
)
from rulebreak.api.reports import router as report_router
from rulebreak.api.resource import router as resource_router
from rulebreak.api.security import ORIGINS, Boundary, diagnostic
from rulebreak.api.semantic import router as semantic_router
from rulebreak.dsl.compiler import Compiled, CompileError, compile_model
from rulebreak.storage.store import Store
from rulebreak.worker.manager import Manager

router = APIRouter(prefix="/api/v1")


def store_for(request: Request) -> Store:
    return cast(Store, request.app.state.store)


def jobs_for(request: Request) -> Manager:
    return cast(Manager, request.app.state.jobs)


def validated(source: str, compiled: Compiled) -> Validated:
    return Validated(
        source=source,
        ast=compiled.model,
        sha256=compiled.digest,
        spans=[
            Location(path=list(path), line=span[0], column=span[1])
            for path, span in compiled.spans.items()
        ],
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/examples")
def examples() -> list[Example]:
    return list(CATALOG)


@router.post("/validate")
def validate(data: Source) -> Validated:
    return validated(data.source, compile_model(data.source))


class RuleDumper(yaml.SafeDumper):
    """Keep Unicode line separators inside DSL text when reloading YAML."""


def _text_scalar(dumper: RuleDumper, value: str) -> yaml.nodes.ScalarNode:
    style = '"' if any(ch in value for ch in "\x85\u2028\u2029") else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


RuleDumper.add_representer(str, _text_scalar)


def render_yaml(tree: dict[str, Any]) -> Validated:
    source = yaml.dump(
        tree,
        Dumper=RuleDumper,
        sort_keys=False,
        allow_unicode=True,
    )
    return validated(source, compile_model(source))


@router.post("/render-model")
def render(data: Render) -> Validated:
    tree = data.ast.model_dump(by_alias=True, exclude_defaults=True, exclude_none=True)
    for entry, prop in zip(
        tree.get("obligations", []), data.ast.obligations, strict=True
    ):
        if "expect" in prop.model_fields_set:
            entry["expect"] = prop.expect
    compact = render_yaml(tree)
    # Default elision uses Python equality (1 == True). Compare the actual wire
    # types before returning compact YAML, or validate the explicitly supplied values.
    if compact.ast.model_dump_json() != data.ast.model_dump_json():
        return render_yaml(
            data.ast.model_dump(by_alias=True, exclude_unset=True, exclude_none=True)
        )
    return compact


@router.get("/projects")
def projects(request: Request) -> list[Project]:
    return store_for(request).projects()


@router.post("/projects", status_code=201)
def create(data: Create, request: Request) -> Project:
    store = store_for(request)
    source = data.source
    goldens: list[Golden] = []
    provenance = {"kind": "create"}
    if data.example_id is not None:
        source, goldens = load_example(data.example_id)
        provenance = {"kind": "example", "example_id": data.example_id}
    elif data.clone_revision_id is not None:
        old = store.get_revision(data.clone_revision_id)
        source, goldens = old.source, old.goldens
        provenance = {"kind": "clone", "cloned_from": old.id}
    compiled = compile_model(source) if source is not None else None
    return store.create_project(data.name, source, compiled, goldens, provenance)


@router.get("/projects/{project_id}")
def project(project_id: str, request: Request) -> Project:
    return store_for(request).get_project(project_id)


@router.get("/projects/{project_id}/revisions")
def history(project_id: str, request: Request) -> list[RevisionSummary]:
    return store_for(request).revisions(project_id)


@router.post("/projects/{project_id}/revisions", status_code=201)
def save(project_id: str, data: Save, request: Request) -> Revision:
    return store_for(request).save_revision(
        project_id,
        data.parent_id,
        data.source,
        compile_model(data.source),
        data.goldens,
        {"kind": "edit"},
    )


@router.get("/revisions/{revision_id}")
def revision(revision_id: str, request: Request) -> Revision:
    return store_for(request).get_revision(revision_id)


@router.post("/revisions/{revision_id}/restore", status_code=201)
def restore(revision_id: str, data: Parent, request: Request) -> Revision:
    store = store_for(request)
    old = store.get_revision(revision_id)
    return store.save_revision(
        old.project_id,
        data.parent_id,
        old.source,
        compile_model(old.source),
        old.goldens,
        {"kind": "restore", "restored_from": old.id},
    )


@router.get("/projects/{project_id}/runs")
def recent_jobs(project_id: str, request: Request) -> list[JobSummary]:
    return store_for(request).jobs(project_id)


@router.get("/runs/{job_id}")
def job(job_id: str, request: Request) -> Job:
    return store_for(request).get_job(job_id)


@router.post("/runs/{job_id}/cancel")
def cancel(job_id: str, request: Request) -> Job:
    return jobs_for(request).cancel(job_id)


def create_app(path: Path | None = None, *, capacity: int = 2) -> FastAPI:
    """Create an isolated application with an exclusive local worker supervisor."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        store = Store(
            path
            if path is not None
            else Path(os.getenv("RULEBREAK_DB_PATH", "rulebreak.sqlite3"))
        )
        store.initialize()
        app.state.store = store
        manager = Manager(store, capacity)
        app.state.jobs = manager
        try:
            yield
        finally:
            manager.close()

    app = FastAPI(
        title="RuleBreak",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(ORIGINS),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.add_middleware(Boundary)
    app.include_router(router)
    app.include_router(expression_router)
    app.include_router(analysis_router)
    app.include_router(report_router)
    app.include_router(board_router)
    app.include_router(semantic_router)
    app.include_router(liveness_router)
    app.include_router(resource_router)
    app.include_router(contract_review_router)
    app.include_router(detection_router)

    @app.exception_handler(CompileError)
    async def compiler_failure(req: Request, exc: CompileError) -> JSONResponse:
        return diagnostic(
            413 if exc.code == "SIZE_LIMIT" else 400,
            exc.code,
            exc.message,
            req.state.request_id,
            list(exc.path),
            {"line": exc.span[0], "column": exc.span[1]},
        )

    @app.exception_handler(Error)
    async def adapter_failure(req: Request, exc: Error) -> JSONResponse:
        return diagnostic(exc.status, exc.code, exc.message, req.state.request_id)

    @app.exception_handler(sqlite3.OperationalError)
    async def storage_failure(
        req: Request, exc: sqlite3.OperationalError
    ) -> JSONResponse:
        # Extended SQLite codes retain the primary result in the low byte.
        code = getattr(exc, "sqlite_errorcode", 0) & 255
        errors = {
            sqlite3.SQLITE_BUSY: (
                "STORAGE_BUSY",
                "다른 작업이 저장소를 사용하고 있습니다. 잠시 후 다시 시도하세요.",
            ),
            sqlite3.SQLITE_LOCKED: (
                "STORAGE_BUSY",
                "다른 작업이 저장소를 사용하고 있습니다. 잠시 후 다시 시도하세요.",
            ),
            sqlite3.SQLITE_FULL: (
                "STORAGE_FULL",
                "로컬 저장 공간을 확보한 뒤 다시 저장하세요.",
            ),
            sqlite3.SQLITE_READONLY: (
                "STORAGE_READONLY",
                "RuleBreak 데이터 폴더의 쓰기 권한을 확인한 뒤 다시 저장하세요.",
            ),
        }
        name, advice = errors.get(
            code,
            (
                "STORAGE_UNAVAILABLE",
                "로컬 저장소를 사용할 수 없습니다. 데이터 폴더의 접근 권한과 디스크 상태를 확인하세요.",
            ),
        )
        return diagnostic(503, name, advice, req.state.request_id)

    @app.exception_handler(RequestValidationError)
    async def validation_failure(
        req: Request, exc: RequestValidationError
    ) -> JSONResponse:
        first = exc.errors()[0]
        return diagnostic(
            422,
            "INVALID_REQUEST",
            "Check the indicated request field.",
            req.state.request_id,
            list(first["loc"]),
        )

    @app.exception_handler(HTTPException)
    async def protocol_failure(req: Request, exc: HTTPException) -> JSONResponse:
        return diagnostic(
            exc.status_code,
            "HTTP_REQUEST",
            "Check the endpoint, method and JSON body.",
            req.state.request_id,
        )

    @app.exception_handler(Exception)
    async def internal_failure(req: Request, exc: Exception) -> JSONResponse:
        return diagnostic(
            500,
            "INTERNAL",
            "The request could not be completed. Retry from the saved revision.",
            req.state.request_id,
        )

    return app


def create_legacy_app(path: Path | None = None, *, capacity: int = 2) -> FastAPI:
    """Reproduce historical draft and patch HTTP evaluations with the development extra."""
    from rulebreak.api.analysis import legacy_router as patch_jobs
    from rulebreak.api.board import legacy_router as board_repair
    from rulebreak.api.drafts import router as drafts
    from rulebreak.api.semantic import legacy_router as semantic_repair

    historical = create_app(path, capacity=capacity)
    for archived in (drafts, patch_jobs, board_repair, semantic_repair):
        historical.include_router(archived)
    return historical


app = create_app()

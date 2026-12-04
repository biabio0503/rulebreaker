"""Loopback API for validated rule projects, immutable revisions and worker results."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast

import yaml
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from rulebreak.api.analysis import router as analysis_router
from rulebreak.api.board import router as board_router
from rulebreak.api.drafts import router as draft_router
from rulebreak.api.examples import CATALOG, load_example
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
from rulebreak.api.security import ORIGINS, Boundary, diagnostic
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


@router.post("/render-model")
def render(data: Render) -> Validated:
    source = yaml.safe_dump(
        data.ast.model_dump(by_alias=True, exclude_defaults=True, exclude_none=True),
        sort_keys=False,
        allow_unicode=True,
    )
    return validated(source, compile_model(source))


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
    app.include_router(analysis_router)
    app.include_router(report_router)
    app.include_router(draft_router)
    app.include_router(board_router)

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


app = create_app()

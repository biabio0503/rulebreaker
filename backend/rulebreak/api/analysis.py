"""Run bounded analyses for local synthetic reward policies."""

from typing import Any

from fastapi import APIRouter, Request

from rulebreak.api.models import Job, Revision
from rulebreak.api.wire import (
    HuntRequest,
    Settings,
    Simulation,
    SimulationRequest,
    hunt_wire,
    simulation,
    to_move,
)
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import run_hunt
from rulebreak.storage.store import Store
from rulebreak.worker.manager import JobOutcome, Manager

router = APIRouter(prefix="/api/v1")


def store(request: Request) -> Store:
    result: Store = request.app.state.store
    return result


def manager(request: Request) -> Manager:
    result: Manager = request.app.state.jobs
    return result


def revision_engine(revision: Revision) -> Engine:
    return Engine(compile_model(revision.source))


@router.post("/simulate")
def simulate(body: SimulationRequest, request: Request) -> Simulation:
    engine = revision_engine(store(request).get_revision(body.revision_id))
    return simulation(engine, engine.replay(to_move(m) for m in body.moves))


def hunt_work(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    engine = revision_engine(revision)
    result = run_hunt(engine, Settings.model_validate(payload).bounds())
    return JobOutcome(hunt_wire(result, engine), result.status, result.cutoff)


@router.post("/runs/hunt", status_code=202)
def hunt(body: HuntRequest, request: Request) -> Job:
    settings = body.bounds.model_dump()
    return manager(request).submit(
        "hunt",
        body.revision_id,
        settings,
        settings,
        hunt_work,
        body.bounds.timeout_s + 1,
    )

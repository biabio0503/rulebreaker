"""Run bounded analyses for local synthetic reward policies."""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Request

from rulebreak.api.models import Error, GoldenStep, Job, Revision
from rulebreak.api.wire import (
    ApplyRequest,
    GraphDTO,
    HuntEvidence,
    HuntRequest,
    PatchEvidence,
    PatchRequest,
    ReplayDTO,
    Settings,
    Simulation,
    SimulationRequest,
    VerificationEvidence,
    VerifyRequest,
    hunt_wire,
    simulation,
    to_move,
)
from rulebreak.blame.replay import BlameEntry, replay_pair
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.graph.dependencies import build_graph
from rulebreak.search import Hunt, Pair, Witness, run_hunt, signature
from rulebreak.storage.store import Store
from rulebreak.worker.manager import ENGINE_VERSION, JobOutcome, Manager

if TYPE_CHECKING:
    from rulebreak.patch.scenarios import GoldenCase

router = APIRouter(prefix="/api/v1")
legacy_router = APIRouter(prefix="/api/v1")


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


def checked_job(
    request: Request,
    ident: str,
    kind: str,
    revision_id: str | None = None,
    *,
    partial: bool = False,
) -> Job:
    """Require stored results for a particular operation and revision."""
    job = store(request).get_job(ident)
    if job.engine_version != ENGINE_VERSION:
        raise Error(
            409,
            "ENGINE_CHANGED",
            "Run the analysis again with the current engine before using its result.",
        )
    states = {"COMPLETE", "PARTIAL"} if partial else {"COMPLETE"}
    if (
        job.kind != kind
        or job.status not in states
        or job.result is None
        or (revision_id and revision_id != job.revision_id)
    ):
        raise Error(
            409,
            "RUN_MISMATCH",
            "Select a finished analysis for this revision and operation.",
        )
    return job


def restore_pair(engine: Engine, raw: dict[str, Any]) -> Pair:
    paths = [
        tuple(to_move(GoldenStep.model_validate(m)) for m in raw[key])
        for key in ("normal", "alternative")
    ]
    actor = raw["actor"]
    trace = engine.replay(paths[0])
    sig = signature(engine, trace.final, paths[0], actor)
    if sig is None or not all(s.allowed for s in trace.steps):
        raise Error(
            409, "STALE_PAIR", "The saved witness is unavailable for this revision."
        )
    return Pair(
        sig, paths[0], paths[1], raw["normal_reward"], raw["alternative_reward"]
    )


@router.get("/runs/{ident}/pairs/{index}", response_model=ReplayDTO)
def replay(ident: str, index: int, request: Request) -> dict[str, Any]:
    job = checked_job(request, ident, "hunt", partial=True)
    result = job.result or {}
    if not 0 <= index < len(result["pairs"]):
        raise Error(404, "PAIR_NOT_FOUND", "Choose a pair from this run.")
    engine = revision_engine(store(request).get_revision(job.revision_id))
    pair = restore_pair(engine, result["pairs"][index])
    bounds = Settings.model_validate(job.bounds).bounds()
    # The saved run already established this class's highest normal witness.
    evidence = Hunt(
        engine.compiled.digest,
        bounds,
        "COMPLETE" if job.status == "COMPLETE" else "PARTIAL",
        job.cutoff,
        result["visited"],
        result["depth_reached"],
        result["comparable"],
        result["missing_baseline"],
        (pair,),
        {},
        {pair.signature: Witness(pair.normal, pair.normal_reward)},
    )
    proof = replay_pair(engine, pair, bounds, evidence)

    def credits(rows: tuple[BlameEntry, ...]) -> list[dict[str, Any]]:
        return [
            {
                "rule_id": row.rule_id,
                "line": row.line,
                "path": list(row.path),
                "normal": row.normal_reward,
                "alternative": row.alternative_reward,
                "delta": row.delta,
            }
            for row in rows
        ]

    return {
        "original": {
            "normal": simulation(engine, proof.original_normal),
            "alternative": simulation(engine, proof.original_alternative),
        },
        "minimal": {
            "normal": simulation(engine, proof.minimal_normal),
            "alternative": simulation(engine, proof.minimal_alternative),
        },
        "blame": credits(proof.blame),
        "minimal_blame": credits(proof.minimal_blame),
        "one_minimal": proof.one_minimal,
        "status": proof.status,
        "detail": proof.detail,
        "revision_hash": engine.compiled.digest,
    }


@router.get("/revisions/{ident}/graph")
def graph(ident: str, request: Request) -> GraphDTO:
    return GraphDTO.model_validate(
        build_graph(compile_model(store(request).get_revision(ident).source))
    )


@router.get("/runs/{ident}/hunt-evidence")
def hunt_evidence(ident: str, request: Request) -> HuntEvidence:
    return HuntEvidence.model_validate(
        checked_job(request, ident, "hunt", partial=True).result
    )


def saved_hunt(engine: Engine, data: dict[str, Any]) -> Hunt:
    if data["revision_hash"] != engine.compiled.digest:
        raise Error(409, "STALE_REVISION", "Re-run the search for this revision.")
    pairs = tuple(restore_pair(engine, p) for p in data["pairs"])
    return Hunt(
        engine.compiled.digest,
        Settings.model_validate(data["bounds"]).bounds(),
        "COMPLETE" if data["status"] == "COMPLETE" else "PARTIAL",
        data["cutoff"],
        data["visited"],
        data["depth_reached"],
        data["comparable"],
        data["missing_baseline"],
        pairs,
        {
            v["rule_id"]: tuple(
                to_move(GoldenStep.model_validate(m)) for m in v["moves"]
            )
            for v in data["violations"]
        },
        {p.signature: Witness(p.normal, p.normal_reward) for p in pairs},
    )


def cases_for(revision: Revision) -> tuple[GoldenCase, ...]:
    from rulebreak.patch.scenarios import GoldenCase

    return tuple(
        GoldenCase.from_data(g.model_dump(), revision.ast.actors[0])
        for g in revision.goldens
    )


def patch_work(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    from rulebreak.patch import synthesize

    engine = revision_engine(revision)
    prior = saved_hunt(engine, payload["baseline"])
    result = synthesize(
        engine.compiled,
        prior,
        cases_for(revision),
        max_candidates=payload["max_candidates"],
        edit_budget=payload["edit_budget"],
    )
    data = asdict(result) | {
        "hunt_id": payload["hunt_id"],
        "revision_hash": revision.sha256,
        "bounds": asdict(prior.bounds),
        "max_candidates": payload["max_candidates"],
        "edit_budget": payload["edit_budget"],
    }
    return JobOutcome(
        data, "PARTIAL" if result.status == "PARTIAL" else "COMPLETE", result.cutoff
    )


@legacy_router.post("/runs/patch", status_code=202)
def patch(body: PatchRequest, request: Request) -> Job:
    parent = checked_job(request, body.hunt_id, "hunt", body.revision_id)
    payload = body.model_dump() | {"baseline": parent.result}
    return manager(request).submit(
        "patch", body.revision_id, parent.bounds, payload, patch_work, 31
    )


@router.get("/runs/{ident}/patch-evidence")
def patch_evidence(ident: str, request: Request) -> PatchEvidence:
    return PatchEvidence.model_validate(
        checked_job(request, ident, "patch", partial=True).result
    )


def stored_candidate(job: Job, fingerprint: str) -> dict[str, Any]:
    result = job.result or {}
    for item in result.get("candidates", []):
        if item["sha256"] == fingerprint:
            candidate: dict[str, Any] = item
            return candidate
    raise Error(404, "CANDIDATE_NOT_FOUND", "Select a candidate from this patch run.")


def verify_work(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    from rulebreak.verify import verify

    engine = revision_engine(revision)
    candidate = compile_model(payload["source"])
    if candidate.digest != payload["candidate_hash"]:
        raise ValueError("Candidate fingerprint mismatch.")
    baseline = saved_hunt(engine, payload["baseline"])
    outcome = verify(engine.compiled, candidate, baseline, cases_for(revision))
    data = {
        "verdict": outcome.verdict,
        "reasons": outcome.reasons,
        "candidate_hash": candidate.digest,
        "revision_hash": revision.sha256,
        "patch_run_id": payload["patch_run_id"],
        "hunt_id": payload["hunt_id"],
        "goldens": [asdict(g) for g in outcome.goldens],
        "old_pairs": [asdict(p) for p in outcome.old_pairs],
        "fresh": hunt_wire(outcome.fresh, Engine(candidate)) if outcome.fresh else None,
        "bounds": asdict(outcome.bounds),
    }
    if outcome.fresh and outcome.fresh.status == "PARTIAL":
        return JobOutcome(data, "PARTIAL", outcome.fresh.cutoff)
    return JobOutcome(data)


@legacy_router.post("/runs/verify", status_code=202)
def verify_request(body: VerifyRequest, request: Request) -> Job:
    patch_job = checked_job(request, body.patch_run_id, "patch", body.revision_id)
    candidate = stored_candidate(patch_job, body.candidate_hash)
    hunt_id = (patch_job.result or {})["hunt_id"]
    prior = checked_job(request, hunt_id, "hunt", body.revision_id)
    payload = body.model_dump() | {
        "baseline": prior.result,
        "source": candidate["source"],
        "hunt_id": hunt_id,
    }
    return manager(request).submit(
        "verify",
        body.revision_id,
        prior.bounds,
        payload,
        verify_work,
        min(120, prior.bounds["timeout_s"] + 15),
    )


@router.get("/runs/{ident}/verify-evidence")
def verification_evidence(ident: str, request: Request) -> VerificationEvidence:
    return VerificationEvidence.model_validate(
        checked_job(request, ident, "verify", partial=True).result
    )


@legacy_router.post("/patches/{fingerprint}/apply", status_code=201)
def apply(fingerprint: str, body: ApplyRequest, request: Request) -> Revision:
    verification = checked_job(request, body.verification_id, "verify", body.parent_id)
    evidence = VerificationEvidence.model_validate(verification.result)
    if evidence.verdict != "PASS" or evidence.candidate_hash != fingerprint:
        raise Error(
            409,
            "UNVERIFIED_PATCH",
            "Select a candidate that passed verification for this revision.",
        )
    patches = checked_job(request, evidence.patch_run_id, "patch", body.parent_id)
    patch = stored_candidate(patches, fingerprint)
    candidate = compile_model(patch["source"])
    repo = store(request)
    parent = repo.get_revision(body.parent_id)
    if candidate.digest != fingerprint or parent.sha256 != evidence.revision_hash:
        raise Error(
            409, "STALE_CANDIDATE", "Re-run verification against the current revision."
        )
    return repo.save_revision(
        parent.project_id,
        parent.id,
        patch["source"],
        candidate,
        None,
        {
            "kind": "patch",
            "verification_id": verification.id,
            "patch_run_id": patches.id,
            "hunt_id": evidence.hunt_id,
            "candidate_hash": fingerprint,
        },
    )

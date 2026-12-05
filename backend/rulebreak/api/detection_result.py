"""Produce the shared analysis document for the current editor model."""

from __future__ import annotations

from hashlib import sha256
from typing import Annotated, Any, Literal, cast

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import Field

from rulebreak.api.expectations import ExpectedOutcome, extract_expectation
from rulebreak.api.models import DTO
from rulebreak.api.semantic import (
    FindingImpact,
    SemanticInput,
    SemanticReport,
    compiled_input,
    fingerprint,
    semantic_report,
)
from rulebreak.api.wire import EffectDTO
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.engine import Engine, Move
from rulebreak.verify.board_types import BoardMove, Location, location, precise
from rulebreak.verify.semantic_types import ActorView, TraceFrame
from rulebreak.verify.semantic_v2 import actor_views, legacy_witnesses

router = APIRouter(prefix="/api/v1/semantic")


class AnalysisSubject(DTO):
    model_id: str
    source_sha256: str
    initial: dict[str, ActorView] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class Target(DTO):
    role: str
    parameter: str
    value: Scalar


class Execution(DTO):
    guard: bool | None
    effects: list[EffectDTO]


class StepDetail(DTO):
    execution: Execution
    targets: list[Target] | None = Field(default=None, exclude_if=lambda v: v is None)
    changed_state_variables: dict[str, list[str]]
    locations: list[Location]


class FindingDetail(DTO):
    finding_id: str
    evidence_sha256: str
    violation_step: int | None = None
    candidate_steps: list[StepDetail]
    expectation: ExpectedOutcome | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class AnalysisPacket(DTO):
    format: Literal["rulebreak.analysis-result.v1"] = "rulebreak.analysis-result.v1"
    input: SemanticInput
    candidate: AnalysisSubject
    analysis: SemanticReport
    finding_details: list[FindingDetail]


def subject(engine: Engine, source: str) -> AnalysisSubject:
    """Identify the exact document and its observable initial position."""
    try:
        initial = actor_views(engine, engine.initial)
    except ValueError:
        # The report retains the evaluation error when the initial verdict is undefined.
        initial = None
    return AnalysisSubject(
        model_id=engine.model.id,
        source_sha256=sha256(source.encode()).hexdigest(),
        initial=initial,
    )


def step_details(
    engine: Engine,
    side: Literal["candidate"],
    moves: list[BoardMove],
    frames: list[TraceFrame],
) -> list[StepDetail]:
    """Replay one edition and bind source positions and target roles to its events."""
    actions = {a.id: (i, a) for i, a in enumerate(engine.model.actions)}
    steps = engine.replay(
        Move(m.actor, m.action, tuple(m.params.items())) for m in moves
    ).steps
    details = []
    for step, frame in zip(steps, frames, strict=True):
        args = dict(step.move.params)
        changed = {}
        for actor, before in frame.before.items():
            names = [
                k
                for k, v in before.state.items()
                if precise(v) != precise(frame.after[actor].state[k])
            ]
            if names:
                changed[actor] = names
        targets = None
        sites = []
        declaration = actions.get(step.move.action)
        if declaration:
            index, action = declaration
            path = ("actions", index)
            sites.append(location(engine.compiled, side, (*path, "id")))
            if step.guard is not None and (*path, "guard") in engine.compiled.spans:
                sites.append(location(engine.compiled, side, (*path, "guard")))
            sites.extend(
                location(engine.compiled, side, (*path, "effects", i))
                for i in range(len(step.effects))
            )
            if action.target_bindings is not None and all(
                k in args for k in action.target_bindings.values()
            ):
                targets = [
                    Target(role=role, parameter=k, value=args[k])
                    for role, k in action.target_bindings.items()
                ]
        else:
            sites.append(location(engine.compiled, side, ("actions",)))
        details.append(
            StepDetail(
                execution=Execution(
                    guard=step.guard,
                    effects=[EffectDTO.from_event(e) for e in step.effects],
                ),
                targets=targets,
                changed_state_variables=changed,
                locations=sites,
            )
        )
    return details


async def submitted_input(
    data: SemanticInput, request: Request
) -> tuple[SemanticInput, dict[str, Any]]:
    """Preserve explicit nulls, omitted defaults and the original source text."""
    return data, cast(dict[str, Any], await request.json())


@router.post("/result", response_model=AnalysisPacket)
def analysis_packet(
    submission: Annotated[
        tuple[SemanticInput, dict[str, Any]], Depends(submitted_input)
    ],
    include_violation_step: bool = False,
    explanation_version: Annotated[int, Query(ge=1, le=2)] = 1,
) -> JSONResponse:
    """Analyze the exact supplied source and return each raw witness."""
    data, submitted = submission
    with compiled_input(data) as base:
        report = semantic_report(base, data.contract, count_execution=True)
        markers = [w.first_violation_step for w in report.findings]
        if explanation_version == 1:
            # Published v1 packets bind the entire witness byte-for-byte, even
            # its source suggestions. Generate those only for the v1 contract.
            report.findings = list(
                legacy_witnesses(base, data.contract, report.findings)
            )
            report.witness = next(iter(report.findings), None)
            report.evidence_hashes = [fingerprint(w) for w in report.findings]
            report.impacts = [FindingImpact.for_witness(w) for w in report.findings]
        candidate = Engine(base)
        binder = PropertyBinder(base.model) if explanation_version == 2 else None
        details = []
        for w, digest, marker in zip(
            report.findings, report.evidence_hashes, markers, strict=True
        ):
            details.append(
                FindingDetail(
                    finding_id="finding-" + digest,
                    expectation=extract_expectation(binder, w) if binder else None,
                    evidence_sha256=digest,
                    violation_step=marker if include_violation_step else None,
                    candidate_steps=step_details(
                        candidate, "candidate", w.moves, w.trace
                    ),
                )
            )
        packet = AnalysisPacket(
            input=data,
            candidate=subject(candidate, data.source),
            analysis=report,
            finding_details=details,
        )
        exclude = (
            {}
            if include_violation_step
            else {"finding_details": {"__all__": {"violation_step"}}}
        )
        content = packet.model_dump(mode="json", exclude={"input": True, **exclude})
        if explanation_version == 1:
            # The archived v1 packet is reproduced byte-for-byte.
            content["analysis"].pop("contract_coverage", None)
        content["input"] = submitted
        return JSONResponse(content)

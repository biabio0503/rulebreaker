"""Board-game checking and invariant repair over an explicitly supplied draft."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import asdict
from threading import BoundedSemaphore
from typing import Literal

from fastapi import APIRouter
from pydantic import Field, model_validator

from rulebreak.api.models import DTO, Error, Golden
from rulebreak.api.wire import EditDTO, Simulation, simulation
from rulebreak.blame.invariant import invariant_sources
from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.expressions import Scalar
from rulebreak.engine import Engine, Move
from rulebreak.search import Bounds, Hunt, run_hunt
from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board
from rulebreak.verify.board_types import (
    Alignment,
    BoardBounds,
    BoardProperty,
    Location,
    location,
)
from rulebreak.verify.finish import check_finish

router = APIRouter(prefix="/api/v1/board")
legacy_router = APIRouter(prefix="/api/v1/board")
_slots = BoundedSemaphore(2)
Mode = Literal["rules", "intent", "reference"]


class BoardInput(DTO):
    source: str = Field(min_length=1, max_length=262144)
    mode: Mode
    reference: str | None = Field(default=None, min_length=1, max_length=262144)
    properties: list[BoardProperty] = Field(default_factory=list, max_length=64)
    alignment: Alignment = Field(default_factory=Alignment)
    bounds: BoardBounds = Field(default_factory=BoardBounds)
    goldens: list[Golden] = Field(default_factory=list, max_length=128)

    @model_validator(mode="after")
    def evidence(self) -> BoardInput:
        if (self.reference is not None) != (self.mode == "reference"):
            raise ValueError("Supply a reference only in reference mode.")
        if bool(self.properties) != (self.mode == "intent"):
            raise ValueError("Supply explicit properties in intent mode.")
        if self.mode != "reference" and self.alignment.model_dump(
            exclude_defaults=True
        ):
            raise ValueError("Identifier alignment belongs to reference mode.")
        return self

    def search_bounds(self) -> Bounds:
        return Bounds(self.bounds.depth, self.bounds.states, self.bounds.seconds)


class BoardFinding(DTO):
    kind: str
    status: Literal["CONFIRMED", "POTENTIAL"]
    rule: str
    expected: Scalar | None = None
    actual: Scalar | None = None
    observed: dict[str, Scalar] = Field(default_factory=dict)
    locations: list[Location]
    simulation: Simulation
    reference_trace: Simulation | None = None


class BoardAnalysis(DTO):
    mode: Mode
    status: str
    reason: str
    digest: str
    reference_digest: str | None = None
    bounds: BoardBounds
    visited: int
    coverage: dict[str, int] = Field(default_factory=dict)
    findings: list[BoardFinding]
    omitted: int = 0


class BoardPatchDTO(DTO):
    digest: str
    source: str
    rule: str
    edits: list[EditDTO]
    progress_moves: int
    protected_steps: int
    visited: int
    verification: str
    reason: str


class FinishInput(DTO):
    source: str = Field(min_length=1, max_length=262144)
    bounds: BoardBounds = Field(default_factory=BoardBounds)


@router.post("/finish")
def finish(data: FinishInput) -> BoardAnalysis:
    """User-supplied intent: every reachable position must admit a path to full termination."""
    if not _slots.acquire(blocking=False):
        raise Error(429, "BOARD_BUSY", "Another board check is running. Retry shortly.")
    try:
        model = compile_model(data.source)
        engine = Engine(model)
        r = check_finish(
            engine, Bounds(data.bounds.depth, data.bounds.states, data.bounds.seconds)
        )
        findings = []
        if r.status == "CONFIRMED":
            findings.append(
                BoardFinding(
                    status="CONFIRMED",
                    kind="closed_region",
                    rule="can_reach_terminal",
                    locations=[location(model, "candidate", ("terminal",))],
                    simulation=simulation(engine, engine.replay(r.moves)),
                )
            )
        return BoardAnalysis(
            mode="intent",
            status=r.status,
            reason=r.reason,
            digest=model.digest,
            bounds=data.bounds,
            visited=r.visited,
            coverage={"trapped_states": r.trapped},
            findings=findings,
        )
    finally:
        _slots.release()


class BoardRepairOutput(DTO):
    mode: Mode
    bounds: BoardBounds
    golden_total: int
    source_digest: str
    status: str
    attempted: int
    candidates: list[BoardPatchDTO]


def _observations(engine: Engine, hunt: Hunt) -> Iterator[BoardFinding]:
    for rule, moves in hunt.violations.items():
        positions = [
            location(engine.compiled, "candidate", p)
            for p in invariant_sources(engine, rule, moves)
        ]
        trace = engine.replay(moves)
        yield BoardFinding(
            kind="invariant",
            status="CONFIRMED",
            rule=rule,
            expected=True,
            actual=False,
            locations=positions,
            simulation=simulation(engine, trace),
        )
    for finding in hunt.progress_findings:
        yield BoardFinding(
            kind=finding.kind,
            status="POTENTIAL",
            rule=finding.rule,
            locations=[location(engine.compiled, "candidate", ("terminal",))],
            simulation=simulation(engine, engine.replay(finding.moves)),
        )
    for pair in hunt.pairs:
        yield BoardFinding(
            kind="reward_gap",
            status="POTENTIAL",
            rule=pair.actor,
            expected=pair.normal_reward,
            actual=pair.alternative_reward,
            locations=[],
            simulation=simulation(engine, engine.replay(pair.alternative)),
            reference_trace=simulation(engine, engine.replay(pair.normal)),
        )


def _analyze(data: BoardInput) -> BoardAnalysis:
    model = compile_model(data.source)
    engine = Engine(model)
    if data.mode == "rules":
        hunt = run_hunt(engine, data.search_bounds())
        from itertools import islice

        findings = list(islice(_observations(engine, hunt), 8))
        count = len(hunt.violations) + len(hunt.progress_findings) + len(hunt.pairs)
        status = (
            "CONFIRMED"
            if hunt.violations
            else "POTENTIAL"
            if findings
            else "INCONCLUSIVE"
            if hunt.cutoff
            else "BOUNDED_NO_FINDING"
        )
        return BoardAnalysis(
            mode=data.mode,
            status=status,
            reason=hunt.cutoff or "bounded_search",
            bounds=data.bounds,
            visited=hunt.visited,
            digest=model.digest,
            findings=findings,
            omitted=count - len(findings),
        )
    reference = compile_model(data.reference) if data.reference else None
    request = BoardRequest(
        mode=data.mode,
        properties=data.properties,
        bounds=data.bounds,
        alignment=data.alignment,
    )
    result = verify_board(model, request, reference=reference)
    findings = []
    if w := result.witness:
        if not replay_board_witness(model, request, w, reference=reference):
            raise Error(500, "REPLAY_MISMATCH", "Witness could not be replayed.")
        trace = engine.replay(
            Move(m.actor, m.action, tuple(m.params.items())) for m in w.moves
        )
        compared = None
        if reference:
            other = Engine(reference)
            compared = simulation(
                other,
                other.replay(
                    Move(m.actor, m.action, tuple(m.params.items()))
                    for m in w.reference_moves
                ),
            )
        findings.append(
            BoardFinding(
                kind=w.kind,
                status="CONFIRMED",
                rule=w.property_id or w.field or w.kind,
                actual=w.actual,
                expected=w.expected,
                observed=w.observed,
                locations=w.locations,
                simulation=simulation(engine, trace),
                reference_trace=compared,
            )
        )
    return BoardAnalysis(
        mode=data.mode,
        status=result.status,
        reason=result.reason,
        bounds=data.bounds,
        visited=result.states,
        coverage=result.coverage,
        digest=model.digest,
        reference_digest=result.reference_hash,
        findings=findings,
    )


@router.post("/analyze")
def analyze_board(data: BoardInput) -> BoardAnalysis:
    """Check a draft and return bounded source-linked counterexamples."""
    if not _slots.acquire(blocking=False):
        raise Error(429, "BOARD_BUSY", "Another board check is running. Retry shortly.")
    try:
        return _analyze(data)
    finally:
        _slots.release()


@legacy_router.post("/repair")
def repair(data: BoardInput) -> BoardRepairOutput:
    """Find and verify an invariant-preserving state edit before presenting it."""
    from rulebreak.patch import GoldenCase
    from rulebreak.patch.board import repair_board
    from rulebreak.patch.compared import repair_against

    if not _slots.acquire(blocking=False):
        raise Error(429, "BOARD_BUSY", "Another board check is running. Retry shortly.")
    try:
        model = compile_model(data.source)
        engine = Engine(model)
        goldens = tuple(
            GoldenCase.from_data(g.model_dump(), engine.actors[0]) for g in data.goldens
        )
        if data.mode != "rules":
            compared = repair_against(
                model,
                compile_model(data.reference) if data.reference else None,
                BoardRequest(
                    mode=data.mode,
                    properties=data.properties,
                    bounds=data.bounds,
                    alignment=data.alignment,
                ),
                goldens,
            )
            return BoardRepairOutput(
                mode=data.mode,
                bounds=data.bounds,
                golden_total=len(goldens),
                source_digest=model.digest,
                status=compared.status,
                attempted=compared.attempted,
                candidates=[
                    BoardPatchDTO(
                        digest=p.digest,
                        source=p.source,
                        rule=data.mode,
                        edits=[
                            EditDTO.model_validate({**asdict(e), "path": list(e.path)})
                            for e in p.edits
                        ],
                        progress_moves=p.progress_moves,
                        protected_steps=p.protected_steps,
                        visited=p.visited,
                        verification=p.verification,
                        reason=p.reason,
                    )
                    for p in compared.candidates
                ],
            )
        hunt = run_hunt(engine, data.search_bounds())
        result = repair_board(
            model, hunt, goldens=goldens, timeout_s=min(3.0, data.bounds.seconds)
        )
        rows = [
            BoardPatchDTO(
                digest=c.digest,
                source=c.source,
                rule=c.rule,
                edits=[
                    EditDTO.model_validate(
                        {**asdict(c.edit), "path": list(c.edit.path)}
                    )
                ],
                progress_moves=c.progress_moves,
                protected_steps=c.protected_steps,
                visited=c.visited,
                verification="BOUNDED_NO_FINDING",
                reason="bounded_invariant_and_move_checks",
            )
            for c in result.candidates
        ]
        return BoardRepairOutput(
            mode=data.mode,
            bounds=data.bounds,
            golden_total=len(goldens),
            source_digest=model.digest,
            status=result.status,
            attempted=result.attempted,
            candidates=rows,
        )
    finally:
        _slots.release()

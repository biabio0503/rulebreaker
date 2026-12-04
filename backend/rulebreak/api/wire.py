"""Serialize analysis evidence without exposing storage paths or executable objects."""

from __future__ import annotations

from dataclasses import asdict
from typing import Annotated, Any, Literal

from pydantic import Field

from rulebreak.api.models import DTO, GoldenStep, Identifier
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import ResultKind
from rulebreak.engine import Engine, Move, Trace
from rulebreak.engine.types import EffectResult
from rulebreak.search import Bounds, Hunt
from rulebreak.worker.manager import ENGINE_VERSION


class Settings(DTO):
    depth: int = Field(default=8, ge=0, le=16)
    max_states: int = Field(default=50000, ge=1, le=200000)
    timeout_s: float = Field(default=10, gt=0, le=60, allow_inf_nan=False)

    def bounds(self) -> Bounds:
        return Bounds(**self.model_dump())


class SimulationRequest(DTO):
    revision_id: Identifier
    moves: list[GoldenStep] = Field(max_length=128)


class SnapshotDTO(DTO):
    state: dict[str, Scalar]
    reward: int
    contribution: dict[str, int]


class EffectDTO(DTO):
    rule_id: str
    condition: bool | None
    fired: bool
    reward_delta: int
    contribution_delta: dict[str, int]
    assignment: tuple[str, Scalar] | None

    @classmethod
    def from_event(cls, e: EffectResult) -> EffectDTO:
        """Preserve the evaluated condition and committed deltas from one effect."""
        return cls(
            rule_id=e.rule_id,
            condition=e.condition,
            fired=e.fired,
            reward_delta=e.reward_delta,
            contribution_delta=dict(e.contribution_delta),
            assignment=e.assignment,
        )


class StepDTO(DTO):
    move: GoldenStep
    allowed: bool
    reason: str
    detail: str
    guard: bool | None
    effects: list[EffectDTO]
    before: SnapshotDTO | None
    after: SnapshotDTO | None


class Simulation(DTO):
    revision_hash: str
    initial: dict[str, SnapshotDTO]
    steps: list[StepDTO]
    final: dict[str, SnapshotDTO]
    outcomes: dict[str, ResultKind] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )


class HuntRequest(DTO):
    revision_id: Identifier
    bounds: Settings = Field(default_factory=Settings)


class PatchRequest(DTO):
    revision_id: Identifier
    hunt_id: Identifier
    max_candidates: Annotated[int, Field(ge=1, le=200)] = 200
    edit_budget: Annotated[int, Field(ge=1, le=32)] = 4


def wire_move(move: Move) -> GoldenStep:
    return GoldenStep(actor=move.actor, action=move.action, params=dict(move.params))


def to_move(raw: GoldenStep) -> Move:
    return Move(raw.actor, raw.action, tuple(raw.params.items()))


def simulation(engine: Engine, trace: Trace) -> Simulation:
    """Include the actor view at each attempt and all final actor ledgers."""
    steps = []
    for step in trace.steps:
        actor = step.move.actor
        steps.append(
            StepDTO(
                move=wire_move(step.move),
                allowed=step.allowed,
                reason=step.reason,
                detail=step.detail,
                guard=step.guard,
                effects=[EffectDTO.from_event(e) for e in step.effects],
                before=SnapshotDTO.model_validate(engine.snapshot(step.before, actor))
                if actor in engine.actors
                else None,
                after=SnapshotDTO.model_validate(engine.snapshot(step.after, actor))
                if actor in engine.actors
                else None,
            )
        )
    return Simulation(
        revision_hash=engine.compiled.digest,
        steps=steps,
        outcomes={
            actor: result
            for actor in engine.actors
            if (result := engine.outcome(trace.final, actor))
        },
        initial={
            a: SnapshotDTO.model_validate(engine.snapshot(engine.initial, a))
            for a in engine.actors
        },
        final={
            a: SnapshotDTO.model_validate(engine.snapshot(trace.final, a))
            for a in engine.actors
        },
    )


def hunt_wire(hunt: Hunt, engine: Engine) -> dict[str, Any]:
    """Present deterministic results, including the named contribution vector."""
    pairs = []
    for p in hunt.pairs:
        sig = p.signature
        pairs.append(
            {
                "actor": p.actor,
                "normal": [wire_move(m).model_dump() for m in p.normal],
                "alternative": [wire_move(m).model_dump() for m in p.alternative],
                "normal_reward": p.normal_reward,
                "alternative_reward": p.alternative_reward,
                "gap": p.gap,
                "score": p.gap,
                "ratio": p.ratio,
                "signature": {
                    "initial_revision": sig.initial_revision,
                    "actor": sig.actor,
                    "schedule": sig.schedule,
                    "contribution": {
                        actor: dict(zip(engine.contribution_names, row, strict=True))
                        for actor, row in zip(
                            engine.actors, sig.contributions, strict=True
                        )
                    },
                    "shared": dict(zip(engine.shared_names, sig.shared, strict=True)),
                    "context": {
                        actor: dict(zip(engine.model.context, row, strict=True))
                        for actor, row in zip(engine.actors, sig.context, strict=True)
                    },
                },
            }
        )
    return {
        "status": hunt.status,
        "cutoff": hunt.cutoff,
        "engine_version": ENGINE_VERSION,
        "revision_hash": hunt.revision_hash,
        "bounds": asdict(hunt.bounds),
        "visited": hunt.visited,
        "depth_reached": hunt.depth_reached,
        "comparable": hunt.comparable,
        "missing_baseline": hunt.missing_baseline,
        "pairs": pairs,
        "progress_findings": [
            {
                "kind": f.kind,
                "rule": f.rule,
                "locations": list(f.locations),
                "loop_start": f.loop_start,
                "moves": [wire_move(m).model_dump() for m in f.moves],
            }
            for f in hunt.progress_findings
        ],
        "violations": [
            {"rule_id": key, "moves": [wire_move(m).model_dump() for m in moves]}
            for key, moves in (hunt.shortest_violations or hunt.violations).items()
        ],
    }


class TracePair(DTO):
    normal: Simulation
    alternative: Simulation


class Credit(DTO):
    rule_id: str
    line: int
    path: list[str | int]
    normal: int
    alternative: int
    delta: int


class ReplayDTO(DTO):
    original: TracePair
    minimal: TracePair
    blame: list[Credit]
    minimal_blame: list[Credit]
    one_minimal: bool
    status: str
    detail: str
    revision_hash: str


class GraphNode(DTO):
    id: str
    label: str
    kind: str
    line: int
    column: int
    path: list[str | int]
    highlighted: bool


class GraphEdge(DTO):
    source: str
    target: str
    kind: str
    highlighted: bool


class GraphDTO(DTO):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    cycles: list[list[str]]
    truncated: bool


class SignatureDTO(DTO):
    initial_revision: str
    actor: str
    schedule: list[str]
    contribution: dict[str, dict[str, int]]
    shared: dict[str, Scalar]
    context: dict[str, dict[str, Scalar]]


class PairDTO(DTO):
    actor: str
    normal: list[GoldenStep]
    alternative: list[GoldenStep]
    normal_reward: int
    alternative_reward: int
    gap: int
    score: int
    ratio: float
    signature: SignatureDTO


class ViolationDTO(DTO):
    rule_id: str
    moves: list[GoldenStep]


class ProgressDTO(DTO):
    kind: Literal["deadlock", "closed_cycle"]
    rule: str
    moves: list[GoldenStep]
    locations: list[str]
    loop_start: int | None


class HuntEvidence(DTO):
    status: str
    cutoff: str | None
    engine_version: str
    revision_hash: str
    bounds: Settings
    visited: int
    depth_reached: int
    comparable: int
    missing_baseline: int
    pairs: list[PairDTO]
    violations: list[ViolationDTO]
    progress_findings: list[ProgressDTO] = Field(default_factory=list)


class EditDTO(DTO):
    path: list[str | int]
    before: Any
    after: Any
    cost: int


class GoldenEvidence(DTO):
    id: str
    passed: bool
    reward_loss: int
    actual: dict[str, Any]
    expected: dict[str, Any]


class CandidateDTO(DTO):
    sha256: str
    source: str
    edits: list[EditDTO]
    edit_cost: int
    residual_gap: int | None
    failed_goldens: int
    reward_loss: int
    search_status: str
    cutoff: str | None
    eligible: bool
    golden_results: list[GoldenEvidence]
    violations: list[str]
    new_violations: list[str]
    old_witnesses_blocked: int | None
    new_pairs: int
    comparable: int


class RejectedDTO(DTO):
    edits: list[EditDTO]
    reason: str


class PatchEvidence(DTO):
    status: str
    cutoff: str | None
    hunt_id: str
    revision_hash: str
    bounds: Settings
    frontier: list[str]
    candidates: list[CandidateDTO]
    rejected: list[RejectedDTO]
    edit_budget: int
    max_candidates: int


class VerifyRequest(DTO):
    revision_id: Identifier
    patch_run_id: Identifier
    candidate_hash: Identifier


class ApplyRequest(DTO):
    parent_id: Identifier
    verification_id: Identifier


class OldPairDTO(DTO):
    index: int
    blocked: bool
    gap: int | None
    reason: str


class VerificationEvidence(DTO):
    verdict: str
    reasons: list[str]
    candidate_hash: str
    revision_hash: str
    patch_run_id: str
    hunt_id: str
    goldens: list[GoldenEvidence]
    old_pairs: list[OldPairDTO]
    fresh: HuntEvidence | None
    bounds: Settings

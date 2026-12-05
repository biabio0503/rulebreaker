"""Wire contracts for checking independent requirements over a finite game."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import Record, ResultKind, SemanticProperty

from .board_types import BoardMove, Location
from .coverage_types import ContractCoverage

__all__ = [
    "ActorView",
    "Basis",
    "GraphCertificate",
    "Mode",
    "SemanticBounds",
    "SemanticProperty",
    "SemanticRequest",
    "SemanticResult",
    "SemanticWitness",
    "Status",
    "TraceFrame",
]


Strategy = Literal["prefix", "ast", "dependency"]
DEFAULT_STRATEGY: Strategy = "dependency"
Mode = Literal["rules", "intent"]
Basis = Literal["explicit", "intent", "structural", "inferred"]
SearchExtent = Literal["exhaustive", "partial", "invalid_input", "evaluation_error"]
Status = Literal[
    "CONFIRMED",
    "POTENTIAL_RISK",
    "NEEDS_INTENT",
    "INCONCLUSIVE",
    "BOUNDED_NO_FINDING",
    "PROVEN",
]


class SemanticBounds(Record):
    depth: int = Field(default=32, ge=0, le=256)
    states: int = Field(default=12000, ge=1, le=200000)
    seconds: float = Field(default=5.0, gt=0, le=60, allow_inf_nan=False)
    transitions: int = Field(default=100000, ge=1, le=1000000)


class SemanticRequest(Record):
    include_rule_checks: bool = Field(
        default_factory=lambda: False, exclude_if=lambda enabled: not enabled
    )
    symmetry_inference: bool = Field(
        default_factory=lambda: False, exclude_if=lambda enabled: not enabled
    )
    independent_invariant_causes: bool = Field(default_factory=lambda: False)
    mode: Mode
    bounds: SemanticBounds = Field(default_factory=SemanticBounds)
    properties: list[SemanticProperty] = Field(default_factory=list, max_length=64)

    @model_validator(mode="after")
    def inputs(self) -> SemanticRequest:
        if (self.mode == "intent") != bool(self.properties):
            raise ValueError("Supply independent properties only in intent mode.")
        if len({p.id for p in self.properties}) != len(self.properties):
            raise ValueError("Name each property uniquely.")
        return self


class GraphCertificate(Record):
    members: int
    edges: int
    digest: str


class ActorView(Record):
    outcome: ResultKind | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    state: dict[str, Scalar]
    reward: int
    contribution: dict[str, int]
    terminal: bool


class TraceFrame(Record):
    allowed: bool
    reason: str
    before: dict[str, ActorView]
    after: dict[str, ActorView]


class SemanticWitness(Record):
    condition: SemanticProperty | None = None
    certainty: Literal["CONFIRMED", "POTENTIAL_RISK", "NEEDS_INTENT"] = "CONFIRMED"
    kind: str
    property_id: str
    basis: Basis
    source: str
    actor: str
    moves: list[BoardMove] = Field(default_factory=list, max_length=512)
    expected: Scalar
    actual: Scalar
    observed: dict[str, Scalar] = Field(default_factory=dict)
    locations: list[Location]
    causes: list[Location] = Field(default_factory=list)
    first_violation_step: int | None = Field(
        default=None, ge=0, le=512, exclude_if=lambda step: step is None
    )
    trace: list[TraceFrame] = Field(default_factory=list)
    initial: dict[str, ActorView] = Field(default_factory=dict)
    loop_start: int | None = None
    certificate: GraphCertificate | None = None


class SymmetrySummary(Record):
    contract_status: Status | None = Field(default=None, exclude_if=lambda v: v is None)
    candidates: list[SemanticProperty]
    observations: dict[str, int]
    complete: bool
    reason: str


class SemanticResult(Record):
    symmetry: SymmetrySummary | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    mode: Mode
    status: Status
    search_extent: SearchExtent
    reason: str
    bounds: SemanticBounds
    candidate_hash: str
    states: int
    transitions: int
    coverage: dict[str, int]
    contract_coverage: ContractCoverage | None = Field(
        default=None, exclude_if=lambda report: report is None
    )
    witness: SemanticWitness | None
    findings: list[SemanticWitness] = Field(default_factory=list)

"""Wire contracts for checking independent requirements over a finite game."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import Record, ResultKind, SemanticProperty

from .board_types import Alignment, BoardMove, Location

__all__ = [
    "ActorView",
    "Basis",
    "GraphCertificate",
    "Mode",
    "ReferencePolicy",
    "SemanticBounds",
    "SemanticProperty",
    "SemanticRequest",
    "SemanticResult",
    "SemanticWitness",
    "StateObservation",
    "Status",
    "TraceFrame",
]


Mode = Literal["rules", "intent", "reference"]
Basis = Literal["explicit", "intent", "structural", "inferred", "reference"]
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


class ReferencePolicy(Record):
    required: list[Annotated[str, Field(min_length=1, max_length=96)]] = Field(
        default_factory=list, max_length=100
    )
    allowed: list[Annotated[str, Field(min_length=1, max_length=96)]] = Field(
        default_factory=list, max_length=100
    )

    @model_validator(mode="after")
    def disjoint(self) -> ReferencePolicy:
        if "*" in self.allowed or set(self.required) & set(self.allowed):
            raise ValueError(
                "Name allowed exceptions separately from required comparisons."
            )
        return self


class SemanticRequest(Record):
    independent_invariant_causes: bool = Field(default_factory=lambda: False)
    mode: Mode
    state_observation_mode: Literal["off", "all", "focused"] = Field(
        default_factory=lambda: "off", exclude_if=lambda mode: mode == "off"
    )
    bounds: SemanticBounds = Field(default_factory=SemanticBounds)
    properties: list[SemanticProperty] = Field(default_factory=list, max_length=64)
    reference_policy: ReferencePolicy = Field(default_factory=ReferencePolicy)
    alignment: Alignment = Field(default_factory=Alignment)

    @model_validator(mode="after")
    def inputs(self) -> SemanticRequest:
        if (self.mode == "intent") != bool(self.properties):
            raise ValueError("Supply independent properties only in intent mode.")
        if len({p.id for p in self.properties}) != len(self.properties):
            raise ValueError("Name each property uniquely.")
        if self.mode != "reference" and (
            self.state_observation_mode != "off"
            or self.reference_policy.required
            or self.reference_policy.allowed
            or self.alignment.model_dump(exclude_defaults=True)
        ):
            raise ValueError("Alignment and edition policy require reference mode.")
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
    reference_moves: list[BoardMove] = Field(default_factory=list, max_length=512)
    expected: Scalar
    actual: Scalar
    observed: dict[str, Scalar] = Field(default_factory=dict)
    locations: list[Location]
    causes: list[Location] = Field(default_factory=list)
    # Each group restores the endpoint independently when substituted together.
    counterfactual_causes: list[list[Location]] = Field(
        default_factory=list, max_length=16, exclude_if=lambda groups: not groups
    )
    first_violation_step: int | None = Field(
        default=None, ge=0, le=512, exclude_if=lambda step: step is None
    )
    trace: list[TraceFrame] = Field(default_factory=list)
    reference_trace: list[TraceFrame] = Field(default_factory=list)
    initial: dict[str, ActorView] = Field(default_factory=dict)
    reference_initial: dict[str, ActorView] = Field(default_factory=dict)
    loop_start: int | None = None
    certificate: GraphCertificate | None = None


class StateObservation(Record):
    actor: str
    reference_actor: str
    field: str
    candidate_field: str
    moves: list[BoardMove] = Field(max_length=512)
    reference_moves: list[BoardMove] = Field(max_length=512)
    candidate_before: Scalar
    reference_before: Scalar
    candidate_after: Scalar
    reference_after: Scalar
    candidate_allowed: bool | None
    reference_allowed: bool | None
    basis: Literal["effect", "permission", "initial"]
    context: dict[str, Scalar] = Field(default_factory=dict)
    read_by: list[str] = Field(default_factory=list)
    read_moves: list[BoardMove] = Field(default_factory=list, max_length=512)
    reference_read_moves: list[BoardMove] = Field(default_factory=list, max_length=512)


class SemanticResult(Record):
    state_observation_limits: list[str] = Field(
        default_factory=list, exclude_if=lambda limits: not limits
    )
    state_observations: list[StateObservation] = Field(
        default_factory=list, exclude_if=lambda observations: not observations
    )
    mode: Mode
    status: Status
    search_extent: SearchExtent
    reason: str
    bounds: SemanticBounds
    candidate_hash: str
    reference_hash: str | None
    states: int
    transitions: int
    coverage: dict[str, int]
    witness: SemanticWitness | None
    dependent_observations: dict[str, list[str]] = Field(default_factory=dict)
    # Index into findings -> aligned input and start of its current divergence (0 is initial).
    reference_context: list[dict[str, int]] = Field(
        default_factory=list, exclude_if=lambda context: not any(context)
    )
    findings: list[SemanticWitness] = Field(default_factory=list)

"""Serve the same bounded graph and evidence that the file CLI exports."""

from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from rulebreak.api.semantic import SemanticInput, compiled_input
from rulebreak.verify.semantic_types import (
    SearchExtent,
    SemanticBounds,
    SemanticRequest,
)

router = APIRouter(prefix="/api/v1/semantic")


class GraphInput(SemanticInput):
    targets: list[Annotated[str, Field(min_length=1, max_length=2048)]] = Field(
        default_factory=list, max_length=16
    )


class GraphFact(BaseModel):
    model_config = ConfigDict(extra="allow")
    status: str
    proof: str | None = None
    cause_candidates: list[list[str | int]] | None = None


class LivenessReport(BaseModel):
    """Typed display fields plus the full graph, paths and monitor evidence."""

    model_config = ConfigDict(extra="allow")
    format: Literal["rulebreak.liveness.v1"]
    model_hash: str
    request: SemanticRequest
    effective_bounds: SemanticBounds
    reason: str
    search_extent: SearchExtent
    states: int
    attempts: int
    expanded: int
    analysis_status: str
    graph_complete: bool | None
    ending: GraphFact | None = None
    actions: dict[str, GraphFact] | None = None
    cannot_finish: list[int] | None = None
    risks: list[dict[str, object]] | None = None


@router.post("/liveness", response_model_exclude_unset=True)
def graph(data: GraphInput) -> LivenessReport:
    from rulebreak.verify.liveness import analyze_liveness

    with compiled_input(data) as compiled:
        return LivenessReport.model_validate(
            analyze_liveness(compiled, data.contract, data.targets)
        )

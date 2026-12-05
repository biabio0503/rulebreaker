"""Opt-in rules-only resource analysis, independent of the original A/B packet."""

from fastapi import APIRouter
from pydantic import Field

from rulebreak.api.models import DTO
from rulebreak.api.semantic import SemanticInput, compiled_input
from rulebreak.verify.resource_inference import ResourceReport, analyze_resources
from rulebreak.verify.semantic_types import SemanticBounds, SemanticRequest

router = APIRouter(prefix="/api/v1/semantic")


class ResourceInput(DTO):
    source: str = Field(min_length=1, max_length=262144)
    bounds: SemanticBounds = Field(default_factory=SemanticBounds)


@router.post("/resources")
def check_resources(data: ResourceInput) -> ResourceReport:
    """Analyze the current source with its own bounded search and replay context."""
    with compiled_input(
        SemanticInput(
            source=data.source,
            contract=SemanticRequest(mode="rules", bounds=data.bounds),
        )
    ) as compiled:
        return analyze_resources(compiled, data.bounds)

"""Wire types for staged design review. A review never mutates its input."""

from typing import Literal

from rulebreak.dsl.schema import Record, SemanticProperty
from rulebreak.verify.semantic_types import (
    SearchExtent,
    SemanticRequest,
    SemanticWitness,
)


class ReviewNote(Record):
    kind: Literal["LOGICAL_CONSEQUENCE", "NEEDS_INTENT"]
    relation: str
    targets: list[str]
    text: str


class ContractSuggestion(Record):
    kind: Literal["CONTRACT_SUGGESTION"] = "CONTRACT_SUGGESTION"
    token: str
    original: SemanticProperty
    proposed: SemanticProperty
    roles: dict[str, str]
    rationale: str
    exception: str


class RiskCheck(Record):
    request: SemanticRequest
    search_extent: SearchExtent
    reason: str
    states: int
    transitions: int
    antecedent_hits: dict[str, int]
    findings: list[SemanticWitness]


class ContractReview(Record):
    model_hash: str
    contract_hash: str
    suggestions: list[ContractSuggestion]
    notes: list[ReviewNote]
    risk_check: RiskCheck | None = None


class ContractAdoption(Record):
    adopted_at: str
    token: str
    model_hash: str
    original_contract_hash: str
    adopted_contract_hash: str
    original_property: str
    reason: str
    contract: SemanticRequest

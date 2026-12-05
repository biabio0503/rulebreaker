"""Opt-in contract design review, outside the original semantic verdict endpoint."""

from fastapi import APIRouter
from pydantic import Field

from rulebreak.api.models import Error
from rulebreak.api.semantic import SemanticInput, compiled_input
from rulebreak.contracts.types import ContractAdoption, ContractReview

router = APIRouter(prefix="/api/v1/semantic/contracts")


class ReviewInput(SemanticInput):
    check_risks: bool = False


class AdoptionInput(SemanticInput):
    token: str = Field(pattern="^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)


@router.post("/review")
def review(data: ReviewInput) -> ContractReview:
    from rulebreak.contracts.review import review_contracts

    with compiled_input(data) as model:
        try:
            return review_contracts(model, data.contract, check_risks=data.check_risks)
        except ValueError as exc:
            raise Error(422, "INVALID_CONTRACT", str(exc)) from exc


@router.post("/adopt")
def adopt(data: AdoptionInput) -> ContractAdoption:
    from rulebreak.contracts.review import adopt_contract

    with compiled_input(data) as model:
        try:
            return adopt_contract(model, data.contract, data.token, data.reason)
        except ValueError as exc:
            raise Error(422, "INVALID_ADOPTION", str(exc)) from exc

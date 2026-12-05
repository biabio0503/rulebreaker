"""Evidence of which parts of supplied design contracts the search exercised."""

from typing import Annotated, Literal

from pydantic import Field

from rulebreak.dsl.schema import Record


class StaticDuty(Record):
    direct_actions: list[str] = Field(default_factory=list)
    assertion_actions: list[str] = Field(default_factory=list)
    read_variables: list[str] = Field(default_factory=list)
    constraint_variables: list[str] = Field(default_factory=list)
    pre_variables: list[str] = Field(default_factory=list)
    indirect_actions: list[str] = Field(default_factory=list)
    indirect_variables: list[str] = Field(default_factory=list)
    dependency_reads: dict[str, list[str]] = Field(default_factory=dict)
    dependency_writes: dict[str, list[str]] = Field(default_factory=dict)
    constrained_effects: dict[str, list[str]] = Field(default_factory=dict)


CandidatePair = Annotated[tuple[str, str], Field(strict=False)]


class StaticCoverage(Record):
    duties: dict[str, StaticDuty]
    unreferenced_actions: list[str]
    unobserved_variables: list[str]
    duplicate_candidates: list[CandidatePair]
    conflict_candidates: list[CandidatePair]


DutyStatus = Literal[
    "exercised", "vacuous", "not_reached_within_bounds", "violated", "incomplete"
]


class DynamicDuty(Record):
    status: DutyStatus
    opportunities: int
    antecedent_true: int
    applications: int
    checks: int
    violations: int
    executed_actions: list[str]
    checked_actions: list[str]
    checked_variables: list[str]
    related_state_reached: bool


class ContractCoverage(Record):
    scope_note: str = (
        "행동·변수는 해당 계약 조건을 실제로 한 번 이상 검사했을 때 집계합니다. "
        "위반을 발견한 검사도 포함합니다. 높은 커버리지에서도 계약 밖 결함은 남을 수 있습니다."
    )
    static: StaticCoverage
    dynamic: dict[str, DynamicDuty]
    verified_actions: list[str]
    unverified_actions: list[str]
    verified_variables: list[str]
    unverified_variables: list[str]
    unapplied_contracts: list[str]
    additional_contract_actions: list[str]
    additional_contract_variables: list[str]
    limited_contracts: list[str]
    limited_actions: list[str]
    limited_variables: list[str]

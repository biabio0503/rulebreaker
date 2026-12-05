"""Revision-local, bounded evidence for explanations of replayed observations."""

from __future__ import annotations

from pydantic import Field, JsonValue

from rulebreak.dsl.schema import Record

from .board_types import BoardMove, Location


class CauseEdit(Record):
    """One executable change in the counterfactual model."""

    path: list[str | int]
    before: JsonValue
    after: JsonValue


class CauseIntervention(Record):
    """A checked representative of a source-location set."""

    edits: list[CauseEdit]
    protected_scenarios: int
    contract_states: int
    contract_transitions: int


class CauseAnalysis(Record):
    """Keep trace evidence, open hypotheses, and verified minimal sets distinct."""

    first_violation_step: int | None
    observation_sites: list[Location]
    direct_move: BoardMove | None
    predecessors: list[BoardMove]
    candidates: list[Location]
    minimal_sets: list[list[Location]]
    scope: str
    complete: bool
    interventions_tested: int
    protected_checked: int
    interventions: list[CauseIntervention] = Field(default_factory=list)

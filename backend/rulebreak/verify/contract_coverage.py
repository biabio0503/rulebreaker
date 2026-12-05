"""Combine possible contract targets with observations from this exact search."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rulebreak.engine import Engine
from rulebreak.graph.contract_coverage import static_coverage

from .coverage_types import ContractCoverage, DutyStatus, DynamicDuty
from .semantic_types import SearchExtent

if TYPE_CHECKING:
    from .coverage_monitor import DutyObservations
    from .semantic_checks import Bound


_SEARCH_LIMITS = {
    "depth_limit",
    "witness_depth_limit",
    "independent_witness_depth_limit",
    "state_limit",
    "transition_limit",
    "timeout",
    "evidence_limit",
    "evidence_size_limit",
}


def _status(row: DutyObservations, extent: SearchExtent, reason: str) -> DutyStatus:
    if row.violations:
        return "violated"
    if row.incomplete or extent in {"invalid_input", "evaluation_error"}:
        return "incomplete"
    if extent == "exhaustive":
        if not row.applications:
            return "vacuous"
        return "exercised" if row.checks else "incomplete"
    if not row.applications and reason in _SEARCH_LIMITS:
        return "not_reached_within_bounds"
    return "incomplete"


def build_contract_coverage(
    engine: Engine,
    duties: list[Bound],
    observations: dict[str, DutyObservations],
    extent: SearchExtent,
    reason: str,
) -> ContractCoverage:
    """Describe the supplied duties without changing the verdict or model."""
    static = static_coverage(engine, duties)
    actions = {action.id for action in engine.model.actions}
    variables = (
        engine.model.state.keys() | engine.model.contribution.keys() | {"reward"}
    )
    possible_actions: set[str] = set()
    possible_variables: set[str] = set()
    checked_actions: set[str] = set()
    checked_variables: set[str] = set()
    limited: list[str] = []
    limited_actions: set[str] = set()
    limited_variables: set[str] = set()
    rows = {}
    for key, target in static.duties.items():
        observed = observations[key]
        status = _status(observed, extent, reason)
        seen_actions = observed.checked_actions.intersection(target.assertion_actions)
        seen_variables = observed.checked_variables.intersection(
            target.constraint_variables
        )
        possible_actions.update(target.assertion_actions)
        possible_variables.update(target.constraint_variables)
        checked_actions.update(seen_actions)
        checked_variables.update(seen_variables)
        if extent == "partial" and reason in _SEARCH_LIMITS:
            # A hit on one move does not close the other opportunities for this duty.
            limited.append(key)
            limited_actions.update(target.assertion_actions)
            limited_variables.update(target.constraint_variables)
        rows[key] = DynamicDuty(
            status=status,
            opportunities=observed.opportunities,
            antecedent_true=observed.antecedent_true,
            applications=observed.applications,
            checks=observed.checks,
            violations=observed.violations,
            executed_actions=sorted(observed.executed_actions),
            checked_actions=sorted(observed.checked_actions),
            checked_variables=sorted(observed.checked_variables),
            related_state_reached=observed.related_state_reached,
        )
    return ContractCoverage(
        static=static,
        dynamic=rows,
        verified_actions=sorted(actions & checked_actions),
        unverified_actions=sorted(actions - checked_actions),
        verified_variables=sorted(variables & checked_variables),
        unverified_variables=sorted(variables - checked_variables),
        unapplied_contracts=sorted(
            key for key, row in rows.items() if not row.applications
        ),
        additional_contract_actions=sorted(actions - possible_actions),
        additional_contract_variables=sorted(variables - possible_variables),
        limited_contracts=sorted(limited),
        limited_actions=sorted((limited_actions & actions) - checked_actions),
        limited_variables=sorted((limited_variables & variables) - checked_variables),
    )

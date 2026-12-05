"""B-mode observations from the actual monitor calls of one state-space traversal."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from rulebreak.dsl.expressions import Expr, ObservedValues, Scalar
from rulebreak.engine import Engine, Move, Step

if TYPE_CHECKING:
    from .semantic_checks import Bound


def fired_outputs(step: Step) -> set[str]:
    """Name the committed writes, including assignments of the existing value."""
    names = set()
    for effect in step.effects:
        if not effect.fired:
            continue
        if effect.assignment is not None:
            names.add(effect.assignment[0])
        elif effect.contribution_delta:
            names.update(name for name, _ in effect.contribution_delta)
        else:
            names.add("reward")
    return names


def _branches(expr: Expr) -> bool:
    return expr.op in {"and", "or"} or any(_branches(child) for child in expr.children)


def _support(expr: Expr, values: dict[str, Scalar]) -> tuple[bool, frozenset[str]]:
    """Return operands supporting the observed outcome, following short circuit order."""
    if expr.op == "not":
        value, names = _support(expr.children[0], values)
        return not value, names
    if expr.op not in {"and", "or"}:
        snapshot = ObservedValues(values)
        result = bool(expr.evaluate(snapshot))
        return result, frozenset(snapshot.reads)
    required = expr.op == "and"
    seen: set[str] = set()
    for child in expr.children:
        outcome, names = _support(child, values)
        if outcome != required:
            return outcome, names
        seen.update(names)
    return required, frozenset(seen)


@dataclass(slots=True)
class DutyObservations:
    opportunities: int = 0
    antecedent_true: int = 0
    applications: int = 0
    checks: int = 0
    violations: int = 0
    executed_actions: set[str] = field(default_factory=set)
    checked_actions: set[str] = field(default_factory=set)
    checked_variables: set[str] = field(default_factory=set)
    related_state_reached: bool = False
    incomplete: bool = False
    # Pre-bound names let straight-line predicates avoid another evaluation.
    expression: Expr | None = None
    field_bindings: dict[str, str] = field(default_factory=dict)
    outputs: frozenset[str] = frozenset()
    auxiliary_actions: frozenset[str] = frozenset()
    constrains_occurrence: bool = False

    def scope(self, antecedent: bool) -> None:
        self.opportunities += 1
        self.antecedent_true += antecedent

    def checked_outputs(
        self,
        names: frozenset[str] | set[str],
        move: Move | None,
        visible_writes: frozenset[str] | set[str],
        *,
        direct: bool = False,
    ) -> None:
        self.checked_variables.update(names)
        if move and names and (direct or not names.isdisjoint(visible_writes)):
            self.checked_actions.add(move.action)

    def assertion(
        self,
        values: dict[str, Scalar],
        move: Move | None,
        visible_writes: frozenset[str] | set[str],
        *,
        direct: bool = False,
    ) -> None:
        if not self.field_bindings:
            return
        fields = self.outputs
        if self.expression is not None:
            _, support = _support(self.expression, values)
            fields = frozenset(
                self.field_bindings[name]
                for name in support
                if name in self.field_bindings
            )
        self.checked_outputs(fields, move, visible_writes, direct=direct)


def observe_duties(engine: Engine, duties: list[Bound]) -> dict[str, DutyObservations]:
    """Allocate counters after binding, exclusively for an intent-mode search."""
    from rulebreak.graph.contract_coverage import (
        simplified_expectation,
        state_variable_names,
    )

    rows = {}
    for duty in duties:
        prop = duty.spec
        expr = simplified_expectation(engine, duty)
        fields = (
            {
                name: field_name
                for name in expr.refs
                for field_name in state_variable_names(
                    engine, duty, [name], post_only=True
                )
            }
            if prop.kind in {"invariant", "transition", "response", "reachability"}
            else {}
        )
        outputs = frozenset(fields.values())
        if prop.fields:
            outputs = frozenset(
                name for name in prop.fields if prop.weights.get(name, 1)
            )
        auxiliary = set(prop.prerequisite_actions)
        if prop.reset_action:
            auxiliary.add(prop.reset_action)
        if prop.fulfill_action:
            auxiliary.add(prop.fulfill_action)
        rows[prop.id] = DutyObservations(
            expression=expr if _branches(expr) else None,
            field_bindings=fields,
            outputs=outputs,
            auxiliary_actions=frozenset(auxiliary),
            constrains_occurrence=prop.kind == "transition"
            and not fields
            and (expr.op != "literal" or expr.value is False),
        )
    return rows

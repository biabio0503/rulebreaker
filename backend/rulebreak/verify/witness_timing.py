"""Locate an observation on its own grounded action sequence."""

from __future__ import annotations

from copy import copy

from rulebreak.engine import Step

from .semantic_checks import Checks
from .semantic_types import SemanticWitness


def first_violation(
    w: SemanticWitness,
    checks: Checks,
    steps: tuple[Step, ...],
) -> int | None:
    if w.kind in {"closed_cycle", "reachability"}:
        return None
    if w.kind == "deadlock" or not steps:
        return len(steps)
    # Use the same temporal monitor, with private counters. Re-evaluating
    # just the final predicate loses deadline, reset and prerequisite state.
    monitor = copy(checks)
    monitor.observations = None
    monitor.coverage = checks.coverage.copy()
    monitor.targets = set()
    if w.kind != "contradiction":
        monitor.checks = [b for b in checks.checks if b.spec.id == w.property_id]
    memory = list(monitor.initial_slots)
    matches = monitor.state(checks.c.initial, memory, None)
    for i in range(len(steps) + 1):
        if i:
            step = steps[i - 1]
            matches = monitor.edge(step, memory)
            if step.allowed:
                matches.extend(monitor.state(step.after, memory, step.move))
        if any(
            m.property_id == w.property_id
            and m.actor == w.actor
            and m.kind == w.kind
            and (
                w.kind != "permission"
                or (i and steps[i - 1].move == steps[-1].move and m.actual == w.actual)
            )
            for m in matches
        ):
            return i
    return None

"""Locate an observation on its own grounded action sequence."""

from __future__ import annotations

from copy import copy

from rulebreak.engine import Step

from .semantic_checks import Checks
from .semantic_types import SemanticWitness


def first_observation(
    w: SemanticWitness,
    checks: Checks,
    steps: tuple[Step, ...],
    *,
    grounded_permission: bool = True,
) -> tuple[int, SemanticWitness] | None:
    """Recheck the obligation on private monitor slots and return its earliest matching facts."""
    if w.kind in {"closed_cycle", "reachability"}:
        return None
    if w.kind == "deadlock" or not steps:
        return len(steps), w
    # Use the same temporal monitor, with private counters. Re-evaluating
    # just the final predicate loses deadline, reset and prerequisite state.
    monitor = copy(checks)
    monitor.observations = None
    monitor.coverage = checks.coverage.copy()
    monitor.targets = set()
    if w.kind != "contradiction":
        monitor.checks = [b for b in checks.checks if b.spec.id == w.property_id]
    permission = grounded_permission and any(
        b.spec.kind == "permission" and b.spec.id == w.property_id
        for b in monitor.checks
    )
    memory = list(monitor.initial_slots)
    matches = monitor.state(checks.c.initial, memory, None)
    for i in range(len(steps) + 1):
        if i:
            step = steps[i - 1]
            matches = monitor.edge(step, memory)
            if step.allowed:
                matches.extend(monitor.state(step.after, memory, step.move))
        for match in matches:
            if (match.property_id, match.actor, match.kind) != (
                w.property_id,
                w.actor,
                w.kind,
            ):
                continue
            if permission and (
                not i or steps[i - 1].move != steps[-1].move or match.actual != w.actual
            ):
                continue
            return i, match
    return None


def first_violation(
    w: SemanticWitness, checks: Checks, steps: tuple[Step, ...]
) -> int | None:
    """Locate the first matching observation, preserving the final grounded permission attempt."""
    observation = first_observation(w, checks, steps)
    return observation[0] if observation is not None else None

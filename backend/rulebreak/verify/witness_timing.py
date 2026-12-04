"""Locate an observation on its own grounded action sequence."""

from __future__ import annotations

from copy import copy

from rulebreak.engine import Step

from .board_types import precise
from .edition_attribution import observable
from .semantic_checks import Checks
from .semantic_reference import EditionCheck
from .semantic_types import SemanticWitness


def first_violation(
    w: SemanticWitness,
    checks: Checks,
    steps: tuple[Step, ...],
    edition: EditionCheck | None,
    reference_steps: tuple[Step, ...],
) -> int | None:
    if w.kind in {"closed_cycle", "reachability"}:
        return None
    if w.kind == "deadlock" or not steps:
        return len(steps)
    if edition:
        if w.kind == "permission":
            # Both editions admitted every earlier move in a product witness.
            return len(steps)
        name = w.property_id.partition(".")[2]
        field = (edition.fields if w.kind == "state" else edition.ledger).get(
            name, name
        )
        for i in range(len(steps) + 1):
            cs = steps[i - 1].after if i else edition.c.initial
            rs = reference_steps[i - 1].after if i else edition.r.initial
            cv = observable(edition.c, cs, w.actor, w.kind, field)
            rv = observable(edition.r, rs, edition.r_actor[w.actor], w.kind, name)
            if precise(cv) != precise(rv):
                return i
        return None

    # Use the same temporal monitor, with private counters. Re-evaluating
    # just the final predicate loses deadline, reset and prerequisite state.
    monitor = copy(checks)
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

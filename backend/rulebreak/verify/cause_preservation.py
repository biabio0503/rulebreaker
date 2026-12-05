"""Recheck applicability and choices over the paired original and intervened games."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace

from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Step
from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens

from .cause_catalogue import AnalysisLimit
from .cause_slice import trace_sources
from .semantic_checks import Bound, Checks, env, prefix
from .semantic_types import SemanticRequest, SemanticWitness


def _observations(
    checks: Checks, step: Step, memory: tuple[int, ...]
) -> tuple[list[SemanticWitness], tuple[int, ...]]:
    slots = list(memory)
    found = checks.edge(step, slots)
    if step.allowed:
        found.extend(checks.state(step.after, slots, step.move))
    return found, tuple(slots)


def _active(
    old: Engine,
    new: Engine,
    checks: Checks,
    left: Step,
    right: Step,
    history: tuple[int, ...],
) -> bool:
    """Keep originally exercised preconditions and non-exempt triggers in scope."""
    for bound in checks.checks:
        if bound.basis == "inferred":
            continue
        p = bound.spec
        state_duty = p.kind in {"invariant", "terminal", "response", "reachability"}
        if state_duty:
            if not left.allowed or not right.allowed:
                continue
            states = left.after, right.after
            actors = bound.players
        else:
            if left.move.actor not in bound.players or not checks.matches(p, left.move):
                continue
            if not left.allowed and p.kind != "permission":
                continue
            states = left.before, right.before
            actors = (left.move.actor,)
        for actor in actors:
            a = env(old, states[0], actor)
            b = env(new, states[1], actor)
            if not state_duty and p.action is not None:
                a.update(prefix(a, "pre_") | dict(left.move.params))
                b.update(prefix(b, "pre_") | dict(right.move.params))
            applied = bool(bound.when.evaluate(a))
            if p.kind == "response":
                pending = history[bound.offset + bound.players.index(actor)] >= 0
                if (
                    (applied or pending)
                    and not bound.exempt.evaluate(a)
                    and bound.exempt.evaluate(b)
                ):
                    return False
            if not applied:
                continue
            if not bound.when.evaluate(b):
                return False
            if p.kind == "permission" and bound.expect.evaluate(
                a
            ) != bound.expect.evaluate(b):
                return False
    return True


def fixes_observation(
    fixed: Engine,
    request: SemanticRequest,
    bound: Bound,
    witness: SemanticWitness,
    original: tuple[Step, ...],
) -> bool:
    """Re-execute the same grounded moves and require the target duty at its instant."""
    steps = fixed.replay(s.move for s in original).steps
    checks = Checks(fixed, request)
    corrected = next(b for b in checks.checks if b.spec.id == bound.spec.id)
    checks.checks = [corrected]
    memory = list(checks.initial_slots)
    found = checks.state(fixed.initial, memory, None)
    for i, (old, new) in enumerate(zip(original, steps, strict=True)):
        endpoint_permission = i == len(steps) - 1 and bound.spec.kind == "permission"
        if endpoint_permission:
            if new.allowed != witness.expected:
                return False
        elif old.allowed != new.allowed:
            return False
        before_count = checks.coverage[bound.spec.id]
        found = checks.edge(new, memory)
        if new.allowed:
            found.extend(checks.state(new.after, memory, new.move))
        if (
            i == len(steps) - 1
            and bound.spec.kind != "response"
            and checks.coverage[bound.spec.id] == before_count
        ):
            return False
    if any(
        w.actor == witness.actor and w.property_id == witness.property_id for w in found
    ):
        return False
    if bound.spec.kind in {"invariant", "terminal"}:
        state = steps[-1].after if steps else fixed.initial
        return bool(corrected.when.evaluate(env(fixed, state, witness.actor)))
    return True


@dataclass(frozen=True)
class Protection:
    golden_count: int
    progressing_controls: int


def _permits_change(
    target: str,
    violations: list[SemanticWitness],
    observation: Step,
    new: Step,
    permission: bool,
) -> bool:
    return permission and any(
        w.property_id == target
        and w.actor == new.move.actor
        and w.expected is new.allowed
        and w.actual is observation.allowed
        for w in violations
    )


def _feeds_violation(
    checks: Checks,
    original: tuple[Step, ...],
    prefixes: list[tuple[int, Path]],
    local: Step,
    history: tuple[int, ...],
    witness: SemanticWitness,
    check: Callable[[], None],
) -> bool:
    """Replay a known suffix at this position and re-slice the resulting violation."""
    for t, path in prefixes:
        if original[t].move != local.move or not local.allowed:
            continue
        trace = [local]
        issues, slots = _observations(checks, local, history)
        for recorded in original[t + 1 :]:
            check()
            after = checks.c.step(trace[-1].after, recorded.move)
            if after.allowed != recorded.allowed:
                break
            trace.append(after)
            issues, slots = _observations(checks, after, slots)
        else:
            matching = next(
                (
                    w
                    for w in issues
                    if w.property_id == witness.property_id
                    and w.actor == witness.actor
                    and w.kind == witness.kind
                ),
                None,
            )
            if matching:
                duty = next(
                    b for b in checks.checks if b.spec.id == witness.property_id
                )
                slice_ = trace_sources(checks.c, duty, matching, tuple(trace))
                if 0 in slice_.producer_steps.get(path, ()):
                    return True
    return False


def protected(
    base: Engine,
    fixed: Engine,
    request: SemanticRequest,
    witness: SemanticWitness,
    steps: tuple[Step, ...],
    prefixes: list[tuple[int, Path]],
    goldens: tuple[GoldenCase, ...],
    check: Callable[[], None],
) -> Protection | None:
    """Compare reachable choices, justify changed outputs, and exercise normal play."""
    for case in goldens:
        check()
        if not evaluate_goldens(fixed, (case,))[0].passed:
            return None
    left, right = Checks(base, request), Checks(fixed, request)
    permission = any(
        b.spec.id == witness.property_id and b.spec.kind == "permission"
        for b in left.checks
    )
    a_slots, b_slots = list(left.initial_slots), list(right.initial_slots)
    initial_issues = left.state(base.initial, a_slots, None)
    right.state(fixed.initial, b_slots, None)
    clean = not any(
        w.basis != "inferred" for w in initial_issues
    ) and not base.invariants(base.initial)
    start = (base.initial, fixed.initial, tuple(a_slots), tuple(b_slots), clean)
    queue = deque([(start, 0)])
    seen = {start}
    moves = {choice.candidate for choice in left.choices} | {
        choice.candidate for choice in right.choices
    }
    ordered_moves = sorted(moves)
    witness_edges = {(s.before, s.move) for s in steps}
    transitions = controls = 0
    original_actions: set[str] = set()
    retained_actions: set[str] = set()
    positive_golden = False
    for case in goldens:
        check()
        trace = base.replay(case.moves)
        history = tuple(a_slots)
        safe = clean
        for s in trace.steps:
            observations, history = _observations(left, s, history)
            safe &= not any(
                w.basis != "inferred" for w in observations
            ) and not base.invariants(s.after)
        if safe and any(s.allowed and s.before != s.after for s in trace.steps):
            positive_golden = True

    while queue:
        (a, b, a_history, b_history, normal), depth = queue.popleft()
        common = replace(b, revision_hash=base.compiled.digest)
        for move in ordered_moves:
            check()
            transitions += 1
            if transitions > request.bounds.transitions:
                raise AnalysisLimit("preservation_transition_limit")
            old, new = base.step(a, move), fixed.step(b, move)
            local = old if a == common else base.step(common, move)
            if "EVALUATION_ERROR" in (old.reason, new.reason, local.reason):
                return None
            old_issues, old_next = _observations(left, old, a_history)
            _, new_next = _observations(right, new, b_history)
            if old.allowed:
                original_actions.add(move.action)
            if new.allowed:
                retained_actions.add(move.action)
            if not _active(base, fixed, left, old, new, a_history):
                return None

            # The only legal decision change is the one explicitly prescribed by
            # the original permission duty for this exact grounded choice.
            if old.allowed != new.allowed and not _permits_change(
                witness.property_id, old_issues, old, new, permission
            ):
                return None
            original_at_fixed = (
                old_issues if a == common else _observations(left, local, b_history)[0]
            )
            if local.allowed != new.allowed and not _permits_change(
                witness.property_id, original_at_fixed, local, new, permission
            ):
                return None
            projected = replace(new.after, revision_hash=base.compiled.digest)
            equal = old.allowed == new.allowed and old.after == projected
            local_equal = local.allowed == new.allowed and local.after == projected
            if local_equal and local.allowed:
                local_equal = all(
                    base.terminal(local.after, player)
                    == fixed.terminal(new.after, player)
                    and base.outcome(local.after, player)
                    == fixed.outcome(new.after, player)
                    for player in base.actors
                )
            if (
                not local_equal
                and not any(
                    w.property_id == witness.property_id for w in original_at_fixed
                )
                and not _feeds_violation(
                    left, steps, prefixes, local, b_history, witness, check
                )
            ):
                return None
            # A corrected denial ends this common legal history. Candidate-only
            # continuations of corrected admissions are checked by verify_semantic.
            if not old.allowed or not new.allowed:
                continue
            normal_child = (
                normal
                and equal
                and not base.invariants(old.after)
                and not any(w.basis != "inferred" for w in old_issues)
            )
            if (
                normal_child
                and old.before != old.after
                and (a, move) not in witness_edges
            ):
                controls += 1
            child = (old.after, new.after, old_next, new_next, normal_child)
            if child not in seen:
                if depth >= request.bounds.depth or len(seen) >= request.bounds.states:
                    raise AnalysisLimit("preservation_state_or_depth_limit")
                seen.add(child)
                queue.append((child, depth + 1))
    if original_actions - retained_actions or (not positive_golden and not controls):
        return None
    return Protection(len(goldens), controls)

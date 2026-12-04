"""Check protected decisions, independent choices and progress over a repaired graph."""

from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Callable
from dataclasses import dataclass

from rulebreak.engine import Engine, State, Step
from rulebreak.verify.semantic_checks import Checks
from rulebreak.verify.semantic_types import SemanticRequest

from .semantic_contract import (
    prescribed_decision,
    prescribed_invariant_move,
    preserves_unrelated,
)
from .semantic_outcomes import protects_endings

World = tuple[State, tuple[int, ...]]


@dataclass(frozen=True)
class Preservation:
    steps: int
    progress: int
    states: int
    original_steps: int
    original_actions: frozenset[str]
    contract_steps: int
    counterfactual_steps: int
    contract_actions: frozenset[str]


def _protected_observations(
    engine: Engine, state: State, actor: str
) -> dict[str, object]:
    snapshot = engine.snapshot(state, actor)
    return {
        **{"state." + k: v for k, v in snapshot["state"].items()},
        **{"contribution." + k: v for k, v in snapshot["contribution"].items()},
        "reward": snapshot["reward"],
        "terminal": engine.terminal(state, actor),
        **({"outcome": engine.outcome(state, actor)} if engine.model.outcomes else {}),
    }


def check_preservation(
    base: Engine,
    fixed: Engine,
    request: SemanticRequest,
    expired: Callable[[], bool],
    rejected: Callable[[str], None] | None = None,
) -> Preservation | None:
    """Compare from equal physical positions so a correction cannot erase other choices."""

    def fail(reason: str) -> None:
        if rejected:
            rejected(reason)

    reference = request.mode == "reference"
    checker = None if reference else Checks(base, request)
    bound_by_id = {b.spec.id: b for b in checker.checks} if checker else {}
    local_index = tuple(fixed.local_names.index(k) for k in base.local_names)
    shared_index = tuple(fixed.shared_names.index(k) for k in base.shared_names)

    def project(state: State) -> State:
        # Auxiliary counters are invisible to the original rules and scenarios.
        return State(
            base.compiled.digest,
            tuple(state.shared[i] for i in shared_index),
            tuple(tuple(row[i] for i in local_index) for row in state.local),
            state.rewards,
            state.contributions,
        )

    required = set(request.reference_policy.required)
    exceptions = set(request.reference_policy.allowed)

    def preserved_values(a: State, b: State) -> bool:
        for actor in base.actors:
            left = _protected_observations(base, a, actor)
            right = _protected_observations(fixed, b, actor)
            for key in left:
                protected = key in exceptions or (
                    "*" not in required and key not in required
                )
                if protected and left[key] != right.get(key):
                    return False
        return True

    if reference and not preserved_values(base.initial, fixed.initial):
        fail("initial_edition_observation")
        return None
    progress = protected = transitions = 0
    moves = sorted(set(base.moves) | set(fixed.moves))
    slots = list(checker.initial_slots) if checker else []
    if checker:
        checker.state(project(fixed.initial), slots, None)
    start = (fixed.initial, tuple(slots))
    queue = deque([(start, 0)])
    seen = {start}
    reverse: dict[World, set[World]] = defaultdict(set)
    finished: set[World] = set()
    matching: dict[World, list[tuple[str, World]]] = defaultdict(list)
    previously_enabled: set[str] = set()
    still_enabled: set[str] = set()
    needs_finish = (
        fixed.model.terminal is not False
        or base.model.terminal is not False
        or bool(fixed.model.outcomes or base.model.outcomes)
    )
    contract_complete = base.initial == project(fixed.initial)
    contract_steps = 0
    counterfactual_steps = 0
    contract_actions: set[str] = set()
    ending_rules_changed = (
        base.model.outcomes != fixed.model.outcomes
        or base.model.terminal != fixed.model.terminal
    )
    while queue:
        position, depth = queue.popleft()
        current, history = position
        if expired():
            raise TimeoutError
        if all(fixed.terminal(current, actor) for actor in fixed.actors):
            finished.add(position)
        old = project(current)
        if (
            checker
            and ending_rules_changed
            and not protects_endings(checker, fixed, old, current)
        ):
            fail("unjustified_result_change")
            return None
        choices: dict[tuple[str, str, State], State] = {}
        for move in moves:
            transitions += 1
            if expired() or transitions > request.bounds.transitions:
                raise TimeoutError
            before, after = base.step(old, move), fixed.step(current, move)
            observed = project(after.after)
            same = before.allowed == after.allowed and before.after == observed
            if same and before.allowed and ending_rules_changed:
                same = all(
                    base.terminal(before.after, a) == fixed.terminal(after.after, a)
                    and base.outcome(before.after, a) == fixed.outcome(after.after, a)
                    for a in base.actors
                )
            if "EVALUATION_ERROR" in (before.reason, after.reason):
                fail("evaluation_error")
                return None
            if before.allowed:
                previously_enabled.add(move.action)
            if reference:
                if before.allowed != after.allowed and (
                    "permission" in exceptions
                    or not required.intersection({"permission", "*"})
                ):
                    fail("edition_permission_changed")
                    return None
                if (
                    before.allowed
                    and after.allowed
                    and not preserved_values(before.after, after.after)
                ):
                    fail("edition_observation_changed")
                    return None
            else:
                violations = []
                if checker:
                    slots = list(history)
                    violations.extend(checker.edge(before, slots))
                    if before.allowed:
                        violations.extend(checker.state(before.after, slots, move))
                permission_fault = any(
                    v.kind in {"permission", "action_limit"} and v.basis != "inferred"
                    for v in violations
                )
                failed_invariants = base.invariants(before.after)
                broken = bool(failed_invariants) or any(
                    v.basis != "inferred" for v in violations
                )
                if (
                    before.allowed
                    and after.allowed
                    and before.after != observed
                    and checker
                ) and not preserves_unrelated(
                    checker,
                    before,
                    observed,
                    bound_by_id,
                    violations,
                    failed_invariants,
                ):
                    fail("unrelated_observation_changed")
                    return None
                if before.allowed != after.allowed and not permission_fault:
                    fail("unjustified_permission_change")
                    return None
                if checker and not same and contract_complete:
                    authorized = any(
                        v.kind == "permission"
                        and v.expected is True
                        and v.basis != "inferred"
                        for v in violations
                    )
                    hypothetical = (
                        base.step_assuming_permission(old, move)
                        if authorized
                        and after.allowed
                        and before.reason in {"GUARD_FALSE", "ACTOR_RESTRICTED"}
                        else None
                    )
                    if (
                        hypothetical
                        and hypothetical.allowed
                        and hypothetical.after == observed
                        and all(
                            base.terminal(observed, a) == fixed.terminal(after.after, a)
                            and base.outcome(observed, a)
                            == fixed.outcome(after.after, a)
                            for a in base.actors
                        )
                    ):
                        if observed != old:
                            counterfactual_steps += 1
                            contract_actions.add(move.action)
                    elif prescribed_decision(
                        checker, before, observed, after.allowed
                    ) or (
                        request.mode == "rules"
                        and after.allowed
                        and prescribed_invariant_move(
                            checker, before, observed, violations, bound_by_id
                        )
                    ):
                        if observed != old and after.allowed:
                            contract_steps += 1
                            contract_actions.add(move.action)
                    else:
                        contract_complete = False
                if not broken and not same:
                    ending_only = (
                        before.allowed and after.allowed and before.after == observed
                    )
                    fail(
                        "unjustified_result_change"
                        if ending_only
                        else "conforming_transition_changed"
                    )
                    return None
                if (
                    broken
                    and before.allowed
                    and after.allowed
                    and before.after != old
                    and observed == old
                ):
                    fail("progressing_choice_erased")
                    return None
            if not after.allowed:
                continue
            still_enabled.add(move.action)
            if move.params and before.allowed:
                key = (move.actor, move.action, observed)
                if choices.setdefault(key, before.after) != before.after:
                    fail("distinct_targets_merged")
                    return None
            following = list(history)
            if checker:
                projected = Step(
                    old,
                    observed,
                    move,
                    True,
                    after.reason,
                    after.detail,
                    after.guard,
                    after.effects,
                )
                checker.edge(projected, following)
                checker.state(observed, following, move)
            child = (after.after, tuple(following))
            if before.allowed and same:
                protected += 1
                matching[position].append((move.action, child))
            progress += int(observed != old)
            reverse[child].add(position)
            if child not in seen:
                if depth >= request.bounds.depth or len(seen) >= request.bounds.states:
                    raise TimeoutError
                seen.add(child)
                queue.append((child, depth + 1))
    if not progress or previously_enabled - still_enabled:
        fail("gameplay_action_or_progress_lost")
        return None
    if needs_finish:
        frontier = list(finished)
        while frontier:
            if expired():
                raise TimeoutError
            incoming = reverse[frontier.pop()] - finished
            finished.update(incoming)
            frontier.extend(incoming)
        if finished != seen:
            fail("finish_unreachable")
            return None
    # A position first reached through the correction can still be compared
    # locally, but it is not evidence of an unchanged original play sequence.
    same_initial = base.initial == project(fixed.initial)
    reachable = {start} if same_initial else set()
    todo = list(reachable)
    original_actions: set[str] = set()
    original_steps = 0
    while todo:
        if expired():
            raise TimeoutError
        state = todo.pop()
        for action, child in matching.get(state, []):
            original_actions.add(action)
            original_steps += int(project(child[0]) != project(state[0]))
            if child not in reachable:
                reachable.add(child)
                todo.append(child)
    states = len(seen)
    if not same_initial and request.mode == "rules" and checker:
        from .semantic_setup_play import check_initial_play

        paired = check_initial_play(
            checker, fixed, request.bounds, states, transitions, expired, fail
        )
        if paired is None:
            return None
        contract_steps, contract_actions, paired_states = paired
        states += paired_states
        contract_complete = True
    return Preservation(
        protected,
        progress,
        states,
        original_steps,
        frozenset(original_actions),
        contract_steps if contract_complete else 0,
        counterfactual_steps if contract_complete else 0,
        frozenset(contract_actions) if contract_complete else frozenset(),
    )

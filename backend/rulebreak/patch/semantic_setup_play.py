"""Compare play from both real starts after an explicitly prescribed setup change."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

from rulebreak.dsl.expressions import Scalar
from rulebreak.engine import Engine, State
from rulebreak.verify.semantic_checks import Checks
from rulebreak.verify.semantic_types import SemanticBounds

from .semantic_setup import prescribed_start

Cell = tuple[str, str]
Values = dict[Cell, Scalar]


def _values(engine: Engine, state: State) -> Values:
    values: Values = {}
    for actor in engine.actors:
        view = engine.snapshot(state, actor)
        values.update({(actor, k): v for k, v in view["state"].items()})
        values.update({(actor, k): v for k, v in view["contribution"].items()})
        values[actor, "reward"] = view["reward"]
    return values


def _endings(engine: Engine, state: State) -> tuple[tuple[bool, str | None], ...]:
    return tuple(
        (engine.terminal(state, actor), engine.outcome(state, actor))
        for actor in engine.actors
    )


def check_initial_play(
    checker: Checks,
    fixed: Engine,
    bounds: SemanticBounds,
    states_spent: int,
    transitions_spent: int,
    expired: Callable[[], bool],
    fail: Callable[[str], None],
) -> tuple[int, set[str], int] | None:
    """Only the invariant's initial difference may persist, shrink, or disappear.

    Traverse the reachable product from the two actual setups. Check every grounded
    choice and the full physical and derived outcome for every actor. Once two
    values agree they must agree forever on that play. An ordinary move counts as
    independent evidence only when it advances another, matching observation.
    """
    base = checker.c
    start = base.initial, fixed.initial
    original, corrected = _values(base, start[0]), _values(fixed, start[1])
    if original.keys() != corrected.keys():
        fail("unprescribed_initial_observation")
        return None
    prescribed: dict[Cell, set[Scalar]] = {}
    for duty in checker.checks:
        for actor in duty.players:
            if expired():
                raise TimeoutError
            resolved = prescribed_start(base, duty, actor)
            if resolved:
                name, value = resolved
                for seat in base.actors if name in base.shared_names else (actor,):
                    prescribed.setdefault((seat, name), set()).add(value)
    changed = {k for k in original if original[k] != corrected[k]}
    if not all(prescribed.get(k) == {corrected[k]} for k in changed):
        fail("unprescribed_initial_observation")
        return None
    if _endings(base, start[0]) != _endings(fixed, start[1]):
        fail("original_setup_play_changed")
        return None
    moves = sorted(set(base.moves) | set(fixed.moves))
    normal = set(base.model.normal_actions)
    actions: set[str] = set()
    steps = 0
    queue = deque([(start, 0)])
    seen = {start}
    if states_spent + len(seen) > bounds.states:
        raise TimeoutError
    while queue:
        if expired():
            raise TimeoutError
        (left, right), depth = queue.popleft()
        before, revised = _values(base, left), _values(fixed, right)
        for move in moves:
            transitions_spent += 1
            if expired() or transitions_spent > bounds.transitions:
                raise TimeoutError
            a, b = base.step(left, move), fixed.step(right, move)
            if a.allowed != b.allowed or "EVALUATION_ERROR" in (a.reason, b.reason):
                fail("original_setup_play_changed")
                return None
            if not a.allowed:
                continue
            after, updated = _values(base, a.after), _values(fixed, b.after)
            if any(
                after[k] != updated[k]
                and (after[k] != before[k] or updated[k] != revised[k])
                for k in after
            ) or _endings(base, a.after) != _endings(fixed, b.after):
                fail("original_setup_play_changed")
                return None
            if move.action in normal and any(
                before[k] == revised[k] and before[k] != after[k] for k in before
            ):
                steps += 1
                actions.add(move.action)
            child = a.after, b.after
            if child not in seen:
                if depth >= bounds.depth or len(seen) + states_spent >= bounds.states:
                    raise TimeoutError
                seen.add(child)
                queue.append((child, depth + 1))
    return steps, actions, len(seen)

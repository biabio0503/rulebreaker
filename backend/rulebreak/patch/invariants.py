"""Compare invariant failures on identical action words in two revisions."""

from collections import deque
from collections.abc import Callable

from rulebreak.engine import Engine, State
from rulebreak.search import Hunt


def new_violations(
    base: Engine,
    candidate: Engine,
    original: Hunt,
    repaired: Hunt,
    expired: Callable[[], bool],
) -> tuple[set[str], str | None]:
    """Explore paired states only when the same constraint fails in both runs.

    A missing original state means the candidate admitted an action word which
    the original did not. Reaching a pair by its shortest prefix subsumes its
    future suffixes under a maximum-depth bound.
    """
    observed = set(repaired.violations)
    extra = observed - set(original.violations)
    if extra == observed:
        return extra, None
    root: tuple[State | None, State] = (base.initial, candidate.initial)
    seen = {root}
    queue = deque([(root, 0)])
    while queue:
        (left, right), depth = queue.popleft()
        try:
            failures = set(candidate.invariants(right)) - extra
            if failures:
                extra.update(
                    failures - set(base.invariants(left) if left is not None else ())
                )
        except ValueError:
            return extra, "PREDICATE_ERROR"
        if extra == observed:
            break
        if depth == original.bounds.depth:
            continue
        for move in candidate.moves:
            if expired():
                return extra, "TIMEOUT"
            next_candidate = candidate.step(right, move)
            if not next_candidate.allowed:
                continue
            previous = base.step(left, move) if left is not None else None
            key = (
                previous.after if previous and previous.allowed else None,
                next_candidate.after,
            )
            if key in seen:
                continue
            if len(seen) >= original.bounds.max_states:
                return extra, "INVARIANT_STATE_LIMIT"
            seen.add(key)
            queue.append((key, depth + 1))
    return extra, None

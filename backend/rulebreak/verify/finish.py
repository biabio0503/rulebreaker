"""Check if a completed game remains reachable from every reachable position."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Callable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import TypeVar

from rulebreak.engine import Engine, Move, State
from rulebreak.search import Bounds

Node = TypeVar("Node")


def predecessors(
    reverse: Mapping[Node, AbstractSet[Node]],
    seeds: set[Node],
    check_time: Callable[[], None],
) -> set[Node]:
    """Return states with a path to any seed, respecting interruption."""
    seen = set(seeds)
    queue = list(seeds)
    while queue:
        check_time()
        new = reverse.get(queue.pop(), set()) - seen
        seen.update(new)
        queue.extend(new)
    return seen


@dataclass(frozen=True)
class FinishCheck:
    status: str
    reason: str
    visited: int
    trapped: int = 0
    moves: tuple[Move, ...] = ()


def check_finish(
    engine: Engine, bounds: Bounds, *, cancelled: Callable[[], bool] | None = None
) -> FinishCheck:
    """Reverse-reach finals and unknown frontier separately; only closed states refute."""
    deadline = time.monotonic() + bounds.timeout_s

    def expired() -> bool:
        return (cancelled is not None and cancelled()) or time.monotonic() >= deadline

    start = engine.initial
    parents: dict[State, tuple[State, Move] | None] = {start: None}
    todo = deque([(start, 0)])
    ends: set[State] = set()
    frontier: set[State] = set()
    reverse: dict[State, set[State]] = defaultdict(set)
    arcs = 0
    try:
        while todo:
            s, depth = todo.popleft()
            if expired():
                return FinishCheck("INCONCLUSIVE", "interrupted", len(parents))
            if all(engine.terminal(s, a) for a in engine.actors):
                ends.add(s)
                continue
            if depth == bounds.depth:
                frontier.add(s)
                continue
            for m in engine.moves:
                if expired():
                    return FinishCheck("INCONCLUSIVE", "interrupted", len(parents))
                step = engine.step(s, m)
                if step.reason == "EVALUATION_ERROR":
                    return FinishCheck("INCONCLUSIVE", "predicate_error", len(parents))
                if not step.allowed:
                    continue
                child = step.after
                if s not in reverse[child]:
                    arcs += 1
                    if arcs > 250000:
                        return FinishCheck("INCONCLUSIVE", "edge_limit", len(parents))
                    reverse[child].add(s)
                if child not in parents:
                    if len(parents) >= bounds.max_states:
                        return FinishCheck("INCONCLUSIVE", "state_limit", len(parents))
                    parents[child] = (s, m)
                    todo.append((child, depth + 1))
    except ValueError:
        return FinishCheck("INCONCLUSIVE", "predicate_error", len(parents))

    def check_time() -> None:
        if expired():
            raise TimeoutError

    try:
        may_finish = predecessors(reverse, ends, check_time)
        unknown = predecessors(reverse, frontier, check_time)
    except TimeoutError:
        return FinishCheck("INCONCLUSIVE", "interrupted", len(parents))
    trapped = parents.keys() - may_finish - unknown
    if trapped:
        entry = next(s for s in parents if s in trapped)
        path = []
        while (parent := parents[entry]) is not None:
            entry, move = parent
            path.append(move)
        return FinishCheck(
            "CONFIRMED",
            "terminal_unreachable",
            len(parents),
            len(trapped),
            tuple(reversed(path)),
        )
    if frontier:
        return FinishCheck("BOUNDED_NO_FINDING", "depth_limit", len(parents))
    return FinishCheck("PROVEN", "all_reachable_positions_can_finish", len(parents))

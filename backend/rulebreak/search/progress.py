"""Replayable progress observations for models that declare a terminal condition."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from rulebreak.engine import Move, State


@dataclass(frozen=True, slots=True)
class ProgressFinding:
    kind: Literal["deadlock", "closed_cycle"]
    rule: str
    moves: tuple[Move, ...]
    locations: tuple[str, ...]
    loop_start: int | None = None


@dataclass(frozen=True, slots=True)
class ForcedEdge:
    after: State
    move: Move
    prefix: tuple[Move, ...]


def forced_cycle(
    edges: dict[State, ForcedEdge], depth: int, interrupted: Callable[[], bool]
) -> ProgressFinding | None:
    """Find a replayable closed cycle in the fully examined, single-successor graph.

    Multiple moves can realize the same successor. Any possible exit makes that
    state ineligible. The prefix must fit together with one lap in the requested
    depth. A horizon or an unexamined state can never close a cycle.
    """
    done: set[State] = set()
    best: ProgressFinding | None = None
    for start in edges:
        if interrupted():
            break
        path: dict[State, int] = {}
        state = start
        while state in edges and state not in done and state not in path:
            if interrupted():
                return best
            path[state] = len(path)
            state = edges[state].after
        if state in path:
            ring = list(path)[path[state] :]
            first = min(
                range(len(ring)),
                key=lambda i: (len(edges[ring[i]].prefix), edges[ring[i]].prefix),
            )
            entry = edges[ring[first]].prefix
            if len(entry) + len(ring) <= depth:
                lap = tuple(edges[s].move for s in ring[first:] + ring[:first])
                word = (*entry, *lap)
                if best is None or (len(word), word) < (len(best.moves), best.moves):
                    best = ProgressFinding(
                        "closed_cycle",
                        "terminal",
                        word,
                        tuple(sorted({f"actions.{m.action}.effects" for m in lap})),
                        len(entry),
                    )
        done.update(path)
    return best

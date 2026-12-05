"""Verify finite board-game behavior against explicit user intent."""

from __future__ import annotations

import json
from collections import deque
from collections.abc import Callable
from time import monotonic

from rulebreak.dsl.compiler import Compiled
from rulebreak.engine import Engine, Move

from .board_intent import IntentCheck
from .board_types import (
    BoardMove,
    BoardRequest,
    BoardResult,
    Choice,
    Status,
    Witness,
    World,
    move_key,
)

__all__ = [
    "BoardRequest",
    "BoardResult",
    "Witness",
    "replay_board_witness",
    "verify_board",
]


def _check(candidate: Compiled, request: BoardRequest) -> tuple[IntentCheck, World]:
    engine = Engine(candidate)
    return IntentCheck(engine, request.properties), (engine.initial, ())


def _attach(check: IntentCheck, witness: Witness, path: list[Choice]) -> Witness:
    locations = witness.locations
    if witness.kind in {"invariant", "transition"}:
        locations = check.value_locations(witness, [ch.candidate for ch in path])
    return witness.model_copy(
        update={
            "locations": locations,
            "moves": [BoardMove.of(ch.candidate) for ch in path],
        }
    )


def _path(
    parents: dict[World, tuple[World, Choice] | None], world: World
) -> list[Choice]:
    path = []
    while (parent := parents[world]) is not None:
        world, choice = parent
        path.append(choice)
    return path[::-1]


def verify_board(
    candidate: Compiled,
    request: BoardRequest,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> BoardResult:
    """Search the reachable product breadth-first with auditable completeness and coverage."""
    deadline = monotonic() + request.bounds.seconds
    states = transitions = 0
    coverage: dict[str, int] = {}

    def result(
        status: Status, reason: str, witness: Witness | None = None
    ) -> BoardResult:
        return BoardResult(
            mode=request.mode,
            status=status,
            reason=reason,
            candidate_hash=candidate.digest,
            bounds=request.bounds,
            states=states,
            transitions=transitions,
            coverage=coverage,
            witness=witness,
        )

    def interrupted() -> str | None:
        if cancelled and cancelled():
            return "cancelled"
        if monotonic() >= deadline:
            return "timeout"
        return None

    try:
        if reason := interrupted():
            return result("INCONCLUSIVE", reason)
        check, initial = _check(candidate, request)
        coverage = check.coverage
        states = 1
        if reason := interrupted():
            return result("INCONCLUSIVE", reason)
        initial, witness = check.arrive(initial, None)
        parents: dict[World, tuple[World, Choice] | None] = {initial: None}
        if witness:
            return result(
                "CONFIRMED", "replayed_initial_state", _attach(check, witness, [])
            )
        queue = deque([(initial, 0)])
        horizon = False
        stalled = False
        while queue:
            world, depth = queue.popleft()
            if reason := interrupted():
                return result("INCONCLUSIVE", reason)
            if depth == request.bounds.depth:
                horizon = True
                continue
            legal = False
            for choice in check.choices:
                if reason := interrupted():
                    return result("INCONCLUSIVE", reason)
                transitions += 1
                successor, witness = check.edge(world, choice)
                if witness:
                    return result(
                        "CONFIRMED",
                        "reachable_counterexample",
                        _attach(check, witness, [*_path(parents, world), choice]),
                    )
                legal |= successor is not None
                if successor is not None and successor not in parents:
                    if states >= request.bounds.states:
                        return result("INCONCLUSIVE", "state_limit")
                    parents[successor] = (world, choice)
                    states += 1
                    queue.append((successor, depth + 1))
            if not legal and any(age >= 0 for age in world[1]):
                stalled = True
        if stalled:
            return result("INCONCLUSIVE", "pending_without_legal_successor")
        if not all(coverage.values()):
            return result("INCONCLUSIVE", "unexercised_property")
        if horizon:
            return result("BOUNDED_NO_FINDING", "depth_limit")
        return result("PROVEN", "reachable_state_space_exhausted")
    except ValueError as error:
        return result("INCONCLUSIVE", str(error))


def replay_board_witness(
    candidate: Compiled,
    request: BoardRequest,
    witness: Witness,
) -> bool:
    """Re-evaluate a claimed witness along its exact path and compare all evidence."""
    if len(witness.moves) > request.bounds.depth:
        return False
    try:
        check, world = _check(candidate, request)
        world, found = check.arrive(world, None)
        path: list[Choice] = []
        choices = {move_key(ch.candidate): ch for ch in check.choices}
        for move in witness.moves:
            if found:
                return False
            choice = choices.get(
                move_key(Move(move.actor, move.action, tuple(move.params.items())))
            )
            if choice is None:
                return False
            path.append(choice)
            successor, found = check.edge(world, choice)
            if successor is None and found is None:
                return False
            if successor is not None:
                world = successor
        return found is not None and json.dumps(
            _attach(check, found, path).model_dump(), sort_keys=True
        ) == json.dumps(witness.model_dump(), sort_keys=True)
    except ValueError:
        return False

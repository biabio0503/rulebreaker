"""Validate small executable edits against an independently supplied specification."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, replace
from itertools import combinations

from rulebreak.dsl.compiler import Compiled, CompileError, compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt
from rulebreak.verify.board import BoardRequest, verify_board
from rulebreak.verify.board_intent import IntentCheck
from rulebreak.verify.board_types import Choice

from .intent import intent_edits
from .mutations import Edit, materialize
from .scenarios import GoldenCase, evaluate_goldens


@dataclass(frozen=True)
class ComparedPatch:
    digest: str
    source: str
    edits: tuple[Edit, ...]
    progress_moves: int
    protected_steps: int
    visited: int
    verification: str
    reason: str


@dataclass(frozen=True)
class ComparedRepair:
    status: str
    attempted: int = 0
    candidates: tuple[ComparedPatch, ...] = ()


def _playable(engine: Engine, bounds: Bounds, deadline: float) -> int:
    """Count state-changing legal moves and require a reachable declared finish."""
    queue = deque([(engine.initial, 0)])
    seen = {engine.initial}
    progress = 0
    finish = False
    terminal = engine.compiled.expressions[("terminal",)]
    required = (
        bool(engine.model.outcomes)
        or bool(terminal.refs)
        or bool(terminal.evaluate({}))
    )
    while queue:
        state, depth = queue.popleft()
        finish |= all(engine.terminal(state, a) for a in engine.actors)
        if progress and (finish or not required):
            return progress
        if depth >= bounds.depth:
            continue
        for move in engine.moves:
            if time.monotonic() >= deadline:
                raise TimeoutError
            step = engine.step(state, move)
            if step.allowed and step.after != state:
                progress += 1
                if step.after not in seen:
                    if len(seen) >= bounds.max_states:
                        return 0
                    seen.add(step.after)
                    queue.append((step.after, depth + 1))
    return 0


def _preserve_intent(
    original: Engine, fixed: Engine, request: BoardRequest, deadline: float
) -> int | None:
    """Compare every previously conforming transition on the candidate's reachable boards."""
    immediate = [p for p in request.properties if p.kind != "response"]
    check = IntentCheck(original, immediate)
    seen = {fixed.initial}
    queue = deque([(fixed.initial, 0)])
    kept = 0
    while queue:
        state, depth = queue.popleft()
        if depth >= request.bounds.depth:
            continue
        old = replace(state, revision_hash=original.compiled.digest)
        for m in fixed.moves:
            if time.monotonic() >= deadline:
                return None
            _, violation = check.edge((old, ()), Choice(m))
            new_step = fixed.step(state, m)
            if violation is None:
                step = original.step(old, m)
                equivalent = (
                    step.allowed == new_step.allowed
                    and replace(step.after, revision_hash=fixed.compiled.digest)
                    == new_step.after
                )
                if not equivalent:
                    return None
                kept += int(step.allowed)
            if new_step.allowed and new_step.after not in seen:
                if len(seen) >= request.bounds.states:
                    return None
                seen.add(new_step.after)
                queue.append((new_step.after, depth + 1))
    return kept


def repair_against(
    base: Compiled,
    request: BoardRequest,
    goldens: tuple[GoldenCase, ...] = (),
) -> ComparedRepair:
    """Verify small edits against the supplied intent."""
    deadline = time.monotonic() + min(6.0, request.bounds.seconds)

    def expired() -> bool:
        return time.monotonic() >= deadline

    baseline = verify_board(base, request, cancelled=expired)
    if baseline.status != "CONFIRMED":
        return ComparedRepair(
            "NO_WITNESS" if baseline.status == "PROVEN" else baseline.status
        )
    tree = base.model.model_dump(by_alias=True, exclude_none=True)
    edits = list(
        intent_edits(
            base, request, baseline.witness.property_id if baseline.witness else None
        )
    )
    if len(edits) > 64:
        return ComparedRepair("EDIT_LIMIT")
    count = 0
    bounds = Bounds(request.bounds.depth, request.bounds.states, request.bounds.seconds)
    candidates: list[ComparedPatch] = []
    incomplete = False
    for size in range(1, min(4, len(edits)) + 1):
        for chosen in combinations(edits, size):
            if expired() or count >= 32:
                return ComparedRepair("BUDGET_LIMIT", count, tuple(candidates))
            count += 1
            source, changed = materialize(tree, chosen)
            try:
                model = compile_model(source)
            except CompileError:
                continue
            engine = Engine(model)
            if not all(row.passed for row in evaluate_goldens(engine, goldens)):
                continue
            verified = verify_board(model, request, cancelled=expired)
            if verified.status not in {"PROVEN", "BOUNDED_NO_FINDING"}:
                incomplete |= verified.status == "INCONCLUSIVE"
                continue
            fresh = run_hunt(engine, bounds, cancelled=expired)
            if (
                fresh.status != "COMPLETE"
                or fresh.violations
                or fresh.progress_findings
                or fresh.pairs
            ):
                incomplete |= fresh.status != "COMPLETE"
                continue
            try:
                progress = _playable(engine, bounds, deadline)
            except (TimeoutError, ValueError):
                return ComparedRepair("INCONCLUSIVE", count, tuple(candidates))
            if progress:
                protected = _preserve_intent(Engine(base), engine, request, deadline)
                if protected is None:
                    continue
                candidates.append(
                    ComparedPatch(
                        model.digest,
                        source,
                        changed,
                        progress,
                        protected,
                        verified.states,
                        verified.status,
                        verified.reason,
                    )
                )
        if candidates:
            return ComparedRepair("CANDIDATES", count, tuple(candidates))
    if incomplete or expired():
        return ComparedRepair("INCONCLUSIVE", count)
    return ComparedRepair("NO_VERIFIED_CANDIDATE", count)

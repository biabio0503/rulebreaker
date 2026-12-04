"""Derive one-assignment repairs from explicit model equalities and replay them."""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace

from rulebreak.dsl.compiler import Compiled, CompileError, compile_model
from rulebreak.dsl.expressions import Expr
from rulebreak.dsl.schema import SetEffect
from rulebreak.engine import Engine, Move, State
from rulebreak.search import Hunt, run_hunt
from rulebreak.verify.finish import check_finish

from .mutations import Edit, materialize
from .scenarios import GoldenCase, evaluate_goldens


@dataclass(frozen=True)
class BoardCandidate:
    source: str
    digest: str
    rule: str
    edit: Edit
    progress_moves: int
    protected_steps: int
    visited: int


@dataclass(frozen=True)
class BoardRepairs:
    status: str
    candidates: tuple[BoardCandidate, ...] = ()
    attempted: int = 0


def _formula(expr: Expr, writes: dict[str, str]) -> str | None:
    if expr.op == "name":
        return writes.get(str(expr.value), str(expr.value))
    if expr.op == "literal":
        if type(expr.value) is bool:
            return str(expr.value).lower()
        return repr(expr.value)
    parts = [_formula(c, writes) for c in expr.children]
    if any(p is None for p in parts):
        return None
    if expr.op == "neg":
        return f"(-{parts[0]})"
    if expr.op == "not":
        return f"(not {parts[0]})"
    if expr.op in {"and", "or"}:
        return "(" + f" {expr.op} ".join(str(p) for p in parts) + ")"
    comparisons = {"eq": "==", "ne": "!=", "ge": ">=", "gt": ">", "le": "<=", "lt": "<"}
    if expr.op in comparisons:
        return f"({parts[0]} {comparisons[expr.op]} {parts[1]})"
    if expr.op in {"add", "sub"}:
        symbol = "+" if expr.op == "add" else "-"
        return f"({parts[0]} {symbol} {parts[1]})"
    return None


def _solve(node: Expr, target: str, rhs: str, writes: dict[str, str]) -> str | None:
    """Isolate one post-state variable; other symbols denote simultaneous post-values."""
    if node.op == "name" and node.value == target:
        return rhs
    if node.op == "neg":
        return _solve(node.children[0], target, f"(-{rhs})", writes)
    if node.op not in {"add", "sub"}:
        return None
    left, right = node.children
    if (target in left.refs) == (target in right.refs):
        return None
    if target in left.refs:
        known = _formula(right, writes)
        if known is None:
            return None
        op = "-" if node.op == "add" else "+"
        return _solve(left, target, f"({rhs} {op} {known})", writes)
    known = _formula(left, writes)
    if known is None:
        return None
    value = f"({rhs} - {known})" if node.op == "add" else f"({known} - {rhs})"
    return _solve(right, target, value, writes)


def _edits(engine: Engine, word: tuple[Move, ...], rule: str) -> Iterator[Edit]:
    if not word:
        return
    expr = engine.compiled.expressions[("invariants", int(rule.rsplit(".", 1)[1]))]
    move = word[-1]
    index = next(i for i, a in enumerate(engine.model.actions) if a.id == move.action)
    action = engine.model.actions[index]
    writes: dict[str, str] = {}
    setters: dict[str, int] = {}
    fired = engine.replay(word).steps[-1].effects
    branches: dict[str, str] = {}
    for j, effect in enumerate(action.effects):
        if isinstance(effect, SetEffect) and effect.set in expr.refs:
            path = ("actions", index, "effects", j)
            setters[effect.set] = j
            cond = engine.compiled.expressions[(*path, "if")]
            if cond.refs:
                predicate = _formula(cond, {})
                if predicate is None:
                    return
                branches[effect.set] = (
                    predicate if fired[j].fired else f"(not ({predicate}))"
                )
            if not fired[j].fired:
                continue  # The pre-state value survives on this branch.
            value = _formula(engine.compiled.expressions[(*path, "value")], {})
            if value is None:
                return
            writes[effect.set] = value
    branch = " and ".join(f"({test})" for test in dict.fromkeys(branches.values()))
    formula = _formula(expr, writes)
    guard = _formula(engine.compiled.expressions[("actions", index, "guard")], {})
    if (
        writes
        and not branches
        and formula is not None
        and guard is not None
        and expr.refs <= engine.model.state.keys()
    ):
        # A conditional effect describes a player's accepted choice; an
        # invariant alone does not authorize removing that choice.
        yield Edit(
            ("actions", index, "guard"), action.guard, f"({guard}) and ({formula})", 1
        )
    if expr.op != "eq":
        return
    for target in sorted(expr.refs & engine.model.state.keys()):
        left, right = expr.children
        if target not in left.refs:
            left, right = right, left
        rhs = _formula(right, writes)
        if rhs is None or target in right.refs:
            continue
        formula = _solve(left, target, rhs, writes)
        if formula is None:
            continue
        prefix = ("actions", index, "effects")
        if target in setters:
            # An existing assignment cannot be specialized by appending another
            # writer. Its current condition must cover just the observed branch.
            if target not in writes or branches.keys() - {target}:
                continue
            j = setters[target]
            effect = action.effects[j]
            assert isinstance(effect, SetEffect)
            yield Edit((*prefix, j, "value"), effect.value, formula, 1)
        elif len(action.effects) < 64:
            assignment = {"set": target, "value": formula}
            if branch:
                assignment["if"] = branch
            yield Edit(
                (*prefix, len(action.effects)),
                None,
                assignment,
                1,
            )


def _check_play(
    base: Engine,
    fixed: Engine,
    baseline: Hunt,
    expired: Callable[[], bool],
    guarded: str | None,
) -> tuple[int, int] | None:
    """Compare all previously consistent moves from each reached candidate position."""
    queue = deque([(fixed.initial, 0)])
    seen = {fixed.initial}
    progress = protected = 0
    terminal = fixed.compiled.expressions[("terminal",)]
    needs_finish = (
        bool(fixed.model.outcomes) or bool(terminal.refs) or bool(terminal.evaluate({}))
    )
    finished = False
    guarded_played = False
    while queue:
        state, depth = queue.popleft()
        finished |= all(fixed.terminal(state, a) for a in fixed.actors)
        if depth >= baseline.bounds.depth:
            continue
        original = replace(state, revision_hash=base.compiled.digest)
        parameter_outcomes: dict[tuple[str, str, State], State] = {}
        for move in fixed.moves:
            if expired():
                raise TimeoutError
            old = base.step(original, move)
            new = fixed.step(state, move)
            if "EVALUATION_ERROR" in (old.reason, new.reason):
                return None
            if old.allowed != new.allowed:
                if (
                    old.allowed
                    and move.action == guarded
                    and base.invariants(old.after)
                ):
                    continue
                return None
            if not new.allowed:
                continue
            if move.params:
                # At this position two parameter choices with distinct original
                # outcomes must still give the player distinct outcomes.
                key = (move.actor, move.action, new.after)
                if parameter_outcomes.setdefault(key, old.after) != old.after:
                    return None
            same = replace(old.after, revision_hash=fixed.compiled.digest) == new.after
            if not base.invariants(old.after):
                if not same:
                    return None
                protected += 1
            if new.after != state:
                progress += 1
                guarded_played |= move.action == guarded
            elif old.after != original and not same:
                return None
            if new.after not in seen:
                if len(seen) >= baseline.bounds.max_states:
                    return None
                seen.add(new.after)
                queue.append((new.after, depth + 1))
    if (
        not progress
        or (needs_finish and not finished)
        or (guarded and not guarded_played)
    ):
        return None
    if needs_finish and check_finish(
        fixed, baseline.bounds, cancelled=expired
    ).status not in {"PROVEN", "BOUNDED_NO_FINDING"}:
        return None
    return progress, protected


def repair_board(
    base: Compiled,
    baseline: Hunt,
    *,
    goldens: tuple[GoldenCase, ...] = (),
    max_candidates: int = 16,
    timeout_s: float = 3.0,
) -> BoardRepairs:
    """Propose edits only under a declared equality; require bounded behavioral checks."""
    if baseline.revision_hash != base.digest:
        raise ValueError("Baseline and model revisions differ.")
    if not 1 <= max_candidates <= 100 or not 0 < timeout_s <= 60:
        raise ValueError("Repair budget is outside the supported range.")
    if baseline.status != "COMPLETE":
        return BoardRepairs("INCOMPLETE_SEARCH")
    if not baseline.violations:
        return BoardRepairs("NO_WITNESS")
    engine = Engine(base)
    tree = engine.model.model_dump(by_alias=True, exclude_unset=True, exclude_none=True)
    candidates: list[BoardCandidate] = []
    deadline = time.monotonic() + timeout_s
    seen = {base.digest}
    attempts = 0

    def expired() -> bool:
        return time.monotonic() >= deadline

    try:
        for rule, word in baseline.violations.items():
            for edit in _edits(engine, word, rule):
                if expired() or attempts >= max_candidates:
                    return BoardRepairs("BUDGET_LIMIT", tuple(candidates), attempts)
                source, _ = materialize(tree, (edit,))
                try:
                    model = compile_model(source)
                except CompileError:
                    continue
                if model.digest in seen:
                    continue
                seen.add(model.digest)
                attempts += 1
                fixed = Engine(model)
                replay = fixed.replay(word)
                guarded = word[-1].action if edit.path[-1] == "guard" else None
                prefix = replay.steps[:-1] if guarded else replay.steps
                if not all(s.allowed for s in prefix) or fixed.invariants(replay.final):
                    continue
                if not all(row.passed for row in evaluate_goldens(fixed, goldens)):
                    continue
                fresh = run_hunt(fixed, baseline.bounds, cancelled=expired)
                if (
                    fresh.status != "COMPLETE"
                    or fresh.violations
                    or fresh.progress_findings
                    or fresh.pairs
                ):
                    continue
                checked = _check_play(engine, fixed, baseline, expired, guarded)
                if checked:
                    candidates.append(
                        BoardCandidate(
                            source, model.digest, rule, edit, *checked, fresh.visited
                        )
                    )
    except TimeoutError:
        return BoardRepairs("BUDGET_LIMIT", tuple(candidates), attempts)
    if expired():
        return BoardRepairs("BUDGET_LIMIT", tuple(candidates), attempts)
    return BoardRepairs(
        "CANDIDATES" if candidates else "NO_VERIFIED_CANDIDATE",
        tuple(candidates),
        attempts,
    )

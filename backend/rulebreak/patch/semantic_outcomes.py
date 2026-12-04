"""Check changes to derived player results at the same physical position."""

from __future__ import annotations

from collections.abc import Iterator

from rulebreak.dsl.schema import ResultKind
from rulebreak.engine import Engine, State
from rulebreak.verify.semantic_checks import Bound, Checks, env

from .mutations import Edit


def outcome_edits(engine: Engine, bound: Bound, state: State) -> Iterator[Edit]:
    """Try only result literals on the winning clause that actually fired."""
    if bound.spec.kind != "invariant" or "game_result" not in bound.expect.refs:
        return
    if (
        "game_result" in engine.model.state
        or "game_result" in engine.contribution_names
    ):
        return
    reached = engine.winning_rule(state)
    if reached is None:
        return
    index, _ = reached
    old = engine.model.outcomes[index].result
    values: tuple[ResultKind, ...] = ("win", "loss", "draw")
    for value in values:
        if value != old:
            yield Edit(("outcomes", index, "result"), old, value, 1)


def protects_endings(checker: Checks, fixed: Engine, old: State, new: State) -> bool:
    """Require positive, actor-specific evidence for a changed terminal/result rule."""
    base = checker.c
    for actor in base.actors:
        before, after = base.outcome(old, actor), fixed.outcome(new, actor)
        was_terminal, terminal = base.terminal(old, actor), fixed.terminal(new, actor)
        if before == after and was_terminal == terminal:
            continue
        view = env(base, old, actor)
        # A condition on the old result cannot authorize a patch that disables it.
        applicable = [
            b
            for b in checker.checks
            if b.basis in {"explicit", "intent"}
            and b.spec.kind in {"invariant", "terminal"}
            and actor in b.players
            and "game_result" not in b.when.refs
            and b.when.evaluate(view)
        ]
        if before != after:
            if (
                "game_result" in base.model.state
                or "game_result" in base.contribution_names
            ):
                return False
            duties = [
                b
                for b in applicable
                if b.spec.kind == "invariant" and "game_result" in b.expect.refs
            ]
            results = {
                value
                for value in ("undecided", "win", "loss", "draw")
                if all(b.expect.evaluate(view | {"game_result": value}) for b in duties)
            }
            if results != {after or "undecided"}:
                return False
        newly_decided = terminal and after is not None and before != after
        if (
            was_terminal != terminal
            and not newly_decided
            and not any(
                b.spec.kind == "terminal" and b.expect.evaluate(view) == terminal
                for b in applicable
            )
        ):
            return False
    return True

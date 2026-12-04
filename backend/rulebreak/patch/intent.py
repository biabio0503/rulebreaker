"""Translate independently stated pre/post obligations into local executable edits."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.schema import Expression, SetEffect
from rulebreak.engine import Engine
from rulebreak.verify.board import BoardRequest
from rulebreak.verify.board_intent import IntentCheck

from .board import _formula
from .mutations import Edit


def _source(value: Expression) -> str:
    return str(value).lower() if type(value) is bool else str(value)


def intent_edits(
    base: Compiled, request: BoardRequest, property_id: str | None
) -> Iterator[Edit]:
    """Use scope and scalar types from the same safe compiler used in verification."""
    engine = Engine(base)
    check = IntentCheck(engine, request.properties)
    active = [p for group in check.edges.values() for p in group]
    for prop in active + check.states:
        p = prop.source
        if p.id != property_id or p.params:
            continue
        if p.kind == "terminal" and p.actor is None and p.when is True:
            yield Edit(("terminal",), engine.model.terminal, p.expect, 1)
        if p.action is None:
            continue
        for i, action in enumerate(engine.model.actions):
            if p.action != action.id or (
                p.actor and list(action.actors or engine.actors) != [p.actor]
            ):
                continue
            pre = {
                f"pre_{k}": k
                for k in engine.model.state.keys()
                | engine.model.contribution.keys()
                | {"reward"}
            }
            if p.kind == "permission":
                needed = _formula(prop.expect, pre)
                when = _formula(prop.when, pre)
                if needed is not None and when is not None:
                    guard = (
                        needed
                        if p.when is True
                        else f"(({when}) and ({needed})) or ((not ({when})) and ({_source(action.guard)}))"
                    )
                    yield Edit(("actions", i, "guard"), action.guard, guard, 1)
                continue
            if p.kind != "transition" or prop.expect.op != "eq" or p.when is not True:
                continue
            for lhs, rhs in [prop.expect.children, prop.expect.children[::-1]]:
                target = str(lhs.value).removeprefix("post_")
                if (
                    lhs.op != "name"
                    or not str(lhs.value).startswith("post_")
                    or target not in engine.model.state
                ):
                    continue
                if rhs.refs - (pre.keys() | action.params.keys()):
                    continue
                value = _formula(rhs, pre)
                if value is None:
                    continue
                for j, effect in enumerate(action.effects):
                    if isinstance(effect, SetEffect) and effect.set == target:
                        if effect.when is True:
                            yield Edit(
                                ("actions", i, "effects", j, "value"),
                                effect.value,
                                value,
                                1,
                            )
                        break
                else:
                    added: dict[str, Any] = {"set": target, "value": value}
                    yield Edit(
                        ("actions", i, "effects", len(action.effects)), None, added, 1
                    )

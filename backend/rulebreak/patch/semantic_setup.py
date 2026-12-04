"""Infer a starting-value correction from an active, explicit invariant."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import Range
from rulebreak.engine import Engine
from rulebreak.verify.semantic_checks import Bound, env

from .mutations import Edit
from .semantic_outputs import conjuncts, finite_domain


def _options(
    engine: Engine, duty: Bound, name: str, view: dict[str, Scalar]
) -> Sequence[Scalar] | None:
    _, values = finite_domain(engine, name)
    if values:
        return values
    # Intersect direct integer comparisons before enumerating a wide domain.
    domain = engine.model.state.get(name) or (
        engine.model.reward if name == "reward" else engine.model.contribution[name]
    )
    if not isinstance(domain, Range):
        return None
    lower, upper = domain.min, domain.max
    reverse = {"lt": "gt", "le": "ge", "gt": "lt", "ge": "le", "eq": "eq"}
    for clause in conjuncts(duty.expect):
        if clause.op not in reverse:
            continue
        left, right = clause.children
        for field, rhs, op in (
            (left, right, clause.op),
            (right, left, reverse[clause.op]),
        ):
            if field.op != "name" or field.value != name or name in rhs.refs:
                continue
            value = rhs.evaluate(view)
            if type(value) is not int:
                continue
            if op in {"ge", "gt", "eq"}:
                lower = max(lower, value + int(op == "gt"))
            if op in {"le", "lt", "eq"}:
                upper = min(upper, value - int(op == "lt"))
    options = range(lower, upper + 1)
    return options if len(options) <= 128 else None


def prescribed_start(
    engine: Engine, duty: Bound, actor: str
) -> tuple[str, Scalar] | None:
    """Find the only one-cell correction that keeps the failing duty active."""
    if (
        duty.spec.kind != "invariant"
        or duty.basis != "explicit"
        or actor not in duty.players
    ):
        return None
    fields = engine.model.state.keys() | engine.model.contribution.keys() | {"reward"}
    if (duty.expect.refs | duty.when.refs) - (fields | {"active_player"}):
        # A derived result must be recomputed from every actor's physical state.
        return None
    view = env(engine, engine.initial, actor)
    if not duty.when.evaluate(view) or duty.expect.evaluate(view):
        return None
    change = None
    trials = 0
    try:
        for name in sorted(duty.expect.refs & fields):
            options = _options(engine, duty, name, view)
            if options is None or trials + len(options) > 512:
                return None
            trials += len(options)
            for value in options:
                if value == view[name]:
                    continue
                trial = view | {name: value}
                if duty.when.evaluate(trial) and duty.expect.evaluate(trial):
                    if change is not None:
                        return None
                    change = (name, value)
    except ValueError:
        return None
    return change


def initial_edits(engine: Engine, duty: Bound, actor: str) -> Iterator[Edit]:
    change = prescribed_start(engine, duty, actor)
    if not change:
        return
    name, value = change
    original = env(engine, engine.initial, actor)[name]
    path = engine.initial_path(actor, name)
    if path[0] == "setup" or name in engine.shared_names:
        yield Edit(path, original, value, 1)
        return
    inheriting = [a for a in engine.actors if engine.initial_path(a, name) == path]
    if not duty.spec.actor and all(
        prescribed_start(engine, duty, a) == change for a in inheriting
    ):
        yield Edit(path, original, value, 1)
        return

    # Author an override if the existing default is shared with a different seat.
    tail = ("reward",) if name == "reward" else (path[0], name)
    path = ("setup", actor, *tail)
    tree = engine.model.model_dump(by_alias=True, exclude_none=True)
    after: Any = value
    parent = tree
    for index, key in enumerate(path):
        if key not in parent:
            for child in reversed(path[index + 1 :]):
                after = {child: after}
            yield Edit(path[: index + 1], None, after, 1)
            return
        parent = parent[key]

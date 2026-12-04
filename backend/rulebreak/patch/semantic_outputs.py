"""Project independent postconditions onto small, fully enumerated scalar domains."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from rulebreak.dsl.expressions import BOOL, INT, Expr, Scalar, TypeSpec
from rulebreak.dsl.schema import BoolField, EnumField
from rulebreak.engine import Engine


def conjuncts(expr: Expr) -> Iterator[Expr]:
    if expr.op == "and":
        for child in expr.children:
            yield from conjuncts(child)
    else:
        yield expr


def finite_domain(engine: Engine, name: str) -> tuple[TypeSpec, Sequence[Scalar]]:
    domain = engine.model.state.get(name)
    if isinstance(domain, BoolField):
        return BOOL, (False, True)
    if isinstance(domain, EnumField):
        return TypeSpec("enum", tuple(sorted(domain.values))), domain.values
    bounds = domain or (
        engine.model.reward if name == "reward" else engine.model.contribution[name]
    )
    values = range(bounds.min, bounds.max + 1)
    return INT, values if len(values) <= 128 else ()


def unique_outputs(
    engine: Engine,
    expr: Expr,
    before: dict[str, Scalar],
    *,
    selected: str | None = None,
) -> Iterator[tuple[str, Expr]]:
    """Find values forced by pre-state and parameters without assuming other post-values."""
    fields = engine.model.state.keys() | engine.model.contribution.keys() | {"reward"}
    clauses = list(conjuncts(expr))
    for field in sorted(fields if selected is None else {selected}):
        names = {field} if selected is not None else {field, "post_" + field}
        relevant = [
            c for c in clauses if c.refs & names and c.refs <= before.keys() | names
        ]
        if not relevant:
            continue
        kind, values = finite_domain(engine, field)
        forced: Scalar | None = None
        for value in values:
            bindings = before | dict.fromkeys(names, value)
            try:
                if not all(clause.evaluate(bindings) for clause in relevant):
                    continue
            except ValueError:
                # A counterfactual arithmetic error is an incomplete projection.
                break
            if forced is not None:
                break
            forced = value
        else:
            if forced is not None:
                yield field, Expr("literal", kind, forced)

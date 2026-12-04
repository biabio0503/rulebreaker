"""Synthesize local invariant corrections while keeping conforming choices executable."""

from __future__ import annotations

from collections.abc import Iterator

from rulebreak.dsl.expressions import Expr, Scalar
from rulebreak.dsl.schema import (
    BoolField,
    ContributionEffect,
    RewardEffect,
    SetEffect,
    in_domain,
)
from rulebreak.engine import Engine, Step
from rulebreak.verify.semantic_checks import Bound, env

from .board import _formula
from .mutations import Edit
from .semantic_outputs import conjuncts, unique_outputs


def _corrections(
    engine: Engine,
    expect: Expr,
    target: str,
    actual: dict[str, Scalar],
    writes: dict[str, str],
) -> Iterator[tuple[Scalar, Scalar]]:
    """Keep a declared functional relation when synthesizing the new assignment."""
    for clause in conjuncts(expect):
        if clause.op != "eq":
            continue
        left, right = clause.children
        for field, rhs in ((left, right), (right, left)):
            if field.op != "name" or field.value != target or target in rhs.refs:
                continue
            formula = _formula(rhs, writes)
            if formula is not None:
                try:
                    value = rhs.evaluate(actual)
                except ValueError:
                    return
                if in_domain(value, engine.model.state[target]):
                    yield value, formula
                return
    fixed = {k: v for k, v in actual.items() if k != target}
    for _, literal in unique_outputs(engine, expect, fixed, selected=target):
        value = literal.value
        yield value, repr(value) if type(value) is str else value


def invariant_edits(
    engine: Engine, bound: Bound, step: Step, actor: str
) -> Iterator[Edit]:
    """Specialize a postcondition to the actual branch of the original atomic move."""
    prop = bound.spec
    names = bound.when.refs | bound.expect.refs
    if actor != step.move.actor and not names <= set(engine.shared_names):
        return
    if names - (
        engine.model.state.keys()
        | engine.model.contribution.keys()
        | {"reward", "active_player"}
    ):
        return
    index = next(
        i for i, a in enumerate(engine.model.actions) if a.id == step.move.action
    )
    action = engine.model.actions[index]
    sites: dict[str, int] = {}
    writes: dict[str, str] = {}
    scope: list[str] = []
    if prop.actor:
        if (
            "active_player"
            in engine.model.state.keys()
            | engine.model.contribution.keys()
            | action.params.keys()
        ):
            return
        scope.append(f"active_player == {prop.actor!r}")
    for j, effect in enumerate(action.effects):
        if isinstance(effect, SetEffect):
            field = effect.set
            sites[field] = j
        elif isinstance(effect, ContributionEffect):
            field = effect.add_contribution
        else:
            field = "reward"
        if field not in names:
            continue
        path = ("actions", index, "effects", j)
        fired = step.effects[j].fired
        if effect.when is not True:
            condition = _formula(engine.compiled.expressions[(*path, "if")], {})
            if condition is None:
                return
            scope.append(condition if fired else f"not ({condition})")
        if fired:
            key = "add_reward" if isinstance(effect, RewardEffect) else "value"
            expression = _formula(engine.compiled.expressions[(*path, key)], {})
            if expression is None:
                return
            writes[field] = (
                expression
                if isinstance(effect, SetEffect)
                else f"({writes.get(field, field)} + ({expression}))"
            )
    if prop.when is not True:
        condition = _formula(bound.when, writes)
        if condition is None:
            return
        scope.append(condition)
    accepted = _formula(bound.expect, writes)
    if accepted is None:
        return
    scope.append(f"not ({accepted})")
    guard = " and ".join(f"({c})" for c in dict.fromkeys(scope))
    actual = env(engine, step.after, actor)
    prefix = ("actions", index, "effects")
    # Try filling a missing assignment before replacing an original effect.
    for target in sorted(
        bound.expect.refs & engine.model.state.keys(), key=lambda k: (k in sites, k)
    ):
        for predicted, value in _corrections(
            engine, bound.expect, target, actual, writes
        ):
            if predicted == actual[target]:
                continue
            candidate = actual | {target: predicted}
            try:
                holds = bound.when.evaluate(candidate) and bound.expect.evaluate(
                    candidate
                )
            except ValueError:
                continue
            if not holds:
                continue
            if target not in sites:
                yield Edit(
                    (*prefix, len(action.effects)),
                    None,
                    {"set": target, "value": value, "if": guard},
                    1,
                )
                continue
            j = sites[target]
            original = action.effects[j]
            assert isinstance(original, SetEffect)
            if not step.effects[j].fired:
                continue
            if isinstance(engine.model.state[target], BoolField):
                old_value = writes[target]
                if type(value) is bool:
                    value = (
                        f"({old_value}) or ({guard})"
                        if value
                        else f"({old_value}) and not ({guard})"
                    )
                else:
                    value = f"(({guard}) and ({value})) or ((not ({guard})) and ({old_value}))"
            yield Edit((*prefix, j, "value"), original.value, value, 1)

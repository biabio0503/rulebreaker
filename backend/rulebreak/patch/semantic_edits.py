"""Generate local repairs from the violated property and the executed assignment."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from typing import Any

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import BOOL, Expr, Scalar
from rulebreak.dsl.schema import ContributionEffect, RewardEffect, SetEffect
from rulebreak.engine import Engine, Move, Step
from rulebreak.verify.semantic_checks import Bound, Checks, env, prefix
from rulebreak.verify.semantic_types import (
    SemanticProperty,
    SemanticRequest,
    SemanticWitness,
)

from .board import _edits, _formula
from .compared import _reference_edits
from .mutations import Edit
from .semantic_invariants import invariant_edits
from .semantic_outcomes import outcome_edits
from .semantic_outputs import unique_outputs


def _literal(value: Scalar) -> str:
    return str(value).lower() if type(value) is bool else repr(value)


def _relations(expr: Expr) -> Iterator[Expr]:
    if expr.op == "and":
        for child in expr.children:
            yield from _relations(child)
    elif expr.op == "eq":
        yield expr


def _effect_condition(
    engine: Engine, action: int, index: int, scope: str, preserve_value: bool
) -> Iterator[Edit]:
    """Broaden a conditional writer or suppress it just on a required frame condition."""
    path = ("actions", action, "effects", index, "if")
    before = engine.model.actions[action].effects[index].when
    original = _formula(engine.compiled.expressions[path], {})
    if original is None:
        return
    if preserve_value:
        # Preserve the original effect on all choices outside this obligation.
        after: Scalar = f"({original}) and not ({scope})" if scope else False
    elif before is not True:
        after = f"({original}) or ({scope})" if scope else True
    else:
        return
    yield Edit(path, before, after, 1)


def _relation_edits(engine: Engine, bound: Bound, step: Step | None) -> Iterator[Edit]:
    prop = bound.spec
    fields = (
        engine.model.state.keys()
        | engine.model.contribution.keys()
        | {"reward", "active_player"}
    )
    pre = {f"pre_{field}": field for field in fields}
    if prop.kind == "terminal" and not prop.actor and prop.when is True:
        yield Edit(("terminal",), engine.model.terminal, prop.expect, 1)
        return
    for i, action in enumerate(engine.model.actions):
        if action.id != prop.action:
            continue
        scope = []
        if prop.actor and list(action.actors or engine.actors) != [prop.actor]:
            if (
                "active_player"
                in action.params.keys()
                | engine.model.state.keys()
                | engine.model.contribution.keys()
            ):
                return
            scope.append(f"active_player == {_literal(prop.actor)}")
        scope.extend(f"{k} == {_literal(v)}" for k, v in prop.params.items())
        if prop.when is not True:
            when = _formula(bound.when, pre)
            if when is None:
                return
            scope.append(when)
        condition = " and ".join(f"({clause})" for clause in scope)
        if prop.kind == "permission":
            target_guard = _formula(bound.expect, pre)
            if target_guard is None:
                return
            if condition:
                old_guard = _formula(
                    engine.compiled.expressions[("actions", i, "guard")], {}
                )
                target_guard = f"(({condition}) and ({target_guard})) or ((not ({condition})) and ({old_guard}))"
            yield Edit(("actions", i, "guard"), action.guard, target_guard, 1)
            if action.actors:
                # Removing a static restriction permits the dynamic guard to decide.
                # Verification separately checks every actor and choice.
                yield Edit(
                    ("actions", i, "actors"), action.actors, list(engine.actors), 1
                )
            return
        if prop.kind != "transition":
            continue
        equations = list(_relations(bound.expect))
        if step and step.allowed:
            bindings = prefix(env(engine, step.before, step.move.actor), "pre_") | dict(
                step.move.params
            )
            for name, literal in unique_outputs(engine, bound.expect, bindings):
                lhs = Expr("name", literal.kind, "post_" + name)
                equations.append(Expr("eq", BOOL, children=(lhs, literal)))
        for eq in equations:
            for lhs, rhs in (eq.children, eq.children[::-1]):
                if lhs.op != "name":
                    continue
                name = str(lhs.value)
                target = name if name in fields else name.removeprefix("post_")
                if target not in fields:
                    continue
                frame = rhs.op == "name" and rhs.value == "pre_" + target
                if rhs.refs - (pre.keys() | action.params.keys()):
                    continue
                value = _formula(rhs, pre)
                if value is None:
                    continue
                if target == "reward" or target in engine.model.contribution:
                    delta = f"({value}) - {target}"
                    sites = [
                        (j, e)
                        for j, e in enumerate(action.effects)
                        if (isinstance(e, RewardEffect) and target == "reward")
                        or (
                            isinstance(e, ContributionEffect)
                            and e.add_contribution == target
                        )
                    ]
                    change_key = "add_reward" if target == "reward" else "value"
                    if len(sites) == 1:
                        j, effect = sites[0]
                        yield from _effect_condition(engine, i, j, condition, frame)
                        old = (
                            effect.add_reward
                            if isinstance(effect, RewardEffect)
                            else effect.value
                        )
                        yield Edit(
                            ("actions", i, "effects", j, change_key), old, delta, 1
                        )
                    elif not sites:
                        added = (
                            {"add_reward": delta}
                            if target == "reward"
                            else {"add_contribution": target, "value": delta}
                        )
                        if condition:
                            added["if"] = condition
                        yield Edit(
                            ("actions", i, "effects", len(action.effects)),
                            None,
                            added,
                            1,
                        )
                elif target in engine.model.state:
                    for j, setter_effect in enumerate(action.effects):
                        if (
                            isinstance(setter_effect, SetEffect)
                            and setter_effect.set == target
                        ):
                            yield from _effect_condition(engine, i, j, condition, frame)
                            yield Edit(
                                ("actions", i, "effects", j, "value"),
                                setter_effect.value,
                                value,
                                1,
                            )
                            break
                    else:
                        setter = {"set": target, "value": value}
                        if condition:
                            setter["if"] = condition
                        yield Edit(
                            ("actions", i, "effects", len(action.effects)),
                            None,
                            setter,
                            1,
                        )


def _linear_terms(
    expr: Expr, scale: int, terms: Counter[str], names: dict[str, str]
) -> None:
    """Collect the integer coefficients of a DSL expression; the empty key is constant."""
    if expr.op == "literal":
        terms[""] += scale * int(expr.value)
    elif expr.op == "name":
        key = str(expr.value)
        terms[names.get(key, key)] += scale
    else:
        # The integer DSL admits only unary minus, addition and subtraction.
        sign = -1 if expr.op == "neg" else 1
        _linear_terms(expr.children[0], scale * sign, terms, names)
        if len(expr.children) == 2:
            sign = -1 if expr.op == "sub" else 1
            _linear_terms(expr.children[1], scale * sign, terms, names)


def _assignment(terms: Counter[str], target: str | None, weight: int) -> str | None:
    """Solve an integral weighted equation within the scalar DSL's expression bounds."""
    if not weight or any(v % weight for v in terms.values()):
        return None
    terms = Counter({k: v // weight for k, v in terms.items()})
    if target is not None:
        terms[target] += 1
    constant = terms.pop("", 0)
    # Multiplication is outside the DSL. Do not expand large coefficients.
    if sum(abs(n) for n in terms.values()) > 64:
        return None
    value = str(constant) if constant else ""
    for name, coefficient in sorted(terms.items()):
        for _ in range(abs(coefficient)):
            if value:
                value += (" + " if coefficient > 0 else " - ") + name
            else:
                value = name if coefficient > 0 else "-" + name
    return value or "0"


def _balance_edits(
    engine: Engine, bound: Bound, word: tuple[Move, ...]
) -> Iterator[Edit]:
    """Solve the declared weighted supply equation on an observed effect branch."""
    if not word:
        return
    prop = bound.spec
    step = engine.replay(word).steps[-1]
    index = next(
        i for i, a in enumerate(engine.model.actions) if a.id == step.move.action
    )
    action = engine.model.actions[index]
    prefix = ("actions", index, "effects")
    fields = (
        engine.model.state.keys()
        | engine.model.contribution.keys()
        | {"reward", "active_player"}
    )
    pre = {f"pre_{name}": name for name in fields} if prop.action else {}
    guards: list[str] = []
    if prop.actor and list(action.actors or engine.actors) != [prop.actor]:
        if (
            "active_player"
            in engine.model.state.keys()
            | engine.model.contribution.keys()
            | action.params.keys()
        ):
            return
        guards.append(f"active_player == {_literal(prop.actor)}")
    guards.extend(f"{k} == {_literal(v)}" for k, v in prop.params.items())
    if prop.when is not True:
        predicate = _formula(bound.when, pre)
        if predicate is None:
            return
        guards.append(predicate)
    supply: Counter[str] = Counter()
    _linear_terms(bound.balance, 1, supply, pre)
    deltas: dict[str, Counter[str]] = {}
    setters = {}
    ledger_writers: dict[str, dict[int, Counter[str]]] = {}
    for j, effect in enumerate(action.effects):
        if isinstance(effect, SetEffect):
            name = effect.set
            setters[name] = j
        elif isinstance(effect, RewardEffect):
            name = "reward"
        else:
            name = effect.add_contribution
        if name not in prop.fields or prop.weights.get(name, 1) == 0:
            continue
        path = (*prefix, j)
        if effect.when is not True:
            guard = _formula(engine.compiled.expressions[(*path, "if")], {})
            if guard is None:
                return
            guards.append(guard if step.effects[j].fired else f"not ({guard})")
        if step.effects[j].fired:
            delta: Counter[str] = Counter()
            if isinstance(effect, SetEffect):
                delta[name] -= 1
            key = "add_reward" if isinstance(effect, RewardEffect) else "value"
            _linear_terms(engine.compiled.expressions[(*path, key)], 1, delta, {})
            deltas.setdefault(name, Counter()).update(delta)
            if not isinstance(effect, SetEffect):
                ledger_writers.setdefault(name, {})[j] = delta
    branch = " and ".join(f"({g})" for g in dict.fromkeys(guards))
    for target in sorted(set(prop.fields)):
        weight = prop.weights.get(target, 1)
        terms = supply.copy()
        for name, delta in deltas.items():
            if name != target:
                for key, coefficient in delta.items():
                    terms[key] -= prop.weights.get(name, 1) * coefficient
        # A zero delta on the only writer would erase the entire transfer.
        # An unrelated marker advancing on the same move is no proof of gameplay.
        if not any(terms.values()):
            continue
        if target == "reward" or target in engine.model.contribution:
            # Keep every other fired writer when solving a replacement. All
            # ledger effects accumulate together using the same pre-move state.
            correction = terms.copy()
            for key, coefficient in deltas.get(target, {}).items():
                correction[key] -= weight * coefficient
            for j, original in ledger_writers.get(target, {}).items():
                replacement = correction.copy()
                for key, coefficient in original.items():
                    replacement[key] += weight * coefficient
                value = _assignment(replacement, None, weight)
                if value is not None:
                    writer = action.effects[j]
                    if isinstance(writer, RewardEffect):
                        yield Edit(
                            (*prefix, j, "add_reward"), writer.add_reward, value, 1
                        )
                    elif isinstance(writer, ContributionEffect):
                        yield Edit((*prefix, j, "value"), writer.value, value, 1)
            value = _assignment(correction, None, weight)
            if len(action.effects) < 64 and value not in {None, "0"}:
                assert value is not None
                added = (
                    {"add_reward": value}
                    if target == "reward"
                    else {"add_contribution": target, "value": value}
                )
                if branch:
                    added["if"] = branch
                yield Edit((*prefix, len(action.effects)), None, added, 1)
            continue
        if target not in engine.model.state:
            continue
        formula = _assignment(terms, target, weight)
        if formula is None:
            continue
        if target in setters:
            j = setters[target]
            effect = action.effects[j]
            assert isinstance(effect, SetEffect)
            if step.effects[j].fired:
                yield Edit((*prefix, j, "value"), effect.value, formula, 1)
        elif len(action.effects) < 64:
            added = {"set": target, "value": formula}
            if branch:
                added["if"] = branch
            yield Edit((*prefix, len(action.effects)), None, added, 1)


def semantic_edits(
    base: Compiled,
    request: SemanticRequest,
    witness: SemanticWitness,
    reference: dict[str, Any] | None,
) -> Iterator[Edit]:
    if reference:
        yield from _reference_edits(
            base.model.model_dump(by_alias=True, exclude_none=True),
            reference,
        )
        return
    engine = Engine(base)
    word = tuple(
        Move(m.actor, m.action, tuple(m.params.items())) for m in witness.moves
    )
    if witness.basis == "explicit" and witness.kind == "invariant":
        state = engine.replay(word).final
        for name in engine.invariants(state):
            yield from _edits(engine, word, name)
    prop = witness.condition
    if prop is None or witness.basis not in {"intent", "explicit"}:
        return
    checks = Checks(engine, request)
    bound = next(b for b in checks.checks if b.spec.id == prop.id)
    if prop.kind == "invariant" and "game_result" in bound.expect.refs:
        yield from outcome_edits(engine, bound, engine.replay(word).final)
    if prop.kind == "invariant" and word:
        yield from invariant_edits(
            engine, bound, engine.replay(word).steps[-1], witness.actor
        )
    elif prop.kind == "invariant" and request.mode == "rules":
        from .semantic_setup import initial_edits

        yield from initial_edits(engine, bound, witness.actor)
    elif prop.kind in {"resource_conservation", "resource_growth"}:
        yield from _balance_edits(engine, bound, word)
    else:
        steps = engine.replay(word).steps
        yield from _relation_edits(engine, bound, steps[-1] if steps else None)


def quota_plan(engine: Engine, prop: SemanticProperty) -> tuple[Edit, ...]:
    """Compile a declared move quota into a per-actor counter with an optional reset."""
    if prop.kind != "action_limit" or prop.limit is None or prop.limit < 1:
        return ()
    actions = {a.id: i for i, a in enumerate(engine.model.actions)}
    if not prop.action or prop.action not in actions:
        return ()
    index = actions[prop.action]
    action = engine.model.actions[index]
    occupied = (
        engine.model.state.keys()
        | engine.model.contribution.keys()
        | {k for a in engine.model.actions for k in a.params}
    )
    name = "rb_quota"
    salt = 0
    while name in occupied:
        salt += 1
        name = f"rb_quota_{salt}"
    if prop.actor and "active_player" in occupied:
        return ()
    only_actor = f"active_player == {_literal(prop.actor)}" if prop.actor else ""
    clauses = [only_actor] if only_actor else []
    clauses.extend(f"{k} == {_literal(v)}" for k, v in prop.params.items())
    if prop.when is not True:
        check = (
            Checks(engine, SemanticRequest(mode="intent", properties=[prop]))
            if not any(p.id == prop.id for p in engine.model.obligations)
            else Checks(engine, SemanticRequest(mode="rules"))
        )
        bound = next(b for b in check.checks if b.spec.id == prop.id)
        pre = {
            f"pre_{f}": f
            for f in engine.model.state.keys()
            | engine.model.contribution.keys()
            | {"reward", "active_player"}
        }
        condition = _formula(bound.when, pre)
        if condition is None:
            return ()
        clauses.append(condition)
    scope = " and ".join(f"({s})" for s in clauses)
    guard = _formula(engine.compiled.expressions[("actions", index, "guard")], {})
    limit = f"{name} < {prop.limit}"
    if scope:
        limit = f"(not ({scope})) or ({limit})"
    add = {"set": name, "value": f"{name} + 1"}
    if scope:
        add["if"] = scope
    plan = [
        Edit(
            ("state", name),
            None,
            {
                "type": "int",
                "scope": "actor",
                "min": 0,
                "max": prop.limit,
                "initial": 0,
            },
            1,
        ),
        Edit(("actions", index, "guard"), action.guard, f"({guard}) and ({limit})", 1),
        Edit(("actions", index, "effects", len(action.effects)), None, add, 1),
    ]
    if prop.reset_action:
        reset = actions[prop.reset_action]
        change: dict[str, str | int] = {"set": name, "value": 0}
        if only_actor:
            change["if"] = only_actor
        plan.append(
            Edit(
                ("actions", reset, "effects", len(engine.model.actions[reset].effects)),
                None,
                change,
                1,
            )
        )
    return tuple(plan)

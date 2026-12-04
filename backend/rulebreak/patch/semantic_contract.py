"""Recognize independently specified normal moves in a complete repair recheck."""

from __future__ import annotations

from collections.abc import Iterator

from rulebreak.dsl.expressions import Expr
from rulebreak.engine import State, Step
from rulebreak.verify.semantic_checks import Bound, Checks, env, prefix
from rulebreak.verify.semantic_types import SemanticWitness

from .semantic_outputs import finite_domain, unique_outputs


def _equalities(expr: Expr) -> Iterator[Expr]:
    if expr.op == "eq":
        yield expr
    elif expr.op == "and":
        for clause in expr.children:
            yield from _equalities(clause)


def prescribed_decision(checker: Checks, old: Step, new: State, allowed: bool) -> bool:
    """Check permission and exact post-values for each correction against user duties.

    Predicted outcomes must come entirely from pre-state values, move parameters
    or literals. The examined field cannot serve as its own post-state oracle.
    Unspecified outcomes must agree with the original transition.
    """
    engine = checker.c
    move = old.move
    view = env(engine, old.before, move.actor)
    args = dict(move.params)
    before = view | prefix(view, "pre_") | args
    new_view = env(engine, new, move.actor)
    original = env(engine, old.after, move.actor)
    different = {k for k in new_view if new_view[k] != original[k]}
    prescribed: set[str] = set()
    permitted = False
    independent_names = prefix(view, "pre_").keys() | args.keys()
    for bound in checker.checks:
        spec = bound.spec
        if (
            spec.kind not in {"transition", "permission"}
            or bound.basis == "inferred"
            or move.actor not in bound.players
            or not checker.matches(spec, move)
            or not bound.when.evaluate(before)
        ):
            continue
        if spec.kind == "permission":
            permitted |= bool(bound.expect.evaluate(before)) == allowed
        elif allowed:
            for equation in _equalities(bound.expect):
                left, right = equation.children
                for field, value in ((left, right), (right, left)):
                    if field.op != "name":
                        continue
                    name = str(field.value)
                    if name not in new_view:
                        name = name.removeprefix("post_")
                    if (
                        name in new_view
                        and value.refs <= independent_names
                        and new_view[name] == value.evaluate(before)
                    ):
                        prescribed.add(name)
            if different - prescribed or not prescribed:
                independent = prefix(view, "pre_") | args
                prescribed.update(
                    name
                    for name, literal in unique_outputs(
                        engine, bound.expect, independent
                    )
                    if new_view[name] == literal.value
                )
    if not permitted:
        return False
    if not allowed:
        return True
    # A positive example must describe at least one real state change. A
    # tautology on an unrelated stationary marker cannot legitimize a correction.
    return different <= prescribed and any(new_view[k] != view[k] for k in prescribed)


def preserves_unrelated(
    checker: Checks,
    old: Step,
    new: State,
    by_id: dict[str, Bound],
    violations: list[SemanticWitness],
    invariants: tuple[str, ...],
) -> bool:
    """A faulty transition cannot authorize a change to every observation on that move."""
    engine = checker.c
    value_names = (
        engine.model.state.keys() | engine.model.contribution.keys() | {"reward"}
    )
    authorized: set[str] = set()
    for violation in violations:
        duty = by_id.get(violation.property_id)
        if duty is None or duty.basis == "inferred":
            continue
        authorized.update(duty.spec.fields)
        if duty.spec.kind in {"invariant", "transition", "response"}:
            authorized.update(
                n if n in value_names else n.removeprefix("post_")
                for n in duty.expect.refs
            )
    for violation_id in invariants:
        i = int(violation_id.rsplit(".", 1)[1])
        authorized.update(engine.compiled.expressions[("invariants", i)].refs)
    left = env(engine, old.after, old.move.actor)
    right = env(engine, new, old.move.actor)
    changed = {n for n in value_names if left[n] != right[n]}
    return changed <= authorized or prescribed_decision(checker, old, new, True)


def prescribed_invariant_move(
    checker: Checks,
    original: Step,
    corrected: State,
    violations: list[SemanticWitness],
    by_id: dict[str, Bound],
) -> bool:
    """Certify a unique one-field correction on an explicitly normal legal move."""
    engine = checker.c
    actor = original.move.actor
    if not original.allowed or original.move.action not in engine.model.normal_actions:
        return False
    duties: list[Bound] = []
    for w in violations:
        if w.basis == "inferred":
            continue
        if w.kind != "invariant" or w.basis != "explicit":
            return False
        duty = by_id[w.property_id]
        if w.actor != actor and (duty.when.refs | duty.expect.refs) - set(
            engine.shared_names
        ):
            return False
        if duty not in duties:
            duties.append(duty)
    if not duties:
        return False
    fields = engine.model.state.keys() | engine.model.contribution.keys() | {"reward"}
    before, old, new = (
        env(engine, state, actor)
        for state in (original.before, original.after, corrected)
    )
    changed = [k for k in fields if old[k] != new[k]]
    if len(changed) != 1 or not any(before[k] != old[k] for k in fields - set(changed)):
        return False
    target = changed[0]
    names = {x for duty in duties for x in duty.expect.refs}
    if names - fields or target not in names:
        return False
    domains = {k: finite_domain(engine, k)[1] for k in names}
    if (
        any(not values for values in domains.values())
        or sum(map(len, domains.values())) > 512
    ):
        return False
    matched = False
    for name, options in domains.items():
        for value in options:
            if old[name] == value:
                continue
            trial = old | {name: value}
            # The same preservation check rejects a progressing legal move
            # replaced by a physical self-loop. Such an edit cannot compete
            # with a correction that keeps the original, declared choice alive.
            if all(trial[k] == before[k] for k in fields):
                continue
            try:
                holds = all(
                    b.when.evaluate(trial) and b.expect.evaluate(trial) for b in duties
                )
            except ValueError:
                return False
            if holds:
                if name != target or value != new[name]:
                    return False
                matched = True
    return matched

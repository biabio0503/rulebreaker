"""Locate direct writers or control clauses separately from their full provenance."""

from __future__ import annotations

from typing import cast

from rulebreak.dsl.expressions import Expr, Scalar
from rulebreak.dsl.invariant_domains import necessary_values
from rulebreak.dsl.schema import (
    BoolField,
    ContributionEffect,
    EnumField,
    RewardEffect,
    SetEffect,
    in_domain,
)
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, State, Step

from .board_types import Location
from .semantic_checks import Bound, env, prefix
from .semantic_types import SemanticWitness


def _source(c: Engine, path: Path, legacy: bool) -> Location:
    anchor = path
    while anchor and anchor not in c.compiled.spans:
        anchor = anchor[:-1]
    # Keep unresolved implicit declarations unpositioned if only the document
    # root exists. A coordinate always identifies the node named by its path.
    if legacy:
        line, column = c.compiled.spans.get(anchor, (1, 1))
        return Location(side="candidate", path=list(path), line=line, column=column)
    if not anchor:
        return Location(side="candidate", path=list(path))
    line, column = c.compiled.spans[anchor]
    return Location(side="candidate", path=list(anchor), line=line, column=column)


def _action(c: Engine, name: str) -> int | None:
    return next((i for i, a in enumerate(c.model.actions) if a.id == name), None)


def _control(c: Engine, s: Step) -> Path:
    index = _action(c, s.move.action)
    if index is None:
        return ("actions",)
    base: Path = ("actions", index)
    reason = s.reason
    if reason == "UNKNOWN_ACTION":
        return (*base, "id")
    if reason == "TERMINAL":
        rule = c.winning_rule(s.before)
        return ("outcomes", rule[0], "when") if rule else ("terminal",)
    if reason == "ACTOR_RESTRICTED":
        return (*base, "actors")
    if reason == "PARAMETER":
        return (*base, "params")
    if reason in {"OUT_OF_RANGE", "EVALUATION_ERROR", "NEGATIVE_CONTRIBUTION"}:
        return (*base, "effects")
    return (*base, "guard")


def _v1_reads(expr: Expr, values: dict[str, Scalar]) -> frozenset[str]:
    if expr.op != "and":
        return expr.refs
    failed: set[str] = set()
    for child in expr.children:
        try:
            if not child.evaluate(values):
                failed.update(_v1_reads(child, values))
        except ValueError:
            continue
    return frozenset(failed)


def diagnostic_reads(expr: Expr, values: dict[str, Scalar]) -> frozenset[str]:
    """Identify operands supporting this Boolean value at the recorded instant."""
    if expr.op == "not":
        return diagnostic_reads(expr.children[0], values)
    if expr.op in {"and", "or"}:
        outcome = expr.evaluate(values)
        names: set[str] = set()
        for child in expr.children:
            try:
                if child.evaluate(values) == outcome:
                    names.update(diagnostic_reads(child, values))
            except ValueError:
                # A short-circuited operand has no defined observation here.
                continue
        return frozenset(names)
    return expr.refs


def observation_values(
    c: Engine, actor: str, steps: tuple[Step, ...], kind: str
) -> dict[str, Scalar]:
    step = steps[-1] if steps else None
    values = env(c, step.after if step else c.initial, actor)
    if kind == "transition" and step:
        old = env(c, step.before, actor)
        return (
            old
            | prefix(old, "pre_")
            | values
            | prefix(values, "post_")
            | dict(step.move.params)
        )
    return values


def _writers(
    c: Engine,
    actor: str,
    fields: set[str],
    steps: tuple[Step, ...],
    *,
    current: bool = False,
    inherited: bool = False,
) -> list[Path]:
    paths: list[Path] = []
    pending = fields.copy()
    for step in reversed(steps[-1:] if current else steps):
        if not step.allowed:
            continue
        index = _action(c, step.move.action)
        if index is None:
            continue
        action = c.model.actions[index]
        supplied = set()
        for j, (effect, event) in enumerate(
            zip(action.effects, step.effects, strict=True)
        ):
            field = (
                effect.set
                if isinstance(effect, SetEffect)
                else effect.add_contribution
                if isinstance(effect, ContributionEffect)
                else "reward"
            )
            if field not in pending or (
                field not in c.shared_names and step.move.actor != actor
            ):
                continue
            if not event.fired and not current:
                continue
            tail = (
                "if"
                if not event.fired
                else "add_reward"
                if isinstance(effect, RewardEffect)
                else "value"
            )
            paths.append(("actions", index, "effects", j, tail))
            supplied.add(field)
        pending -= supplied
        if not pending:
            break
    if current and steps and pending:
        index = _action(c, steps[-1].move.action)
        if index is not None:
            paths.append(("actions", index, "effects"))
            if inherited and len(steps) > 1:
                # The missing update and the earlier committed producer are
                # competing explanations; the endpoint alone cannot choose.
                paths.extend(_writers(c, actor, pending, steps[:-1]))
    else:
        for field in sorted(pending):
            paths.append(c.initial_path(actor, field))
    return paths


def _skipped_updates(
    c: Engine,
    bound: Bound,
    actor: str,
    step: Step,
    reads: frozenset[str],
    after: dict[str, Scalar],
) -> list[Path]:
    """Test the expression of a skipped assignment against the same atomic pre-state."""
    if not step.allowed or "game_result" in bound.expect.refs | bound.when.refs:
        return []
    index = _action(c, step.move.action)
    if index is None:
        return []
    action = c.model.actions[index]
    before = env(c, step.before, step.move.actor) | dict(step.move.params)
    paths: list[Path] = []
    for j, (effect, event) in enumerate(zip(action.effects, step.effects, strict=True)):
        if (
            event.condition is not False
            or not isinstance(effect, SetEffect)
            or effect.set not in reads
        ):
            continue
        if effect.set not in c.shared_names and step.move.actor != actor:
            continue
        path: Path = ("actions", index, "effects", j)
        try:
            value = c.compiled.expressions[(*path, "value")].evaluate(before)
            alternate = after | {effect.set: value}
            if (
                in_domain(value, c.model.state[effect.set])
                and bound.when.evaluate(alternate)
                and bound.expect.evaluate(alternate)
            ):
                paths.append((*path, "if"))
        except ValueError:
            continue
    return paths


def _balance_writers(c: Engine, w: SemanticWitness, b: Bound, step: Step) -> list[Path]:
    """Find individual committed deltas whose omission restores this observed balance."""
    index = _action(c, step.move.action)
    if index is None or not step.allowed:
        return []
    old = env(c, step.before, step.move.actor)
    after = env(c, step.after, step.move.actor)
    paths: list[Path] = []
    for j, event in enumerate(step.effects):
        if not event.fired:
            continue
        if event.assignment is not None:
            name = event.assignment[0]
            if name not in b.spec.fields:
                continue
            delta = cast(int, after[name]) - cast(int, old[name])
            key = "value"
        elif event.contribution_delta:
            name, delta = event.contribution_delta[0]
            key = "value"
            domain = c.model.contribution[name]
            if not domain.min <= cast(int, after[name]) - delta <= domain.max:
                continue
        else:
            name, delta, key = "reward", event.reward_delta, "add_reward"
            if (
                not c.model.reward.min
                <= cast(int, after[name]) - delta
                <= c.model.reward.max
            ):
                continue
        if name not in b.spec.fields or not delta:
            continue
        total = cast(int, w.actual) - delta * b.spec.weights.get(name, 1)
        target = cast(int, w.expected)
        if total == target or (b.spec.kind == "resource_growth" and total <= target):
            paths.append(("actions", index, "effects", j, key))
    return paths


def _outcome_sources(c: Engine, state: State) -> list[Path]:
    match = c.winning_rule(state)
    if match is None:
        return [("outcomes",)]
    return [("outcomes", match[0], "when"), ("outcomes", match[0], "result")]


def direct_causes(
    c: Engine,
    w: SemanticWitness,
    steps: tuple[Step, ...],
    bound: Bound,
    *,
    legacy: bool = False,
) -> list[Location]:
    """Point to the observed control decision or value producer. Ambiguous graph causes stay open."""
    step = steps[-1] if steps else None
    fields = set(c.model.state) | set(c.contribution_names) | {"reward"}
    paths: list[Path] = []
    kind: str = bound.spec.kind
    if w.kind == "required_action" and w.observed.get("matched_response_move") is False:
        # Missing an event supplies no direct writer of the desired value.
        return []
    if bound.spec.rotation and w.actual == w.observed.get("next_turn"):
        return [
            _source(c, path, legacy)
            for path in _writers(
                c, w.actor, {bound.spec.rotation.field}, steps, current=True
            )
        ]
    if bound.spec.criterion == "victory":
        kind = "outcome"
    if (
        w.kind == "action_order"
        and w.observed.get("prerequisites_met") is False
        and step
    ):
        return [_source(c, _control(c, step), legacy)]
    if kind == "permission" and step:
        paths.append(_control(c, step))
    elif kind in {"terminal", "outcome"}:
        match = c.winning_rule(step.after if step else c.initial)
        if match:
            paths.append(("outcomes", match[0], "when"))
            if kind == "outcome":
                paths.append(("outcomes", match[0], "result"))
        else:
            paths.append(("outcomes",) if kind == "outcome" else ("terminal",))
    elif kind in {"transition", "invariant", "response"}:
        state = step.after if step else c.initial
        values = observation_values(c, w.actor, steps, kind)
        # An unfulfilled event or prerequisite has separate monitor evidence.
        # Its short-circuited assertion need not even have a defined value.
        try:
            reads = (
                _v1_reads(bound.expect, values)
                if legacy
                else diagnostic_reads(bound.expect, values)
            )
        except ValueError:
            reads = frozenset()
        # Move parameters shadow unprefixed contextual observations. The explicit
        # pre_/post_ bindings always refer to the corresponding state snapshot.
        params = dict(step.move.params) if step and kind == "transition" else {}
        if step and params.keys() & reads:
            index = _action(c, step.move.action)
            if index is not None:
                paths.extend(
                    ("actions", index, "params", name)
                    for name in sorted(params.keys() & reads)
                )
        if "game_result" not in fields and c.model.outcomes:
            if (kind == "transition" and "post_game_result" in reads) or (
                "game_result" in reads and "game_result" not in params
            ):
                paths.extend(_outcome_sources(c, state))
            if kind == "transition" and step and "pre_game_result" in reads:
                paths.extend(_outcome_sources(c, step.before))
        if kind == "invariant" and not legacy:
            if step:
                skipped = _skipped_updates(c, bound, w.actor, step, reads, values)
                if skipped:
                    return [_source(c, path, False) for path in skipped]
            # A value outside a necessary projection falsifies every branch,
            # even when the action explicitly retained the old value.
            incompatible = {
                name
                for name, allowed in necessary_values(bound.expect).items()
                if allowed and name in fields and values[name] not in allowed
            }
            if incompatible:
                reads = frozenset(incompatible)
        names = {
            n if n in fields else n.removeprefix("post_") for n in reads - params.keys()
        }
        post = names & fields
        if kind == "invariant" and step:
            old = env(c, step.before, w.actor)
            changed = {n for n in post if old[n] != values[n]}
            if changed:
                post = changed
                if (
                    not legacy
                    and len(changed) > 1
                    and not ({"game_result"} & (bound.when.refs | bound.expect.refs))
                ):
                    reversible = set()
                    for name in changed:
                        previous = values | {name: old[name]}
                        try:
                            if bound.when.evaluate(previous) and bound.expect.evaluate(
                                previous
                            ):
                                reversible.add(name)
                        except ValueError:
                            continue
                    if reversible:
                        post = reversible
        if not legacy and kind == "transition" and step and not post:
            prior = {n[4:] for n in reads if n.startswith("pre_") and n[4:] in fields}
            paths.extend(_writers(c, w.actor, prior, steps[:-1]))
        if post:
            paths.extend(
                _writers(
                    c,
                    w.actor,
                    post,
                    steps,
                    current=kind == "transition",
                    inherited=not legacy,
                )
            )
    elif kind in {"resource_conservation", "resource_growth"} and step:
        before = env(c, step.before, step.move.actor)
        after = env(c, step.after, step.move.actor)
        changed = {
            n
            for n in bound.spec.fields
            if before[n] != after[n] and (legacy or bound.spec.weights.get(n, 1))
        }
        restored = [] if legacy else _balance_writers(c, w, bound, step)
        paths.extend(
            restored or _writers(c, step.move.actor, changed, steps, current=True)
        )
    elif kind == "action_limit" and step:
        paths.append(_control(c, step))
    return [_source(c, path, legacy) for path in dict.fromkeys(paths)]


def _restorable_retained_write(
    c: Engine, w: SemanticWitness, bound: Bound, step: Step
) -> list[Location]:
    """Locate an executed value expression that retained a contract-relevant field.

    Hold this move, its other effects and the obligation fixed. This only ranks
    source candidates. It does not certify an edit across other executions.
    """
    kind = bound.spec.kind
    if not step.allowed or kind not in {"invariant", "resource_conservation"}:
        return []
    index = _action(c, step.move.action)
    if index is None:
        return []
    if kind == "invariant":
        if "game_result" in bound.expect.refs | bound.when.refs:
            return []
        view = env(c, step.after, w.actor)
        fields = bound.expect.refs
    else:
        view = env(c, step.after, step.move.actor)
        fields = frozenset(bound.spec.fields)
    before: dict[str, Scalar] | None = None
    sites = []
    for j, event in enumerate(step.effects):
        if not event.fired or not event.assignment:
            continue
        field, actual = event.assignment
        if field not in fields or (
            kind == "invariant"
            and field not in c.shared_names
            and w.actor != step.move.actor
        ):
            continue
        path: Path = ("actions", index, "effects", j, "value")
        rhs = c.compiled.expressions[path]
        explicit_identity = rhs.op == "name" and rhs.value == field
        if not explicit_identity:
            if kind != "invariant" or rhs.op != "literal":
                continue
            if before is None:
                before = env(c, step.before, w.actor)
            if before[field] != actual:
                continue
        domain = c.model.state[field]
        if kind == "resource_conservation":
            weight = bound.spec.weights.get(field, 1)
            difference = cast(int, w.expected) - cast(int, w.actual)
            if (
                weight
                and difference % weight == 0
                and in_domain(cast(int, actual) + difference // weight, domain)
            ):
                sites.append(_source(c, path, False))
            continue
        choices: tuple[Scalar, ...] | list[str] | range
        if isinstance(domain, BoolField):
            choices = (False, True)
        elif isinstance(domain, EnumField):
            choices = domain.values
        elif domain.max - domain.min < 128:
            choices = range(domain.min, domain.max + 1)
        else:
            continue
        for candidate in choices:
            trial = view | {field: candidate}
            try:
                if bound.when.evaluate(trial) and bound.expect.evaluate(trial):
                    sites.append(_source(c, path, False))
                    break
            except ValueError:
                continue
    return sites


def _checked_boundary(
    c: Engine, steps: tuple[Step, ...], bound: Bound, actor: str
) -> Location | None:
    """A repeated admission checks a state limit before an increment crosses it."""
    predicate = bound.expect
    if bound.spec.kind != "invariant" or predicate.op not in {"le", "lt", "ge", "gt"}:
        return None
    if {child.op for child in predicate.children} != {"name", "literal"}:
        return None
    move = steps[-1].move
    if not steps[-1].allowed or move.actor != actor or len(predicate.refs) != 1:
        return None
    index = _action(c, move.action)
    if index is None:
        return None
    field = next(iter(predicate.refs))
    if field not in c.model.state:
        return None
    path: Path = ("actions", index, "guard")
    guard = c.compiled.expressions[path]
    clauses = guard.children if guard.op == "and" else (guard,)
    if not any(clause.key == predicate.key for clause in clauses):
        return None
    # The strengthened admission would preserve an earlier, concretely exercised
    # occurrence of this same move and reject the crossing. It remains a candidate.
    if not predicate.evaluate(env(c, steps[-1].before, actor)):
        return None
    if any(
        step.allowed
        and step.move == move
        and predicate.evaluate(env(c, step.after, actor))
        for step in steps[:-1]
    ):
        return _source(c, path, False)
    return None


def ranked_causes(
    c: Engine, w: SemanticWitness, steps: tuple[Step, ...], bound: Bound
) -> list[Location]:
    """Project the directly ranked candidate sites into the established witness format."""
    if steps:
        retained = _restorable_retained_write(c, w, bound, steps[-1])
        if len(retained) == 1:
            return retained
        boundary = _checked_boundary(c, steps, bound, w.actor)
        if boundary:
            return [boundary]
    return direct_causes(c, w, steps, bound)

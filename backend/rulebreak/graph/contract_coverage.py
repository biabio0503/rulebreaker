"""Static observations and potential constraints of already bound user contracts."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from itertools import combinations
from typing import TYPE_CHECKING

from rulebreak.dsl.expressions import BOOL, Expr
from rulebreak.dsl.invariant_domains import necessary_values
from rulebreak.dsl.schema import Domain, EnumField, Range, SetEffect
from rulebreak.engine import Engine
from rulebreak.verify.coverage_types import StaticCoverage, StaticDuty

from .dependencies import action_references, effect_target

if TYPE_CHECKING:
    from rulebreak.verify.semantic_checks import Bound


def _fields(engine: Engine) -> set[str]:
    return set(engine.model.state) | set(engine.model.contribution) | {"reward"}


def state_variable_names(
    engine: Engine, duty: Bound, names: Iterable[str], *, post_only: bool = False
) -> set[str]:
    """Resolve names at their bound instant, excluding parameters and derived views."""
    fields = _fields(engine)
    temporal = duty.spec.action is not None and duty.spec.kind != "response"
    result = set()
    for name in names:
        if name in fields:
            result.add(name)
        elif temporal and name.startswith("post_") and name[5:] in fields:
            result.add(name[5:])
        elif (
            temporal
            and not post_only
            and name.startswith("pre_")
            and name[4:] in fields
        ):
            result.add(name[4:])
    return result


def _domain(engine: Engine, duty: Bound, name: str) -> Domain | Range | None:
    # The binder rejects aliases colliding with a real field or action parameter.
    model = engine.model
    fields = state_variable_names(engine, duty, (name,))
    if fields:
        field_name = next(iter(fields))
        if field_name == "reward":
            return model.reward
        return model.state.get(field_name) or model.contribution.get(field_name)
    if duty.spec.action and duty.spec.kind != "response":
        action = next((a for a in model.actions if a.id == duty.spec.action), None)
        if action is not None:
            return action.params.get(name)
    return None


_COMPLEMENT = {"eq": "ne", "ne": "eq", "lt": "ge", "ge": "lt", "gt": "le", "le": "gt"}


def _opposites(left: Expr, right: Expr) -> bool:
    if left.op == "literal" and right.op == "literal":
        return left.value != right.value
    if left.op == "not" and left.children[0] == right:
        return True
    if right.op == "not" and right.children[0] == left:
        return True
    return _COMPLEMENT.get(left.op) == right.op and left.children == right.children


def _integer_span(engine: Engine, duty: Bound, expr: Expr) -> tuple[int, int] | None:
    if expr.op == "literal" and type(expr.value) is int:
        return expr.value, expr.value
    if expr.op == "name":
        domain = _domain(engine, duty, str(expr.value))
        if isinstance(domain, Range):
            return domain.min, domain.max
    return None


def _fixed_comparison(engine: Engine, duty: Bound, expr: Expr) -> bool | None:
    if expr.op not in _COMPLEMENT:
        return None
    left, right = expr.children
    if left == right:
        return expr.op in {"eq", "ge", "le"}
    a, b = _integer_span(engine, duty, left), _integer_span(engine, duty, right)
    if a is None or b is None:
        return None
    if expr.op in {"eq", "ne"}:
        if a[1] < b[0] or b[1] < a[0]:
            return expr.op == "ne"
        return None
    if expr.op in {"gt", "ge"}:
        a, b = b, a
    strict = expr.op in {"lt", "gt"}
    if a[1] < b[0] or (not strict and a[1] == b[0]):
        return True
    if a[0] > b[1] or (strict and a[0] == b[1]):
        return False
    return None


def simplified_expectation(engine: Engine, duty: Bound) -> Expr:
    """Remove provably constant operands before identifying observed output fields.

    The monitor still evaluates the original typed DSL with its original errors
    and short circuits. Only coverage uses this reduced expression.
    """
    fields = _fields(engine)

    antecedent = None
    if duty.spec.kind == "invariant":
        antecedent = duty.when
    elif duty.spec.kind == "transition":
        # Bare state names in 'when' denote the old state; in 'expect' they
        # denote the new state. A parameter retains its binding on both sides.
        action = next(a for a in engine.model.actions if a.id == duty.spec.action)
        before_names = (
            fields | {"active_player", "game_result"}
        ) - action.params.keys()

        def before(expr: Expr) -> Expr:
            if expr.op == "name" and expr.value in before_names:
                return Expr("name", expr.kind, "pre_" + str(expr.value))
            if not expr.children:
                return expr
            return Expr(
                expr.op, expr.kind, children=tuple(before(c) for c in expr.children)
            )

        antecedent = before(duty.when)

    def simplify(expr: Expr) -> Expr:
        if expr == antecedent:
            # The state monitor enters the expectation only under this predicate.
            return Expr("literal", BOOL, True)
        if expr.op == "literal":
            return expr
        if expr.op == "name":
            name = str(expr.value)
            domain = _domain(engine, duty, name)
            if isinstance(domain, Range) and domain.min == domain.max:
                return Expr("literal", expr.kind, domain.min)
            if isinstance(domain, EnumField) and len(domain.values) == 1:
                return Expr("literal", expr.kind, domain.values[0])
            if (
                duty.spec.kind == "transition"
                and name not in fields
                and name.startswith("post_")
                and name[5:] in fields
            ):
                return Expr("name", expr.kind, name[5:])
            return expr
        children = tuple(simplify(child) for child in expr.children)
        result = Expr(expr.op, expr.kind, children=children)
        if expr.op in {"and", "or"}:
            absorbing = expr.op == "or"
            if any(x.op == "literal" and x.value == absorbing for x in children) or any(
                _opposites(a, b) for a, b in combinations(children, 2)
            ):
                return Expr("literal", BOOL, absorbing)
            live = tuple(x for x in children if x.op != "literal")
            if not live:
                return Expr("literal", BOOL, not absorbing)
            if len(live) == 1:
                return live[0]
            return Expr(expr.op, expr.kind, children=live)
        if expr.op == "sub" and children[0] == children[1]:
            return Expr("literal", expr.kind, 0)
        fixed = _fixed_comparison(engine, duty, result)
        if fixed is not None:
            return Expr("literal", BOOL, fixed)
        if all(x.op == "literal" for x in children):
            try:
                return Expr("literal", expr.kind, result.evaluate({}))
            except ValueError:
                pass  # Overflow still belongs to the original checker.
        if expr.op == "not" and children[0].op == "not":
            return children[0].children[0]
        return result

    return simplify(duty.expect)


@dataclass
class _Index:
    # Store variable-level reads per destination field. A display graph can
    # truncate individual effects and is therefore unsuitable for gap claims.
    fields: set[str]
    actions: set[str]
    guards: dict[str, set[str]]
    writes: dict[str, dict[str, set[str]]]
    writers: dict[str, set[str]]
    outcome: set[str]
    terminal: set[str]


def _index(engine: Engine) -> _Index:
    fields = _fields(engine)
    exprs = engine.compiled.expressions
    outcome = (
        set().union(
            *(
                exprs[("outcomes", i, "when")].refs
                for i in range(len(engine.model.outcomes))
            )
        )
        & fields
    )
    terminal = set(exprs[("terminal",)].refs & fields) | outcome
    guards = {}
    writes: dict[str, dict[str, set[str]]] = {}
    writers: dict[str, set[str]] = defaultdict(set)
    for i, action in enumerate(engine.model.actions):
        guards[action.id] = terminal | (exprs[("actions", i, "guard")].refs & fields)
        writes[action.id] = {}
        for j, effect in enumerate(action.effects):
            path = ("actions", i, "effects", j)
            target, key, _ = effect_target(effect)
            sources = writes[action.id].setdefault(target, set())
            sources.update(
                (exprs[(*path, "if")].refs | exprs[(*path, key)].refs) & fields
            )
            if not isinstance(effect, SetEffect):
                sources.add(target)
            writers[target].add(action.id)
    return _Index(fields, set(guards), guards, writes, writers, outcome, terminal)


@dataclass
class _Upstream:
    reads: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    writes: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    variables: set[str] = field(default_factory=set)
    actions: set[str] = field(default_factory=set)


def _upstream(
    index: _Index, direct: set[str], seeds: set[str], acceptance: bool
) -> _Upstream:
    result = _Upstream()
    fields = set(seeds)
    for name in direct & index.actions:
        sources = result.reads[name]
        sources.update(index.guards[name])
        if acceptance:
            # Any effect can reject the whole atomic move.
            for inputs in index.writes[name].values():
                sources.update(inputs)
            result.writes[name].update(index.writes[name])
        fields.update(sources)
    result.actions.update(direct & index.actions)
    while fields:
        name = fields.pop()
        if name in result.variables:
            continue
        result.variables.add(name)
        for writer in index.writers.get(name, ()):
            result.actions.add(writer)
            sources = index.writes[writer][name] | index.guards[writer]
            result.reads[writer].update(sources)
            result.writes[writer].add(name)
            fields.update(sources - result.variables)
    return result


def _lists(mapping: Mapping[str, set[str]]) -> dict[str, list[str]]:
    return {name: sorted(names) for name, names in sorted(mapping.items()) if names}


def _duty(engine: Engine, index: _Index, b: Bound, expectation: Expr) -> StaticDuty:
    p = b.spec
    direct = action_references(p)
    all_names = b.when.refs | b.expect.refs | b.exempt.refs | b.balance.refs
    reads = state_variable_names(engine, b, all_names) | set(p.fields)
    targets = set()
    if p.kind in {"invariant", "transition", "response", "reachability"}:
        targets = state_variable_names(engine, b, expectation.refs, post_only=True)
    if p.rotation:
        reads.add(p.rotation.field)
        targets.add(p.rotation.field)
    targets.update(name for name in p.fields if p.weights.get(name, 1))
    actions = {p.action} if p.action and p.kind != "response" else index.actions
    effects = {}
    for action in engine.model.actions:
        if action.id not in actions:
            continue
        output = targets & index.writes[action.id].keys()
        if action.actors and set(b.players).isdisjoint(action.actors):
            # State monitors can see other seats' shared fields. Edge monitors
            # select the moving seat before checking the obligation.
            output = (
                output & set(engine.shared_names)
                if p.kind in {"invariant", "response", "reachability"}
                else set()
            )
        effects[action.id] = output
    candidates = {name for name, output in effects.items() if output}
    exemption_only = (
        p.criterion in {"ownership", "precondition"}
        and expectation.op == "literal"
        and expectation.value is True
    )
    if p.action and (
        (p.kind in {"permission", "action_limit"} and not exemption_only)
        or (
            p.kind == "transition"
            and (
                targets
                or p.prerequisite_actions
                or expectation.op != "literal"
                or expectation.value is False
            )
        )
    ):
        candidates.add(p.action)
    if p.fulfill_action:
        candidates.add(p.fulfill_action)
    if p.fields and targets:
        candidates.update(actions)
    seeds = set(reads)
    if (
        {"game_result", "pre_game_result", "post_game_result"} & all_names
    ) and "game_result" not in index.fields:
        seeds.update(index.outcome)
    if p.kind in {"terminal", "deadlock", "closed_cycle", "response"}:
        seeds.update(index.terminal)
    controls = direct | (
        index.actions if p.kind in {"deadlock", "closed_cycle"} else set()
    )
    upstream = _upstream(
        index, controls, seeds, p.kind in {"permission", "deadlock", "closed_cycle"}
    )
    return StaticDuty(
        direct_actions=sorted(direct),
        assertion_actions=sorted(candidates),
        read_variables=sorted(reads),
        constraint_variables=sorted(targets),
        pre_variables=sorted(
            state_variable_names(
                engine, b, b.when.refs | b.exempt.refs | b.balance.refs
            )
            | state_variable_names(
                engine,
                b,
                (
                    r
                    for r in b.expect.refs
                    if r.startswith("pre_") and r not in index.fields
                ),
            )
        ),
        constrained_effects=_lists(effects),
        indirect_actions=sorted(upstream.actions - direct),
        indirect_variables=sorted(upstream.variables - reads),
        dependency_reads=_lists(upstream.reads),
        dependency_writes=_lists(upstream.writes),
    )


def _scope(b: Bound) -> tuple[object, ...]:
    p = b.spec
    return (
        p.kind,
        p.criterion,
        p.action,
        b.when.key,
        b.exempt.key,
        tuple(sorted((v, p.weights.get(v, 1)) for v in p.fields)),
        b.balance.key,
        p.within,
        p.limit,
        p.reset_action,
        p.fulfill_action,
        tuple(p.prerequisite_actions),
        (p.rotation.field, tuple(p.rotation.order)) if p.rotation else None,
    )


def static_coverage(engine: Engine, duties: list[Bound]) -> StaticCoverage:
    """Summarize direct reads, possible constrained outcomes, and upstream dependencies."""
    index = _index(engine)
    rows = {}
    groups: dict[tuple[object, ...], list[tuple[Bound, Expr]]] = defaultdict(list)
    duplicate: list[tuple[str, str]] = []
    conflict: list[tuple[str, str]] = []
    for b in duties:
        expect = simplified_expectation(engine, b)
        rows[b.spec.id] = _duty(engine, index, b, expect)
        group = groups[_scope(b)]
        for other, previous in group:
            a, z = sorted((b.spec.id, other.spec.id))
            pair = (a, z)
            if previous == expect:
                if b.players == other.players and b.spec.params == other.spec.params:
                    duplicate.append(pair)
                continue
            if set(b.players).isdisjoint(other.players) or any(
                b.spec.params[k] != other.spec.params[k]
                for k in b.spec.params.keys() & other.spec.params.keys()
            ):
                continue
            if b.spec.kind in {
                "permission",
                "terminal",
                "transition",
                "invariant",
            } and b.spec.criterion not in {"ownership", "precondition"}:
                domains = necessary_values(expect)
                old = necessary_values(previous)
                if _opposites(expect, previous) or (
                    b.spec.kind in {"invariant", "transition"}
                    and any(
                        domains[v].isdisjoint(old[v])
                        for v in domains.keys() & old.keys()
                    )
                ):
                    conflict.append(pair)
        group.append((b, expect))
    return StaticCoverage(
        duties=rows,
        unreferenced_actions=sorted(
            index.actions.difference(*(row.direct_actions for row in rows.values()))
        ),
        unobserved_variables=sorted(
            index.fields.difference(*(row.read_variables for row in rows.values()))
        ),
        duplicate_candidates=sorted(duplicate),
        conflict_candidates=sorted(conflict),
    )

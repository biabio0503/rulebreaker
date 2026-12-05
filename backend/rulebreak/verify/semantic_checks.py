"""Compile evidence independently from executable actions and evaluate atomic observations."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import cast

from rulebreak.dsl.expressions import Expr, Scalar
from rulebreak.dsl.properties import PropertyBinder, PropertyError
from rulebreak.dsl.schema import SetEffect
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, State, Step

from .board_types import Choice, Location, location, move_key, precise
from .coverage_monitor import DutyObservations, observe_duties
from .semantic_types import Basis, SemanticProperty, SemanticRequest, SemanticWitness

_EDGE_KINDS = {
    "transition",
    "permission",
    "resource_growth",
    "resource_conservation",
    "action_limit",
}


@dataclass(frozen=True)
class Bound:
    spec: SemanticProperty
    path: Path
    players: tuple[str, ...]
    when: Expr
    expect: Expr
    exempt: Expr
    balance: Expr
    basis: Basis
    offset: int


def env(engine: Engine, state: State, actor: str) -> dict[str, Scalar]:
    snapshot = engine.snapshot(state, actor)
    values = {
        **snapshot["state"],
        **snapshot["contribution"],
        "reward": snapshot["reward"],
    }
    if "active_player" not in values:
        values["active_player"] = actor
    if engine.model.outcomes and "game_result" not in values:
        values["game_result"] = engine.outcome(state, actor) or "undecided"
    return values


def prefix(values: dict[str, Scalar], name: str) -> dict[str, Scalar]:
    return {name + k: v for k, v in values.items()}


def total(engine: Engine, state: State, prop: SemanticProperty) -> int:
    units = 0
    for i, actor in enumerate(engine.actors):
        values = env(engine, state, actor)
        for field in prop.fields:
            if i == 0 or field not in engine.shared_names:
                units += cast(int, values[field]) * prop.weights.get(field, 1)
    return units


def with_fields(
    facts: dict[str, Scalar], values: dict[str, Scalar], names: frozenset[str]
) -> dict[str, Scalar]:
    """Keep monitor facts and equally named DSL bindings distinguishable in evidence."""
    return facts | {
        f"field.{name}" if name in facts else name: values[name] for name in names
    }


def fact(
    bound: Bound,
    actor: str,
    expected: Scalar,
    actual: Scalar,
    observed: dict[str, Scalar],
) -> SemanticWitness:
    spec = bound.spec
    return SemanticWitness(
        kind=spec.criterion or spec.kind,
        property_id=spec.id,
        basis=bound.basis,
        source=spec.source,
        actor=actor,
        expected=expected,
        actual=actual,
        observed=observed,
        locations=[],
    )


class Checks:
    """One monitor slot per history-sensitive obligation and selected player."""

    def __init__(self, c: Engine, request: SemanticRequest):
        self.c = c
        specs = list(request.properties)
        paths: list[Path] = [("properties", i) for i in range(len(specs))]
        for i, prop in enumerate(c.model.obligations):
            specs.append(prop)
            paths.append(("obligations", i))
        ids = {prop.id for prop in specs}

        def available_id(key: str) -> str:
            stem = key
            suffix = 1
            while key in ids:
                key = f"{stem}_{suffix}"
                suffix += 1
            ids.add(key)
            return key

        if request.mode == "rules" or request.include_rule_checks:
            for i, condition in enumerate(c.model.invariants):
                paths.append(("invariants", i))
                specs.append(
                    SemanticProperty(
                        id=available_id(f"invariant_{i}"),
                        kind="invariant",
                        expect=condition,
                        source=f"invariants[{i}]",
                    )
                )
            if c.model.terminal is not False or c.model.outcomes:
                for kind in ("deadlock", "closed_cycle"):
                    if any(p.kind == kind for p in specs):
                        continue
                    paths.append(())
                    specs.append(
                        SemanticProperty.model_validate(
                            {
                                "id": available_id(kind),
                                "kind": kind,
                                "basis": "inferred",
                                "source": "Check whether every position must permit progress to a finish.",
                            }
                        )
                    )
        binder = PropertyBinder(c.model)
        self.checks: list[Bound] = []
        self.graph: list[Bound] = []
        self.coverage: dict[str, int] = {}
        self.observations: dict[str, DutyObservations] | None = None
        self.unseen_edge_conditions: list[Bound] = []
        self.targets: set[tuple[str, str]] = set()
        slots: list[int] = []
        choices = {move_key(m): Choice(m) for m in c.moves}
        for i, spec in enumerate(specs):
            if spec.id in self.coverage:
                raise ValueError(
                    f"Choose distinct property IDs across the model and request: {spec.id}"
                )
            players = (str(spec.actor),) if spec.actor else c.actors
            try:
                bound_expr = binder.bind(spec)
            except PropertyError as exc:
                point = ".".join(map(str, (*paths[i], *exc.field)))
                raise ValueError(f"{point} ({spec.id}): {exc}") from exc
            if spec.kind == "permission" and spec.action is not None:
                templates = {m.params for m in c.moves if m.action == spec.action}
                if spec.action not in binder.actions:
                    templates.add(tuple(sorted(spec.params.items())))
                for actor in players:
                    for args in templates:
                        move = Move(actor, spec.action, args)
                        choices.setdefault(move_key(move), Choice(move))
            basis: Basis = (
                "explicit"
                if paths[i]
                and paths[i][0] in {"obligations", "invariants"}
                and spec.basis != "inferred"
                else spec.basis
            )
            offset = len(slots)
            if spec.kind in {"response", "action_limit"} or spec.prerequisite_actions:
                slots.extend([-1 if spec.kind == "response" else 0] * len(players))
            bound = Bound(
                spec,
                paths[i],
                players,
                bound_expr.when,
                bound_expr.expect,
                bound_expr.exempt,
                bound_expr.balance,
                basis,
                offset,
            )
            self.checks.append(bound)
            if spec.kind in {"reachability", "deadlock", "closed_cycle"}:
                self.graph.append(bound)
            self.coverage[spec.id] = 0
        self.response_slots = tuple(
            b.offset + i
            for b in self.checks
            if b.spec.kind == "response"
            for i in range(len(b.players))
        )
        self.initial_slots = tuple(slots)
        self.choices = tuple(choices[k] for k in sorted(choices))

    def search_choices(self, check_time: Callable[[], None]) -> tuple[Choice, ...]:
        """Omit parameter bindings whose guard is false in every reachable position."""
        model = self.c.model
        if (
            not any(a.params for a in model.actions)
            or model.terminal is not False
            or model.outcomes
            or self.graph
            or any(b.spec.kind == "permission" for b in self.checks)
        ):
            # A denial may be evidence, and finish evaluation precedes the guard.
            return self.choices
        written = {
            effect.set
            for action in model.actions
            for effect in action.effects
            if isinstance(effect, SetEffect)
        }
        fixed = {
            actor: {
                k: v
                for k, v in self.c.snapshot(self.c.initial, actor)["state"].items()
                if k not in written
            }
            for actor in self.c.actors
        }
        guards = {
            a.id: self.c.compiled.expressions[("actions", i, "guard")]
            for i, a in enumerate(model.actions)
            if a.params
        }
        choices = []
        for choice in self.choices:
            check_time()
            move = choice.candidate
            guard = guards.get(move.action)
            if guard is not None:
                # Use the interpreter's evaluation order. If a mutable value is
                # needed, or an arithmetic error occurs, keep the runtime check.
                try:
                    if not guard.evaluate(fixed[move.actor] | dict(move.params)):
                        continue
                except ValueError:
                    pass
            choices.append(choice)
        return tuple(choices)

    def observe_search(self) -> dict[str, DutyObservations]:
        """Attach coverage only to the monitors owned by the live B traversal."""
        self.observations = observe_duties(self.c, self.checks)
        self.unseen_edge_conditions = [
            b for b in self.checks if b.spec.kind in _EDGE_KINDS
        ]
        return self.observations

    def observe_edge_conditions(
        self, state: State, views: dict[str, dict[str, Scalar]]
    ) -> None:
        """Record reached pre-states independently of permission to take the move."""
        if self.observations is None:
            return
        pending = []
        for duty in self.unseen_edge_conditions:
            row = self.observations[duty.spec.id]
            if duty.when.op == "literal":
                row.related_state_reached = bool(duty.when.value)
                continue
            if row.related_state_reached:
                continue
            for actor in duty.players:
                try:
                    if actor not in views:
                        views[actor] = env(self.c, state, actor)
                    old = views[actor]
                    before = (
                        old | prefix(old, "pre_") | duty.spec.params
                        if duty.spec.action
                        else old
                    )
                    if duty.when.evaluate(before):
                        row.related_state_reached = True
                        break
                except ValueError:
                    # A grounded argument can still be unknown at a bare state.
                    # Only real monitor checks can change the verifier's verdict.
                    continue
            if not row.related_state_reached:
                pending.append(duty)
        self.unseen_edge_conditions = pending

    def state(
        self,
        state: State,
        slots: list[int],
        move: Move | None,
        outputs: frozenset[str] | set[str] = frozenset(),
    ) -> list[SemanticWitness]:
        out = []
        views: dict[str, dict[str, Scalar]] = {}
        for b in self.checks:
            p = b.spec
            if p.kind not in {"invariant", "terminal", "response", "reachability"}:
                continue
            row = self.observations[p.id] if self.observations is not None else None
            for i, actor in enumerate(b.players):
                if actor not in views:
                    views[actor] = env(self.c, state, actor)
                view = views[actor]
                if p.criterion == "victory" and "game_result" not in view:
                    view = view | {"game_result": "undecided"}
                applied = bool(b.when.evaluate(view))
                scoped = (
                    p.kind != "response"
                    or p.action is None
                    or (
                        move is not None
                        and move.actor == actor
                        and self.matches(p, move)
                    )
                )
                trigger = applied and scoped
                visible_writes = outputs
                if row is not None:
                    if move and move.actor != actor:
                        visible_writes = outputs.intersection(self.c.shared_names)
                    if scoped:
                        row.scope(applied)
                    if p.kind != "reachability" and applied:
                        row.related_state_reached = True
                    if move and (
                        (
                            move.actor == actor
                            and (
                                move.action in row.auxiliary_actions
                                or (p.action and scoped)
                            )
                        )
                        or not row.outputs.isdisjoint(visible_writes)
                    ):
                        row.executed_actions.add(move.action)
                if p.kind == "response" and b.exempt.evaluate(view):
                    slots[b.offset + i] = -1
                    continue
                if trigger:
                    self.coverage[p.id] += 1
                    if row is not None:
                        row.applications += 1
                if p.kind == "response":
                    age = slots[b.offset + i]
                    if age < 0 and not trigger:
                        continue
                    limit = cast(int, p.within)
                    age = min(age + 1, limit)
                    fulfilled = p.fulfill_action is None or (
                        slots[b.offset + i] >= 0
                        and move is not None
                        and move.actor == actor
                        and move.action == p.fulfill_action
                    )
                    satisfied = fulfilled and bool(b.expect.evaluate(view))
                    if row is not None:
                        row.checks += 1
                        if fulfilled:
                            row.assertion(view, move, visible_writes)
                            if p.fulfill_action and move:
                                row.checked_actions.add(move.action)
                    if satisfied:
                        # One move may complete an earlier duty and open a new one.
                        if not (p.fulfill_action and trigger):
                            slots[b.offset + i] = -1
                            continue
                        age = 0
                    slots[b.offset + i] = age
                    terminal = self.c.terminal(state, actor)
                    if age >= limit or terminal:
                        if row is not None:
                            row.violations += 1
                        facts: dict[str, Scalar] = {
                            "age": age,
                            "within": limit,
                            "reason": "terminal" if terminal else "deadline",
                        }
                        if p.fulfill_action is not None:
                            facts["required_action"] = p.fulfill_action
                            facts["matched_response_move"] = fulfilled and age > 0
                        obs = with_fields(facts, view, b.expect.refs | b.when.refs)
                        out.append(fact(b, actor, True, False, obs))
                elif applied:
                    expect = bool(b.expect.evaluate(view))
                    if row is not None:
                        row.checks += 1
                        row.assertion(view, move, visible_writes)
                    if p.kind == "reachability":
                        if expect:
                            if row is not None:
                                row.related_state_reached = True
                            self.targets.add((p.id, actor))
                    else:
                        expected = expect if p.kind == "terminal" else True
                        actual = (
                            self.c.terminal(state, actor)
                            if p.kind == "terminal"
                            else expect
                        )
                        if actual != expected:
                            if row is not None:
                                row.violations += 1
                            out.append(
                                fact(
                                    b,
                                    actor,
                                    expected,
                                    actual,
                                    {k: view[k] for k in b.expect.refs | b.when.refs},
                                )
                            )
        if self.observations is not None and self.unseen_edge_conditions:
            self.observe_edge_conditions(state, views)
        return out

    @staticmethod
    def matches(p: SemanticProperty, move: Move) -> bool:
        if p.action is not None and move.action != p.action:
            return False
        if not p.params:
            return True
        args = dict(move.params)
        return all(
            k in args and precise(v) == precise(args[k]) for k, v in p.params.items()
        )

    def edge(
        self,
        step: Step,
        slots: list[int],
        outputs: frozenset[str] | set[str] = frozenset(),
    ) -> list[SemanticWitness]:
        out = []
        m = step.move
        decisions: dict[bool, Bound] = {}
        # Every monitor on this edge observes the same atomic move and actor.
        old: dict[str, Scalar] | None = None
        grounded: dict[str, Scalar] | None = None
        new: dict[str, Scalar] | None = None
        post: dict[str, Scalar] = {}
        for b in self.checks:
            p = b.spec
            if p.kind not in _EDGE_KINDS or m.actor not in b.players:
                continue
            row = self.observations[p.id] if self.observations is not None else None
            if row is not None and step.allowed and m.action in row.auxiliary_actions:
                row.executed_actions.add(m.action)
            if p.kind == "action_limit" and step.allowed and p.reset_action == m.action:
                slots[b.offset + b.players.index(m.actor)] = 0
            ready = True
            if p.prerequisite_actions and step.allowed:
                pos = b.offset + b.players.index(m.actor)
                matched = slots[pos]
                ready = matched == len(p.prerequisite_actions)
                if m.action == p.reset_action:
                    slots[pos] = 0
                elif not ready and m.action == p.prerequisite_actions[matched]:
                    slots[pos] += 1
            if not self.matches(p, m) or (not step.allowed and p.kind != "permission"):
                continue
            if row is not None and step.allowed and (p.action or row.outputs):
                row.executed_actions.add(m.action)
            if old is None:
                old = env(self.c, step.before, m.actor)
            before = old
            if p.action is not None:
                if grounded is None:
                    grounded = old | prefix(old, "pre_")
                    # An absent action has no declared parameter bindings.
                    if step.reason != "UNKNOWN_ACTION":
                        grounded.update(m.params)
                before = grounded
            applicable = (p.criterion != "interaction" or ready) and bool(
                b.when.evaluate(before)
            )
            if row is not None:
                row.scope(applicable)
                if applicable:
                    row.related_state_reached = True
            if not applicable:
                continue
            self.coverage[p.id] += 1
            if row is not None and p.criterion not in {"ownership", "precondition"}:
                row.applications += 1
            observed: dict[str, Scalar] = {"step_reason": step.reason}
            expected: Scalar
            actual: Scalar
            if p.kind == "permission":
                expected = bool(b.expect.evaluate(before))
                if p.criterion in {"ownership", "precondition"} and expected:
                    # Meeting a necessary condition does not require admission.
                    continue
                if row is not None:
                    if p.criterion in {"ownership", "precondition"}:
                        row.applications += 1
                    row.checked_actions.add(m.action)
                current = decisions.get(expected)
                if current is None or (
                    current.basis == "inferred" and b.basis != "inferred"
                ):
                    decisions[expected] = b
                actual = step.allowed
                observed = with_fields(observed, before, b.expect.refs | b.when.refs)
            elif p.kind == "transition":
                if new is None:
                    new = env(self.c, step.after, m.actor)
                    post = new | prefix(new, "post_") | dict(m.params)
                after = before | post
                expected = True
                actual = ready and bool(b.expect.evaluate(after))
                if row is not None:
                    if ready and (row.constrains_occurrence or not actual):
                        row.checked_actions.add(m.action)
                    if ready:
                        row.assertion(after, m, outputs, direct=True)
                    if p.prerequisite_actions:
                        row.checked_actions.add(m.action)
                if p.rotation:
                    field, order = p.rotation.field, p.rotation.order
                    previous_seat = cast(str, old[field])
                    successor = order[(order.index(previous_seat) + 1) % len(order)]
                    observed.update(
                        previous_turn=previous_seat,
                        expected_turn=successor,
                        next_turn=new[field],
                    )
                    if row is not None:
                        row.checked_actions.add(m.action)
                        row.checked_variables.add(field)
                    if new[field] != successor:
                        expected, actual = successor, new[field]
                if p.prerequisite_actions:
                    observed["prerequisites_met"] = ready
                observed = with_fields(observed, after, b.expect.refs)
            elif p.kind == "action_limit":
                pos = b.offset + b.players.index(m.actor)
                expected = cast(int, p.limit)
                actual = min(slots[pos] + 1, expected + 1)
                slots[pos] = actual
                if row is not None:
                    row.checked_actions.add(m.action)
                if actual <= expected:
                    if row is not None:
                        row.checks += 1
                    continue
            else:
                previous = total(self.c, step.before, p)
                expected = previous + cast(int, b.balance.evaluate(before))
                actual = total(self.c, step.after, p)
                observed["total_before"] = previous
                if row is not None:
                    row.checked_outputs(row.outputs, m, outputs, direct=True)
                if p.kind == "resource_growth" and actual <= expected:
                    if row is not None:
                        row.checks += 1
                    continue
            if row is not None:
                row.checks += 1
            if precise(expected) != precise(actual):
                if row is not None:
                    row.violations += 1
                out.append(fact(b, m.actor, expected, actual, observed))
        if len(decisions) == 2:
            must, forbid = decisions[True], decisions[False]
            inferred = "inferred" in {must.basis, forbid.basis}
            sites = [
                Location(side="intent", path=list(duty.path))
                if duty.path[0] == "properties"
                else location(self.c.compiled, "candidate", duty.path)
                for duty in (must, forbid)
            ]
            out.append(
                SemanticWitness(
                    kind="contradiction",
                    property_id=f"conflict.{must.spec.id}.{forbid.spec.id}",
                    basis="inferred" if inferred else "structural",
                    certainty="POTENTIAL_RISK" if inferred else "CONFIRMED",
                    source=f"{must.spec.source} / {forbid.spec.source}",
                    actor=m.actor,
                    expected="one consistent permission",
                    actual="both required and prohibited",
                    observed={
                        "requires_legal": must.spec.id,
                        "requires_denied": forbid.spec.id,
                        "allowed": step.allowed,
                    },
                    causes=sites,
                    locations=sites,
                )
            )
        return out

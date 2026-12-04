"""Compile and evaluate explicit user properties independently of the candidate's rules."""

from __future__ import annotations

from dataclasses import dataclass

from rulebreak.blame.invariant import state_sources
from rulebreak.dsl.expressions import (
    BOOL,
    INT,
    Expr,
    Scalar,
    TypeSpec,
    parse_expression,
)
from rulebreak.dsl.properties import field_type
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, State, Step

from .board_types import (
    BoardProperty,
    Choice,
    Location,
    Witness,
    World,
    location,
    move_key,
    precise,
    rule_locations,
)


@dataclass(frozen=True)
class Assertion:
    source: BoardProperty
    index: int
    when: Expr
    expect: Expr


@dataclass(frozen=True)
class ResponseRule:
    prop: Assertion
    actor: str
    limit: int
    exemption: Expr


def _bind(base: dict[str, TypeSpec], extra: dict[str, TypeSpec]) -> dict[str, TypeSpec]:
    if base.keys() & extra.keys():
        raise ValueError(
            "A field conflicts with an automatically scoped property name."
        )
    return base | extra


class IntentCheck:
    def __init__(self, engine: Engine, properties: list[BoardProperty]):
        self.c = engine
        if not properties or len({p.id for p in properties}) != len(properties):
            raise ValueError(
                "Supply at least one independently named property, with unique IDs."
            )
        self.coverage = dict.fromkeys((p.id for p in properties), 0)
        self.states: list[Assertion] = []
        self.responses: list[ResponseRule] = []
        self.edges: dict[str, list[Assertion]] = {}
        action_map = {a.id: a for a in engine.model.actions}
        base = (
            {k: field_type(v) for k, v in engine.model.state.items()}
            | dict.fromkeys(engine.contribution_names, INT)
            | {"reward": INT}
        )
        choices = {move_key(m): Choice(m) for m in engine.moves}
        for i, p in enumerate(properties):
            if p.actor is not None and p.actor not in engine.actors:
                raise ValueError(f"{p.id}: select an actor declared by this model.")
            if p.kind == "response":
                action = action_map.get(p.action) if p.action is not None else None
                if p.action is not None and (
                    action is None or p.params.keys() - action.params.keys()
                ):
                    raise ValueError(f"{p.id}: unknown trigger action or parameter.")
                assert p.within is not None
                prop = Assertion(
                    p,
                    i,
                    parse_expression(p.when, base, BOOL),
                    parse_expression(p.expect, base, BOOL),
                )
                exempt = parse_expression(p.exempt_when, base, BOOL)
                for actor in engine.actors if p.actor is None else (p.actor,):
                    self.responses.append(ResponseRule(prop, actor, p.within, exempt))
                continue
            syms = base
            after = syms
            if p.action is not None:
                a = action_map.get(p.action)
                param_types = (
                    {k: field_type(v) for k, v in a.params.items()} if a else {}
                )
                if a and p.params.keys() - param_types.keys():
                    raise ValueError(
                        f"{p.id}: a parameter name is absent from the selected action."
                    )
                if a is None and p.kind == "transition":
                    raise ValueError(
                        f"{p.id}: transition action is absent; express a required move as permission."
                    )
                syms = _bind(base, {f"pre_{k}": v for k, v in base.items()})
                syms = _bind(syms, param_types)
                after = (
                    _bind(syms, {f"post_{k}": v for k, v in base.items()})
                    if p.kind == "transition"
                    else syms
                )
                templates = [m.params for m in engine.moves if m.action == p.action]
                if not a or p.params.keys() == param_types.keys():
                    if not a and p.params.keys() & syms.keys():
                        raise ValueError(f"{p.id}: a parameter shadows a state symbol.")
                    templates.append(tuple(sorted(p.params.items())))
                for actor in engine.actors if p.actor is None else (p.actor,):
                    for args in templates:
                        m = Move(actor, p.action, args)
                        choices.setdefault(move_key(m), Choice(m))
            try:
                assertion = Assertion(
                    p,
                    i,
                    parse_expression(p.when, syms, BOOL),
                    parse_expression(p.expect, after, BOOL),
                )
            except ValueError as e:
                raise ValueError(f"{p.id}: {e}") from e
            if p.action is None:
                self.states.append(assertion)
            else:
                self.edges.setdefault(p.action, []).append(assertion)
        self.choices = tuple(choices[k] for k in sorted(choices))

    def env(self, state: State, actor: str) -> dict[str, Scalar]:
        s = self.c.snapshot(state, actor)
        return {**s["state"], **s["contribution"], "reward": s["reward"]}

    def evaluate(
        self,
        prop: Assertion,
        actor: str,
        env: dict[str, Scalar],
        after: dict[str, Scalar],
        actual: bool | None,
        step: Step | None,
    ) -> Witness | None:
        if not prop.when.evaluate(env):
            return None
        self.coverage[prop.source.id] += 1
        expectation = bool(prop.expect.evaluate(after))
        expected = True if actual is None else expectation
        got = expectation if actual is None else actual
        if got == expected:
            return None
        kind = prop.source.kind
        observed = {k: after[k] for k in sorted(prop.expect.refs)}
        if step is not None:
            key = "$step_reason" if "step_reason" in observed else "step_reason"
            observed[key] = step.reason
        # Value provenance needs the complete accepted prefix, known only after BFS
        # reconstructs this witness. Permission/terminal diagnostics point to a rule.
        responsible = (
            []
            if kind in {"invariant", "transition"}
            else rule_locations(self.c, "candidate", step, kind, None)
        )
        return Witness(
            kind=kind,
            property_id=prop.source.id,
            actor=actor,
            expected=expected,
            actual=got,
            observed=observed,
            locations=[
                Location(side="intent", path=["properties", prop.index, "expect"]),
                *responsible,
            ],
        )

    def value_locations(self, witness: Witness, moves: list[Move]) -> list[Location]:
        """Explain a violated predicate from the states it actually read."""
        steps = self.c.replay(moves).steps
        actor = witness.actor
        intent_locations = list(witness.locations)
        paths: list[Path] = []
        if witness.kind == "invariant":
            prop = next(p for p in self.states if p.source.id == witness.property_id)
            paths.extend(
                state_sources(self.c, actor, prop.when.refs | prop.expect.refs, steps)
            )
        else:
            move = steps[-1].move
            prop = next(
                p for p in self.edges[move.action] if p.source.id == witness.property_id
            )
            fields = (
                set(self.c.model.state) | set(self.c.contribution_names) | {"reward"}
            )
            pre = {
                name.removeprefix("pre_") if name not in fields else name
                for name in prop.when.refs
            }
            post: set[str] = set()
            for name in prop.expect.refs:
                if name in fields:
                    post.add(name)
                elif name.startswith("pre_"):
                    pre.add(name[4:])
                elif name.startswith("post_"):
                    post.add(name[5:])
            paths.extend(state_sources(self.c, actor, post, steps))
            paths.extend(state_sources(self.c, actor, pre, steps[:-1]))
            index = next(
                i for i, a in enumerate(self.c.model.actions) if a.id == move.action
            )
            base: Path = ("actions", index)
            paths.append((*base, "id"))
            used_params = (prop.when.refs | prop.expect.refs) & dict(move.params).keys()
            paths.extend((*base, "params", key) for key in sorted(used_params))
        if prop.source.when is not True:
            intent_locations.append(
                Location(side="intent", path=["properties", prop.index, "when"])
            )
        return intent_locations + [
            location(self.c.compiled, "candidate", path)
            for path in dict.fromkeys(paths)
        ]

    def observe(self, world: World, cm: Step | None, rm: Step | None) -> Witness | None:
        for p in self.states:
            for actor in self.c.actors if p.source.actor is None else (p.source.actor,):
                env = self.env(world[0], actor)
                actual = (
                    self.c.terminal(world[0], actor)
                    if p.source.kind == "terminal"
                    else None
                )
                w = self.evaluate(p, actor, env, env, actual, cm)
                if w:
                    return w
        return None

    def arrive(self, world: World, step: Step | None) -> tuple[World, Witness | None]:
        """Advance each actor's oldest outstanding deadline after an accepted action."""
        witness = self.observe(world, step, None)
        if witness or not self.responses:
            return world, witness
        old = world[2] if world[2] else (-1,) * len(self.responses)
        ages = list(old)
        for i, duty in enumerate(self.responses):
            env = self.env(world[0], duty.actor)
            prop = duty.prop.source
            if duty.exemption.evaluate(env):
                ages[i] = -1
                continue
            trigger = prop.action is None or (
                step is not None
                and step.move.actor == duty.actor
                and step.move.action == prop.action
                and all(
                    k in dict(step.move.params)
                    and precise(dict(step.move.params)[k]) == precise(v)
                    for k, v in prop.params.items()
                )
            )
            trigger = trigger and bool(duty.prop.when.evaluate(env))
            if trigger:
                self.coverage[prop.id] += 1
            if old[i] < 0 and not trigger:
                continue
            age = old[i] + 1 if old[i] >= 0 else 0
            if duty.prop.expect.evaluate(env):
                ages[i] = -1
                continue
            terminal = self.c.terminal(world[0], duty.actor)
            if terminal or age >= duty.limit:
                fields: dict[str, Scalar] = {
                    k: env[k]
                    for k in sorted(duty.prop.expect.refs | duty.prop.when.refs)
                }
                observed: dict[str, Scalar] = {
                    f"state_{k}": v for k, v in fields.items()
                }
                observed.update(
                    {
                        "age": age,
                        "within": duty.limit,
                        "reason": "terminal" if terminal else "deadline",
                    }
                )
                locations = [
                    Location(
                        side="intent", path=["properties", duty.prop.index, "expect"]
                    ),
                    Location(
                        side="intent", path=["properties", duty.prop.index, "within"]
                    ),
                ]
                if terminal:
                    locations.extend(
                        rule_locations(self.c, "candidate", step, "terminal", None)
                    )
                elif step is not None:
                    locations.extend(
                        rule_locations(self.c, "candidate", step, "transition", None)
                    )
                return world, Witness(
                    kind="response",
                    property_id=prop.id,
                    actor=duty.actor,
                    expected=True,
                    actual=False,
                    observed=observed,
                    locations=locations,
                )
            ages[i] = age
        return (world[0], None, tuple(ages)), None

    def edge(self, world: World, choice: Choice) -> tuple[World | None, Witness | None]:
        move = choice.candidate
        step = self.c.step(world[0], move)
        if step.reason == "EVALUATION_ERROR":
            raise ValueError("A modeled transition could not be evaluated.")
        params = dict(move.params)
        for p in self.edges.get(move.action, []):
            if p.source.actor not in (None, move.actor) or any(
                k not in params or precise(params[k]) != precise(v)
                for k, v in p.source.params.items()
            ):
                continue
            if not step.allowed and p.source.kind == "transition":
                continue
            old = self.env(step.before, move.actor)
            env = {**old, **{f"pre_{k}": v for k, v in old.items()}, **params}
            after = env
            actual: bool | None = step.allowed
            if p.source.kind == "transition":
                new = self.env(step.after, move.actor)
                after = {**env, **new, **{f"post_{k}": v for k, v in new.items()}}
                actual = None
            w = self.evaluate(p, move.actor, env, after, actual, step)
            if w:
                return None, w
        if not step.allowed:
            return None, None
        next_world: World = (step.after, None, world[2])
        return self.arrive(next_world, step)

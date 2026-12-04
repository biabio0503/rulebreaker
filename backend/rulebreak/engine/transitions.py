"""Snapshot-based evaluation of bounded reward models."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from itertools import product
from typing import TypeVar, cast

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Expr, Scalar
from rulebreak.dsl.schema import (
    BoolField,
    Domain,
    EnumField,
    PlayerSetup,
    ResultKind,
    RewardEffect,
    SetEffect,
    in_domain,
)

from .types import EffectResult, Move, Snapshot, State, Step, Trace

T = TypeVar("T")


def _replace(values: tuple[T, ...], index: int, value: T) -> tuple[T, ...]:
    return (*values[:index], value, *values[index + 1 :])


def _options(domain: Domain) -> Iterable[Scalar]:
    if isinstance(domain, BoolField):
        return (False, True)
    if isinstance(domain, EnumField):
        return sorted(domain.values)
    return range(domain.min, domain.max + 1)


class _Rejected(ValueError):
    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason


class _ObservedValues(dict[str, Scalar]):
    """Record names actually evaluated, including expression short-circuiting."""

    def __init__(self, values: dict[str, Scalar]):
        super().__init__(values)
        self.reads: set[str] = set()

    def __getitem__(self, name: str) -> Scalar:
        self.reads.add(name)
        return super().__getitem__(name)


@dataclass(frozen=True, slots=True)
class _StepInputs:
    state: State
    actor: str
    snapshot: Snapshot
    values: dict[str, Scalar]
    terminal: bool


class Engine:
    """Evaluate actions against one compiled revision, with no clock or I/O."""

    def __init__(self, compiled: Compiled, *, reuse_step_inputs: bool = False):
        self._reuse_step_inputs = reuse_step_inputs
        self._last_inputs: _StepInputs | None = None
        self.compiled = compiled
        self.model = model = compiled.model
        self.actors = tuple(sorted(model.actors))
        self._actor_index = {actor: i for i, actor in enumerate(self.actors)}
        self._action_index = {action.id: i for i, action in enumerate(model.actions)}
        self.shared_names = tuple(
            sorted(k for k, v in model.state.items() if v.scope == "shared")
        )
        self.local_names = tuple(
            sorted(k for k, v in model.state.items() if v.scope == "actor")
        )
        self._shared_fields = frozenset(self.shared_names)
        self.contribution_names = tuple(sorted(model.contribution))
        seats = [model.setup.get(actor) or PlayerSetup() for actor in self.actors]
        self.initial = State(
            compiled.digest,
            tuple(model.state[k].initial for k in self.shared_names),
            tuple(
                tuple(
                    seat.state.get(k, model.state[k].initial) for k in self.local_names
                )
                for seat in seats
            ),
            tuple(
                model.reward.initial if seat.reward is None else seat.reward
                for seat in seats
            ),
            tuple(
                tuple(
                    seat.contribution.get(k, model.contribution[k].initial)
                    for k in self.contribution_names
                )
                for seat in seats
            ),
        )
        choices = []
        for action in model.actions:
            names = sorted(action.params)
            for args in product(*(_options(action.params[k]) for k in names)):
                for actor in action.actors or self.actors:
                    choices.append(
                        Move(actor, action.id, tuple(zip(names, args, strict=True)))
                    )
        self.moves = tuple(sorted(choices))

    def snapshot(self, state: State, actor: str) -> Snapshot:
        """Return fresh dictionaries; modifying them cannot affect any engine state."""
        if state.revision_hash != self.compiled.digest:
            raise _Rejected(
                "STALE_REVISION", "Replay the trace against its original revision."
            )
        if actor not in self._actor_index:
            raise _Rejected("UNKNOWN_ACTOR", "Select a declared actor.")
        index = self._actor_index[actor]
        fields = dict(zip(self.local_names, state.local[index], strict=True))
        fields.update(zip(self.shared_names, state.shared, strict=True))
        return {
            "state": fields,
            "reward": state.rewards[index],
            "contribution": dict(
                zip(self.contribution_names, state.contributions[index], strict=True)
            ),
        }

    @staticmethod
    def _env(snapshot: Snapshot, actor: str) -> dict[str, Scalar]:
        return {
            "active_player": actor,
            **snapshot["state"],
            **snapshot["contribution"],
            "reward": snapshot["reward"],
        }

    def endpoint(self, state: State, actor: str) -> bool:
        """Whether this actor's view is eligible for comparison at this endpoint."""
        env = self._env(self.snapshot(state, actor), actor)
        return bool(self.compiled.expressions[("endpoint",)].evaluate(env))

    def initial_path(self, actor: str, field: str) -> tuple[str, ...]:
        """Locate the actual source of an actor's starting value."""
        setup = self.model.setup.get(actor)
        if field == "reward":
            if setup and setup.reward is not None:
                return ("setup", actor, "reward")
            return ("reward", "initial")
        group = "contribution" if field in self.contribution_names else "state"
        if setup and field in (setup.state if group == "state" else setup.contribution):
            return ("setup", actor, group, field)
        return (group, field, "initial")

    def winning_rule(self, state: State) -> tuple[int, set[str]] | None:
        """Return the first matching global finish rule and all matching actors."""
        for i in range(len(self.model.outcomes)):
            expr = self.compiled.expressions[("outcomes", i, "when")]
            matches = {
                a
                for a in self.actors
                if expr.evaluate(self._env(self.snapshot(state, a), a))
            }
            if matches:
                return i, matches
        return None

    def outcome(self, state: State, actor: str) -> ResultKind | None:
        """Read the actor's declared result, including ties and simultaneous winners."""
        if actor not in self._actor_index:
            raise _Rejected("UNKNOWN_ACTOR", "Select a declared actor.")
        match = self.winning_rule(state)
        if match is None:
            return None
        index, players = match
        result = self.model.outcomes[index].result
        if result == "draw" or actor in players:
            return result
        return "loss" if result == "win" else "win"

    def terminal(self, state: State, actor: str) -> bool:
        """Evaluate the declared terminal condition for one actor."""
        env = self._env(self.snapshot(state, actor), actor)
        return (
            bool(self.compiled.expressions[("terminal",)].evaluate(env))
            or self.winning_rule(state) is not None
        )

    def invariants(self, state: State) -> tuple[str, ...]:
        """List violated stable actor/constraint IDs; evaluation errors propagate."""
        return tuple(rule for rule, _ in self.invariant_failures(state))

    def invariant_failures(
        self, state: State
    ) -> Iterator[tuple[str, dict[str, Scalar]]]:
        """Yield each failing rule with the bindings used for its evaluation."""
        for actor in self.actors:
            env = self._env(self.snapshot(state, actor), actor)
            for i in range(len(self.model.invariants)):
                if not self.compiled.expressions[("invariants", i)].evaluate(env):
                    yield f"{actor}.invariants.{i}", env

    def _effects(
        self, index: int, env: Mapping[str, Scalar], events: list[EffectResult]
    ) -> None:
        action = self.model.actions[index]
        for j, effect in enumerate(action.effects):
            path = ("actions", index, "effects", j)
            rule_id = f"{action.id}.effects.{j}"
            events.append(EffectResult(rule_id, None, False))
            condition = bool(self.compiled.expressions[(*path, "if")].evaluate(env))
            events[-1] = EffectResult(rule_id, condition, False)
            if not condition:
                continue
            field = "add_reward" if isinstance(effect, RewardEffect) else "value"
            value = self.compiled.expressions[(*path, field)].evaluate(env)
            if isinstance(effect, SetEffect):
                if not in_domain(value, self.model.state[effect.set]):
                    raise _Rejected(
                        "OUT_OF_RANGE", f"Value exceeds the domain of {effect.set}."
                    )
                events[-1] = EffectResult(
                    rule_id, True, True, assignment=(effect.set, value)
                )
            elif isinstance(effect, RewardEffect):
                events[-1] = EffectResult(
                    rule_id, True, True, reward_delta=cast(int, value)
                )
            else:
                delta = cast(int, value)
                if delta < 0:
                    raise _Rejected(
                        "NEGATIVE_CONTRIBUTION",
                        "Contribution increments must be nonnegative.",
                    )
                events[-1] = EffectResult(
                    rule_id,
                    True,
                    True,
                    contribution_delta=((effect.add_contribution, delta),),
                )

    def _commit(
        self, before: State, actor: str, snapshot: Snapshot, events: list[EffectResult]
    ) -> State:
        reward = snapshot["reward"]
        ledger = snapshot["contribution"]
        fields = snapshot["state"]
        if self._reuse_step_inputs:
            ledger = ledger.copy()
            fields = fields.copy()
        changed_shared = changed_local = changed_ledger = False
        for event in events:
            reward += event.reward_delta
            for name, delta in event.contribution_delta:
                ledger[name] += delta
                changed_ledger |= delta != 0
            if event.assignment is not None:
                name, value = event.assignment
                if fields[name] is not value:
                    if name in self._shared_fields:
                        changed_shared = True
                    else:
                        changed_local = True
                fields[name] = value
        if not self.model.reward.min <= reward <= self.model.reward.max:
            raise _Rejected("OUT_OF_RANGE", "Total reward exceeds its declared bounds.")
        for name, amount in ledger.items():
            limits = self.model.contribution[name]
            if not limits.min <= amount <= limits.max:
                raise _Rejected(
                    "OUT_OF_RANGE", f"Total contribution exceeds the bounds of {name}."
                )
        index = self._actor_index[actor]
        # The state is immutable. Most moves touch only one component, so
        # reuse the other complete actor rows across all successor worlds.
        shared = before.shared
        local = before.local
        rewards = before.rewards
        contributions = before.contributions
        if changed_shared:
            shared = tuple(fields[k] for k in self.shared_names)
        if changed_local:
            local = _replace(local, index, tuple(fields[k] for k in self.local_names))
        if reward != before.rewards[index]:
            rewards = _replace(rewards, index, reward)
        if changed_ledger:
            contributions = _replace(
                contributions, index, tuple(ledger[k] for k in self.contribution_names)
            )
        return State(before.revision_hash, shared, local, rewards, contributions)

    def step(self, state: State, move: Move) -> Step:
        """Evaluate guard and every condition/value against the same pre-action snapshot."""
        return self._step(state, move, assume_permission=False)

    def step_assuming_permission(self, state: State, move: Move) -> Step:
        """Evaluate original effects for a designer-authorized hypothetical admission.

        Check the actor exists, the action exists, the target/parameter domain,
        terminal conditions, effect conditions and all final state bounds.
        """
        return self._step(state, move, assume_permission=True)

    def _step(self, state: State, move: Move, *, assume_permission: bool) -> Step:
        guard = None
        events: list[EffectResult] = []
        try:
            cached = self._last_inputs
            if cached and cached.state is state and cached.actor == move.actor:
                snapshot = cached.snapshot
            else:
                cached = None
                snapshot = self.snapshot(state, move.actor)
            if move.action not in self._action_index:
                raise _Rejected("UNKNOWN_ACTION", "Select a declared action.")
            index = self._action_index[move.action]
            action = self.model.actions[index]
            if (
                not assume_permission
                and action.actors
                and move.actor not in action.actors
            ):
                raise _Rejected(
                    "ACTOR_RESTRICTED", "Select an actor permitted for this action."
                )
            params = None
            if move.params or action.params:
                params = dict(move.params)
                if (
                    len(params) != len(move.params)
                    or params.keys() != action.params.keys()
                ):
                    raise _Rejected(
                        "PARAMETER", "Supply each declared parameter exactly once."
                    )
                if any(not in_domain(v, action.params[k]) for k, v in params.items()):
                    raise _Rejected(
                        "PARAMETER",
                        "Select a value inside the declared parameter domain.",
                    )
            if cached is None:
                env = self._env(snapshot, move.actor)
                terminal = bool(
                    self.compiled.expressions[("terminal",)].evaluate(env)
                ) or (self.winning_rule(state) is not None)
                if self._reuse_step_inputs:
                    self._last_inputs = _StepInputs(
                        state, move.actor, snapshot, env, terminal
                    )
            else:
                env, terminal = cached.values, cached.terminal
            if terminal:
                return Step(
                    state,
                    state,
                    move,
                    False,
                    "TERMINAL",
                    "The actor has reached a terminal state.",
                    None,
                    (),
                )
            if params:
                env = env | params
            guard = bool(
                self.compiled.expressions[("actions", index, "guard")].evaluate(env)
            )
            if not guard and not assume_permission:
                return Step(
                    state,
                    state,
                    move,
                    False,
                    "GUARD_FALSE",
                    "The action guard is false in this state.",
                    False,
                    (),
                )
            self._effects(index, env, events)
            after = self._commit(state, move.actor, snapshot, events)
        except ValueError as exc:
            reason = exc.reason if isinstance(exc, _Rejected) else "EVALUATION_ERROR"
            rolled_back = tuple(
                EffectResult(e.rule_id, e.condition, False) for e in events
            )
            return Step(state, state, move, False, reason, str(exc), guard, rolled_back)
        return Step(state, after, move, True, "ALLOWED", "", guard, tuple(events))

    def propagates_input(self, step: Step, owner: str, assertion: Expr) -> bool:
        """Check for a common executed read between an assertion and a changed output."""
        actor = step.move.actor
        source = _ObservedValues(self._env(self.snapshot(step.before, owner), owner))
        assertion.evaluate(source)
        inputs = source.reads if owner == actor else source.reads & self._shared_fields
        inputs = inputs - dict(step.move.params).keys()
        if not inputs:
            return False
        before = self._env(self.snapshot(step.before, actor), actor)
        after = self._env(self.snapshot(step.after, actor), actor)
        env = _ObservedValues(before | dict(step.move.params))
        index = self._action_index[step.move.action]
        for i, event in enumerate(step.effects):
            if not event.fired:
                continue
            if event.assignment:
                output = event.assignment[0]
            elif event.contribution_delta:
                output, delta = event.contribution_delta[0]
                if not delta:
                    continue
            elif event.reward_delta:
                output = "reward"
            else:
                continue
            if output in inputs or before[output] == after[output]:
                continue
            value_key = "add_reward" if output == "reward" else "value"
            value = self.compiled.expressions[
                ("actions", index, "effects", i, value_key)
            ]
            env.reads.clear()
            value.evaluate(env)
            if inputs & env.reads:
                return True
        return False

    def rejection_site(self, step: Step) -> str | int:
        """Classify a denied move by reason or its first false guard conjunct."""
        if step.reason == "GUARD_FALSE":
            move = step.move
            guard = self.compiled.expressions[
                ("actions", self._action_index[move.action], "guard")
            ]
            if guard.op == "and":
                values = self._env(
                    self.snapshot(step.before, move.actor), move.actor
                ) | dict(move.params)
                for i, clause in enumerate(guard.children):
                    if not clause.evaluate(values):
                        return i
        return step.reason

    def replay(self, moves: Iterable[Move]) -> Trace:
        """Replay from the revision's initial state, recording every attempted step."""
        state = self.initial
        steps = []
        for move in moves:
            result = self.step(state, move)
            steps.append(result)
            state = result.after
        return Trace(tuple(steps), state)

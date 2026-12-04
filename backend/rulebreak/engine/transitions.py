"""Snapshot-based evaluation of bounded reward models."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from itertools import product
from typing import TypeVar, cast

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import (
    BoolField,
    Domain,
    EnumField,
    IntField,
    RewardEffect,
    SetEffect,
    StateField,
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


def _in_domain(value: Scalar, domain: Domain | StateField) -> bool:
    if isinstance(domain, BoolField):
        return type(value) is bool
    if isinstance(domain, IntField):
        return type(value) is int and domain.min <= value <= domain.max
    return type(value) is str and value in domain.values


class _Rejected(ValueError):
    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason


class Engine:
    """Evaluate actions against one compiled revision, with no clock or I/O."""

    def __init__(self, compiled: Compiled):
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
        self.contribution_names = tuple(sorted(model.contribution))
        self.initial = State(
            compiled.digest,
            tuple(model.state[k].initial for k in self.shared_names),
            (tuple(model.state[k].initial for k in self.local_names),)
            * len(self.actors),
            (model.reward.initial,) * len(self.actors),
            (tuple(model.contribution[k].initial for k in self.contribution_names),)
            * len(self.actors),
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
    def _env(snapshot: Snapshot) -> dict[str, Scalar]:
        return {
            **snapshot["state"],
            **snapshot["contribution"],
            "reward": snapshot["reward"],
        }

    def endpoint(self, state: State, actor: str) -> bool:
        """Whether this actor's view is eligible for comparison at this endpoint."""
        env = self._env(self.snapshot(state, actor))
        return bool(self.compiled.expressions[("endpoint",)].evaluate(env))

    def terminal(self, state: State, actor: str) -> bool:
        """Evaluate the declared terminal condition for one actor."""
        env = self._env(self.snapshot(state, actor))
        return bool(self.compiled.expressions[("terminal",)].evaluate(env))

    def invariants(self, state: State) -> tuple[str, ...]:
        """List violated stable actor/constraint IDs; evaluation errors propagate."""
        violations = []
        for actor in self.actors:
            env = self._env(self.snapshot(state, actor))
            for i in range(len(self.model.invariants)):
                if not self.compiled.expressions[("invariants", i)].evaluate(env):
                    violations.append(f"{actor}.invariants.{i}")
        return tuple(violations)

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
                if not _in_domain(value, self.model.state[effect.set]):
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
        for event in events:
            reward += event.reward_delta
            for name, delta in event.contribution_delta:
                ledger[name] += delta
            if event.assignment is not None:
                name, value = event.assignment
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
        return State(
            before.revision_hash,
            tuple(fields[k] for k in self.shared_names),
            _replace(before.local, index, tuple(fields[k] for k in self.local_names)),
            _replace(before.rewards, index, reward),
            _replace(
                before.contributions,
                index,
                tuple(ledger[k] for k in self.contribution_names),
            ),
        )

    def step(self, state: State, move: Move) -> Step:
        """Evaluate guard and every condition/value against the same pre-action snapshot."""
        guard = None
        events: list[EffectResult] = []
        try:
            snapshot = self.snapshot(state, move.actor)
            if move.action not in self._action_index:
                raise _Rejected("UNKNOWN_ACTION", "Select a declared action.")
            index = self._action_index[move.action]
            action = self.model.actions[index]
            if action.actors and move.actor not in action.actors:
                raise _Rejected(
                    "ACTOR_RESTRICTED", "Select an actor permitted for this action."
                )
            params = dict(move.params)
            if len(params) != len(move.params) or params.keys() != action.params.keys():
                raise _Rejected(
                    "PARAMETER", "Supply each declared parameter exactly once."
                )
            if any(not _in_domain(v, action.params[k]) for k, v in params.items()):
                raise _Rejected(
                    "PARAMETER", "Select a value inside the declared parameter domain."
                )
            env = self._env(snapshot)
            if self.compiled.expressions[("terminal",)].evaluate(env):
                raise _Rejected("TERMINAL", "The actor has reached a terminal state.")
            env.update(params)
            guard = bool(
                self.compiled.expressions[("actions", index, "guard")].evaluate(env)
            )
            if not guard:
                raise _Rejected(
                    "GUARD_FALSE", "The action guard is false in this state."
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

    def replay(self, moves: Iterable[Move]) -> Trace:
        """Replay from the revision's initial state, recording every attempted step."""
        state = self.initial
        steps = []
        for move in moves:
            result = self.step(state, move)
            steps.append(result)
            state = result.after
        return Trace(tuple(steps), state)

"""Contracts for bounded comparisons of a modeled game with explicit design evidence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import Field, model_validator

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import (
    ContributionEffect,
    Expression,
    Name,
    Record,
    RewardEffect,
    SetEffect,
)
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, State, Step


class BoardBounds(Record):
    depth: int = Field(default=8, ge=0, le=16)
    states: int = Field(default=50000, ge=1, le=200000)
    seconds: float = Field(default=10.0, gt=0, le=60, allow_inf_nan=False)


class Alignment(Record):
    """Explicit reference-to-candidate identifier correspondence."""

    actions: dict[Name, Name] = Field(default_factory=dict, max_length=32)
    actors: dict[Name, Name] = Field(default_factory=dict, max_length=4)
    fields: dict[Name, Name] = Field(default_factory=dict, max_length=96)


class BoardProperty(Record):
    id: Name
    kind: Literal["invariant", "permission", "transition", "terminal", "response"]
    actor: Name | None = None
    action: Name | None = None
    params: dict[Name, Scalar] = Field(default_factory=dict, max_length=4)
    when: Expression = True
    expect: Expression
    within: int | None = Field(default=None, ge=1, le=16)
    exempt_when: Expression = False

    @model_validator(mode="after")
    def valid_scope(self) -> BoardProperty:
        if self.kind == "response":
            if self.within is None:
                raise ValueError(
                    "A response deadline requires within=1..16 accepted moves."
                )
            if self.params and self.action is None:
                raise ValueError("Trigger parameters require a trigger action.")
            return self
        if self.within is not None or self.exempt_when is not False:
            raise ValueError(
                "Deadline and exception fields apply only to response properties."
            )
        if self.kind in {"permission", "transition"}:
            if self.action is None:
                raise ValueError("Action properties require an action name.")
        elif self.action is not None or self.params:
            raise ValueError("State predicates select an actor and a state condition.")
        return self


class BoardRequest(Record):
    mode: Literal["reference", "intent"]
    bounds: BoardBounds = Field(default_factory=BoardBounds)
    alignment: Alignment = Field(default_factory=Alignment)
    properties: list[BoardProperty] = Field(default_factory=list, max_length=64)


class BoardMove(Record):
    actor: Name
    action: Name
    params: dict[Name, Scalar] = Field(default_factory=dict, max_length=4)

    @classmethod
    def of(cls, move: Move) -> BoardMove:
        return cls(actor=move.actor, action=move.action, params=dict(move.params))


class Location(Record):
    side: Literal["candidate", "reference", "intent"]
    path: list[str | int]
    line: int | None = None
    column: int | None = None


Kind = Literal[
    "permission",
    "state",
    "reward",
    "contribution",
    "terminal",
    "outcome",
    "invariant",
    "response",
    "transition",
]
Status = Literal["CONFIRMED", "BOUNDED_NO_FINDING", "PROVEN", "INCONCLUSIVE"]


class Witness(Record):
    kind: Kind
    property_id: str | None = None
    field: str | None = None
    actor: Name
    moves: list[BoardMove] = Field(default_factory=list, max_length=16)
    reference_moves: list[BoardMove] = Field(default_factory=list, max_length=16)
    expected: Scalar
    actual: Scalar
    locations: list[Location]
    observed: dict[str, Scalar] = Field(default_factory=dict)


class BoardResult(Record):
    mode: Literal["reference", "intent"]
    status: Status
    reason: str
    candidate_hash: str
    reference_hash: str | None
    bounds: BoardBounds
    states: int
    transitions: int
    coverage: dict[str, int]
    witness: Witness | None


@dataclass(frozen=True, slots=True)
class Choice:
    candidate: Move
    reference: Move | None = None


World = tuple[State, State | None, tuple[int, ...]]


def precise(value: Scalar) -> tuple[str, Scalar]:
    """Retain DSL scalar types when Python would equate booleans and integers."""
    return type(value).__name__, value


def move_key(move: Move) -> tuple[str, str, tuple[tuple[str, tuple[str, Scalar]], ...]]:
    return move.actor, move.action, tuple((k, precise(v)) for k, v in move.params)


def location(
    compiled: Compiled, side: Literal["candidate", "reference"], path: Path
) -> Location:
    span = compiled.spans.get(path)
    return Location(
        side=side,
        path=list(path),
        line=span[0] if span else None,
        column=span[1] if span else None,
    )


def rule_locations(
    engine: Engine,
    side: Literal["candidate", "reference"],
    step: Step | None,
    kind: Kind,
    field: str | None,
    actor: str | None = None,
) -> list[Location]:
    """Point to the input guard/effect/field responsible for this observation."""
    if kind in {"terminal", "outcome"} or (step and step.reason == "TERMINAL"):
        state = step.after if step else engine.initial
        match = engine.winning_rule(state)
        if match:
            return [
                location(engine.compiled, side, ("outcomes", match[0], key))
                for key in ("when", "result")
            ]
        if kind == "outcome":
            return [location(engine.compiled, side, ("outcomes",))]
    if kind == "terminal":
        return [location(engine.compiled, side, ("terminal",))]
    if step is None:
        if actor and (field or kind == "reward"):
            return [
                location(
                    engine.compiled, side, engine.initial_path(actor, field or "reward")
                )
            ]
        path: Path = (
            ("reward", "initial")
            if kind == "reward"
            else (kind, field or "", "initial")
        )
        return [location(engine.compiled, side, path)]
    for i, action in enumerate(engine.model.actions):
        if action.id != step.move.action:
            continue
        path = ("actions", i)
        if kind == "permission":
            detail = {
                "ACTOR_RESTRICTED": "actors",
                "PARAMETER": "params",
                "OUT_OF_RANGE": "effects",
                "NEGATIVE_CONTRIBUTION": "effects",
                "EVALUATION_ERROR": "effects",
            }.get(step.reason, "guard")
            if step.reason == "TERMINAL":
                return [location(engine.compiled, side, ("terminal",))]
            return [location(engine.compiled, side, (*path, detail))]
        paths = []
        for j, effect in enumerate(action.effects):
            if (
                (isinstance(effect, SetEffect) and effect.set == field)
                or (
                    isinstance(effect, ContributionEffect)
                    and effect.add_contribution == field
                )
                or (isinstance(effect, RewardEffect) and kind == "reward")
                or kind in {"transition", "invariant"}
            ):
                key = "add_reward" if isinstance(effect, RewardEffect) else "value"
                paths.extend(
                    [
                        location(engine.compiled, side, (*path, "effects", j, key)),
                        location(engine.compiled, side, (*path, "effects", j, "if")),
                    ]
                )
        return paths or [location(engine.compiled, side, (*path, "effects"))]
    return [location(engine.compiled, side, ("actions",))]

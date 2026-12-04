"""Structural contract shared by fixture validation, compiler and Rule Studio."""

from __future__ import annotations

from typing import Annotated, Any, Literal, TypeAlias

from pydantic import BaseModel, ConfigDict, Discriminator, Field, Tag, model_validator

Name = Annotated[str, Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")]
Slug = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,79}$")]
Integer = Annotated[int, Field(ge=-(2**31), le=2**31 - 1)]
Expression: TypeAlias = (
    Annotated[str, Field(min_length=1, max_length=1024)] | Integer | bool
)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, populate_by_name=False)


class Range(Record):
    min: Integer
    max: Integer
    initial: Integer

    @model_validator(mode="after")
    def bounds(self) -> Range:
        if not self.min <= self.initial <= self.max:
            raise ValueError("initial must lie between min and max")
        return self


class BoolField(Record):
    type: Literal["bool"]
    initial: bool


class IntField(Range):
    type: Literal["int"]


class EnumField(Record):
    type: Literal["enum"]
    values: list[Name] = Field(min_length=1, max_length=16)
    initial: Name
    labels: dict[Name, Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        default_factory=dict, max_length=16, exclude_if=lambda labels: not labels
    )

    @model_validator(mode="after")
    def members(self) -> EnumField:
        if len(set(self.values)) != len(self.values) or self.initial not in self.values:
            raise ValueError("provide unique enum values including initial")
        if self.labels.keys() - set(self.values):
            raise ValueError("display labels must refer to declared enum values")
        if any(
            not text.isprintable() or not text.strip() for text in self.labels.values()
        ):
            raise ValueError("provide printable, nonblank enum display labels")
        return self


class ActorBool(BoolField):
    scope: Literal["actor", "shared"] = "actor"


class ActorInt(IntField):
    scope: Literal["actor", "shared"] = "actor"


class ActorEnum(EnumField):
    scope: Literal["actor", "shared"] = "actor"


StateField = Annotated[ActorBool | ActorInt | ActorEnum, Field(discriminator="type")]
Domain = Annotated[BoolField | IntField | EnumField, Field(discriminator="type")]


class Conditional(Record):
    when: Expression = Field(default=True, alias="if")


class SetEffect(Conditional):
    set: Name
    value: Expression


class RewardEffect(Conditional):
    add_reward: Expression


class ContributionEffect(Conditional):
    add_contribution: Name
    value: Expression


def _operation(value: Any) -> str | None:
    for key in ("set", "add_reward", "add_contribution"):
        if (isinstance(value, dict) and key in value) or hasattr(value, key):
            return key
    return None


Effect = Annotated[
    Annotated[SetEffect, Tag("set")]
    | Annotated[RewardEffect, Tag("add_reward")]
    | Annotated[ContributionEffect, Tag("add_contribution")],
    Discriminator(_operation),
]


class Action(Record):
    id: Name
    guard: Expression = True
    params: dict[Name, Domain] = Field(default_factory=dict, max_length=4)
    actors: list[Name] | None = Field(default=None, min_length=1, max_length=4)
    effects: list[Effect] = Field(max_length=64)


class Mutation(Record):
    action: Name
    effect: int = Field(ge=0, lt=64)
    guards: list[Expression] = Field(default_factory=list, max_length=16)
    rewards: list[Integer] = Field(default_factory=list, max_length=16)
    once_per_actor: bool = False


class Model(Record):
    schema_version: Literal[1]
    id: Slug
    actors: list[Name] = Field(min_length=1, max_length=4)
    state: dict[Name, StateField] = Field(max_length=64)
    reward: Range
    contribution: dict[Name, Range] = Field(min_length=1, max_length=32)
    actions: list[Action] = Field(min_length=1, max_length=32)
    normal_actions: list[Name] = Field(max_length=32)
    normal_paths: list[list[Name]] = Field(default_factory=list, max_length=64)
    context: list[Name] = Field(default_factory=list, max_length=64)
    endpoint: Expression = True
    terminal: Expression = False
    invariants: list[Expression] = Field(default_factory=list, max_length=64)
    patch_allowlist: list[Mutation] = Field(default_factory=list, max_length=200)

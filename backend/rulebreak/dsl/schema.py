"""Structural contract shared by fixture validation, compiler and Rule Studio."""

from __future__ import annotations

from typing import Annotated, Any, Literal, TypeAlias

from pydantic import (
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    field_validator,
    model_validator,
)

from .expressions import Scalar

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


ShortText = Annotated[str, Field(min_length=1, max_length=120)]
LongText = Annotated[str, Field(max_length=2000)]
ResultKind = Literal["win", "loss", "draw"]


class Game(Record):
    name: ShortText | None = None
    description: LongText | None = None
    version: ShortText | None = None
    action_names: dict[Name, ShortText] = Field(
        default_factory=dict, max_length=128, exclude_if=lambda names: not names
    )
    state_names: dict[Name, ShortText] = Field(
        default_factory=dict, max_length=64, exclude_if=lambda names: not names
    )
    roles: dict[Name, ShortText] = Field(default_factory=dict, max_length=4)
    components: list[ShortText] = Field(default_factory=list, max_length=128)


class PlayerSetup(Record):
    state: dict[Name, Scalar] = Field(default_factory=dict, max_length=64)
    reward: Integer | None = None
    contribution: dict[Name, Integer] = Field(default_factory=dict, max_length=32)


class Outcome(Record):
    id: Name
    when: Expression
    result: ResultKind


class Action(Record):
    id: Name
    description: LongText | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    target_bindings: dict[Name, Name] | None = Field(
        default=None, max_length=16, exclude_if=lambda value: value is None
    )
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


PropertyKind = Literal[
    "invariant",
    "permission",
    "transition",
    "terminal",
    "response",
    "resource_conservation",
    "resource_growth",
    "action_limit",
    "deadlock",
    "closed_cycle",
    "reachability",
]


Criterion = Literal[
    "ownership",
    "precondition",
    "required_action",
    "action_order",
    "turn_transition",
    "victory",
    "reward",
    "interaction",
]

CRITERION_KIND: dict[Criterion, PropertyKind] = {
    "ownership": "permission",
    "precondition": "permission",
    "required_action": "response",
    "action_order": "transition",
    "turn_transition": "transition",
    "victory": "invariant",
    "reward": "transition",
    "interaction": "transition",
}


class TurnRotation(Record):
    field: Name
    order: list[Name] = Field(min_length=2, max_length=4)


class SemanticProperty(Record):
    rotation: TurnRotation | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    criterion: Criterion | None = Field(default=None, exclude_if=lambda v: v is None)
    prerequisite_actions: list[Name] = Field(
        default_factory=list, max_length=32, exclude_if=lambda v: not v
    )
    fulfill_action: Name | None = Field(default=None, exclude_if=lambda v: v is None)

    id: Name
    kind: PropertyKind
    basis: Literal["intent", "inferred"] = "intent"
    source: Annotated[str, Field(min_length=1, max_length=1000)] = (
        "User-supplied property"
    )
    expect: Expression = True
    when: Expression = True
    actor: Name | None = None
    action: Name | None = None
    params: dict[Name, Scalar] = Field(default_factory=dict, max_length=4)
    within: int | None = Field(default=None, ge=1, le=256)
    exempt_when: Expression = False
    fields: list[Name] = Field(default_factory=list, max_length=64)
    weights: dict[Name, int] = Field(default_factory=dict, max_length=64)
    balance: Expression = 0
    limit: int | None = Field(default=None, ge=0, le=256)
    reset_action: Name | None = None

    @model_validator(mode="after")
    def scope(self) -> SemanticProperty:
        if self.rotation and self.criterion != "turn_transition":
            raise ValueError("A seat rotation applies only to a turn transition.")
        if self.criterion and CRITERION_KIND[self.criterion] != self.kind:
            raise ValueError(
                f"{self.criterion} requires kind {CRITERION_KIND[self.criterion]}."
            )
        if (self.criterion in {"action_order", "interaction"}) != bool(
            self.prerequisite_actions
        ):
            raise ValueError(
                "Ordered prerequisites apply to order and interaction criteria."
            )
        if self.criterion == "interaction" and not set(self.prerequisite_actions) - {
            self.action
        }:
            raise ValueError("An interaction must involve two distinct actions.")
        if (self.criterion == "required_action") != bool(self.fulfill_action):
            raise ValueError("A required action must name its fulfilling move.")
        if (
            self.kind in {"permission", "transition", "action_limit"}
            and not self.action
        ):
            raise ValueError("Select the action for this property.")
        if self.params and not self.action:
            raise ValueError("Parameters require an action scope.")
        if self.kind == "response" and self.within is None:
            raise ValueError("A response requires a deadline in accepted moves.")
        if self.kind != "response" and (
            self.within is not None or self.exempt_when is not False
        ):
            raise ValueError("Only response properties take a deadline or exemption.")
        if self.kind == "action_limit":
            if self.limit is None or self.reset_action == self.action:
                raise ValueError(
                    "Supply an action limit and a distinct optional reset action."
                )
        elif self.limit is not None or (
            self.reset_action is not None
            and self.criterion not in {"interaction", "action_order"}
        ):
            raise ValueError("A limit or reset action applies only to action_limit.")
        if self.kind in {"resource_conservation", "resource_growth"}:
            if not self.fields or len(set(self.fields)) != len(self.fields):
                raise ValueError("Select distinct integer resource fields to total.")
            if self.weights.keys() - set(self.fields) or any(
                abs(w) > 1000000 for w in self.weights.values()
            ):
                raise ValueError(
                    "Weights must identify selected fields with bounded integer weights."
                )
        elif self.fields or self.weights or self.balance != 0:
            raise ValueError("Resource fields require a resource property.")
        if (
            self.kind
            in {"invariant", "terminal", "reachability", "closed_cycle", "deadlock"}
            and self.action is not None
        ):
            raise ValueError("A state or graph property has no action scope.")
        if self.kind in {"deadlock", "closed_cycle"} and (
            self.actor or self.when is not True or self.expect is not True
        ):
            raise ValueError(
                "Progress checks cover all nonterminal positions and all actors."
            )
        if self.kind == "reachability" and self.when is not True:
            raise ValueError("Reachability starts from the initial position.")
        if (
            self.kind in {"resource_conservation", "resource_growth", "action_limit"}
            and self.expect is not True
        ):
            raise ValueError("This property determines its own expectation.")
        if (
            self.kind
            in {
                "invariant",
                "permission",
                "transition",
                "terminal",
                "response",
                "reachability",
            }
            and self.rotation is None
            and self.criterion not in {"required_action", "action_order"}
            and "expect" not in self.model_fields_set
        ):
            raise ValueError("Supply the expected condition for this property.")
        return self


class Model(Record):
    schema_version: Literal[1]
    id: Slug
    actors: list[Name] = Field(min_length=1, max_length=4)
    game: Game | None = Field(default=None, exclude_if=lambda value: value is None)
    setup: dict[Name, PlayerSetup] = Field(
        default_factory=dict, max_length=4, exclude_if=lambda value: not value
    )
    outcomes: list[Outcome] = Field(
        default_factory=list, max_length=32, exclude_if=lambda value: not value
    )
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
    obligations: list[SemanticProperty] = Field(
        default_factory=list, max_length=64, exclude_if=lambda items: not items
    )
    patch_allowlist: list[Mutation] = Field(default_factory=list, max_length=200)

    @field_validator("schema_version", mode="before")
    @classmethod
    def integer_version(cls, value: Any) -> Any:
        if type(value) is not int:
            raise ValueError("Use integer schema_version: 1.")
        return value


def in_domain(value: Scalar, domain: Domain | StateField) -> bool:
    """Check exact scalar type and finite domain at every input boundary."""
    if isinstance(domain, BoolField):
        return type(value) is bool
    if isinstance(domain, IntField):
        return type(value) is int and domain.min <= value <= domain.max
    return type(value) is str and value in domain.values

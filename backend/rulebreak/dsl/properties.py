"""Bind design obligations to the names and finite types visible at each instant."""

from __future__ import annotations

from dataclasses import dataclass

from .expressions import BOOL, INT, Expr, Scalar, TypeSpec, parse_expression
from .schema import (
    Action,
    BoolField,
    Domain,
    EnumField,
    IntField,
    Model,
    SemanticProperty,
    StateField,
    in_domain,
)
from .source import Path


def field_type(field: Domain | StateField) -> TypeSpec:
    if isinstance(field, BoolField):
        return BOOL
    if isinstance(field, IntField):
        return INT
    return TypeSpec("enum", tuple(sorted(field.values)))


class PropertyError(ValueError):
    def __init__(self, field: Path, message: str):
        super().__init__(message)
        self.field = field


@dataclass(frozen=True)
class PropertyExpressions:
    when: Expr
    expect: Expr
    exempt: Expr
    balance: Expr


class PropertyBinder:
    """Share one type environment between editor validation and model checking."""

    def __init__(self, model: Model):
        self.state = model.state
        self.actors = tuple(sorted(model.actors))
        self.actions = {a.id: a for a in model.actions}
        self.fields = (
            {k: field_type(v) for k, v in model.state.items()}
            | dict.fromkeys(model.contribution, INT)
            | {"reward": INT}
        )
        self.symbols = self.fields.copy()
        self.symbols.setdefault("active_player", TypeSpec("enum", self.actors))
        if model.outcomes:
            self.symbols.setdefault(
                "game_result", TypeSpec("enum", ("draw", "loss", "undecided", "win"))
            )

    def _action_symbols(
        self, action: Action | None
    ) -> tuple[dict[str, TypeSpec], dict[str, TypeSpec]]:
        params = {k: field_type(v) for k, v in action.params.items()} if action else {}
        symbols = self.symbols.copy()
        # A parameter may shadow a contextual name, but not a real field.
        for name in params.keys() - self.fields.keys():
            symbols.pop(name, None)
        pre = {"pre_" + k: v for k, v in self.symbols.items()}
        post = {"post_" + k: v for k, v in self.symbols.items()}
        if (
            symbols.keys() & (pre.keys() | params.keys())
            or post.keys() & (symbols.keys() | params.keys())
            or pre.keys() & params.keys()
        ):
            raise PropertyError(
                ("action",), "A contextual binding shadows another field or parameter."
            )
        return symbols | pre | params, post

    def bind(self, spec: SemanticProperty) -> PropertyExpressions:
        action = self.actions.get(spec.action or "")
        if spec.actor and spec.actor not in self.actors:
            raise PropertyError(("actor",), "Choose a declared actor.")
        if spec.action and action is None and spec.kind != "permission":
            raise PropertyError(
                ("action",), "Choose a declared action for this condition."
            )
        # A permission duty may explicitly require a currently absent move.
        if action:
            for name, value in spec.params.items():
                if name not in action.params:
                    raise PropertyError(
                        ("params", name), "Choose a parameter declared by this action."
                    )
                if not in_domain(value, action.params[name]):
                    raise PropertyError(
                        ("params", name), f"Choose a value within the domain of {name}."
                    )
        if spec.rotation:
            rotation = spec.rotation
            field = self.state.get(rotation.field)
            if not isinstance(field, EnumField) or field.scope != "shared":
                raise PropertyError(("rotation", "field"), "Select a shared seat enum.")
            order = set(rotation.order)
            if (
                len(order) != len(rotation.order)
                or order != set(field.values)
                or order - set(self.actors)
            ):
                raise PropertyError(
                    ("rotation", "order"),
                    "Order every seat in the field exactly once using declared actors.",
                )
        for index, name in enumerate(spec.prerequisite_actions):
            if name not in self.actions or name == spec.reset_action:
                raise PropertyError(
                    ("prerequisite_actions", index),
                    "Choose a declared non-reset action.",
                )
        if spec.reset_action is not None and spec.reset_action == spec.action:
            raise PropertyError(
                ("reset_action",), "Choose a reset distinct from the checked action."
            )
        if spec.reset_action and spec.reset_action not in self.actions:
            raise PropertyError(("reset_action",), "Choose a declared reset action.")
        for i, name in enumerate(spec.fields):
            if self.fields.get(name) != INT:
                raise PropertyError(
                    ("fields", i), "Select a declared integer resource."
                )
        before, post = (
            self._action_symbols(action) if spec.action else (self.symbols, {})
        )
        after = before | post if spec.kind == "transition" else before

        def expr(
            key: str, value: Scalar, env: dict[str, TypeSpec], kind: TypeSpec
        ) -> Expr:
            try:
                return parse_expression(value, env, kind)
            except ValueError as exc:
                raise PropertyError((key,), str(exc)) from exc

        if spec.criterion == "victory":
            if "game_result" in self.fields:
                raise PropertyError(
                    ("expect",), "The game_result state field shadows the verdict."
                )
            before = {
                **before,
                "game_result": TypeSpec("enum", ("draw", "loss", "undecided", "win")),
            }
            after = before
        bound = PropertyExpressions(
            expr(
                "when",
                spec.when,
                self.symbols if spec.kind == "response" else before,
                BOOL,
            ),
            expr(
                "expect",
                spec.expect,
                self.symbols if spec.kind == "response" else after,
                BOOL,
            ),
            expr("exempt_when", spec.exempt_when, self.symbols, BOOL),
            expr("balance", spec.balance, before, INT),
        )
        if spec.criterion == "victory" and "game_result" not in bound.expect.refs:
            raise PropertyError(
                ("expect",), "Test the actor's game_result in the victory expectation."
            )
        if spec.criterion == "reward" and not (
            {"reward", "pre_reward", "post_reward"} & bound.expect.refs
        ):
            raise PropertyError(("expect",), "Test the reward balance or its change.")
        return bound

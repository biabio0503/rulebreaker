"""Validate references and expressions, and fingerprint the full modeled policy."""

from __future__ import annotations

import hashlib
import json
import keyword
import math
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, NoReturn

from pydantic import ValidationError

from .expressions import BOOL, INT, Expr, TypeSpec, parse_expression
from .properties import PropertyBinder, PropertyError, field_type
from .schema import (
    Action,
    ContributionEffect,
    Domain,
    EnumField,
    IntField,
    Model,
    RewardEffect,
    SetEffect,
    in_domain,
)
from .source import CompileError, Path, Span, load_source

__all__ = ["CompileError", "Compiled", "compile_model"]


def domain_size(field: Domain) -> int:
    if isinstance(field, EnumField):
        return len(field.values)
    if isinstance(field, IntField):
        return field.max - field.min + 1
    return 2


@dataclass(frozen=True)
class Compiled:
    _model: Model
    digest: str
    expressions: Mapping[Path, Expr]
    spans: Mapping[Path, Span]
    canonical: str

    @property
    def model(self) -> Model:
        """Return an editable copy, isolated from the fingerprinted rule revision."""
        return self._model.model_copy(deep=True)


class Compiler:
    def __init__(self, model: Model, spans: dict[Path, Span]) -> None:
        self.model, self.spans = model, spans
        self.actors = tuple(sorted(model.actors))
        self.symbols = {name: field_type(field) for name, field in model.state.items()}
        self.expressions: dict[Path, Expr] = {}
        # Enum display names survive on the editable model. The canonical tree
        # uses only executable values so a renamed label preserves existing traces.
        self.tree = model.model_dump(
            by_alias=True,
            exclude={
                "game": True,
                "state": {"__all__": {"labels"}},
                "actions": {
                    "__all__": {
                        "description": True,
                        "target_bindings": True,
                        "params": {"__all__": {"labels"}},
                    }
                },
            },
        )
        self.action_indices = {action.id: i for i, action in enumerate(model.actions)}

    def error(self, path: Path, message: str) -> NoReturn:
        raise CompileError("INVALID_RULE", message, path, self.spans.get(path, (1, 1)))

    def references(
        self,
        values: list[str],
        choices: Collection[str],
        path: Path,
        message: str,
        *,
        unique: bool = True,
    ) -> None:
        seen: set[str] = set()
        for i, value in enumerate(values):
            if value not in choices or (unique and value in seen):
                self.error((*path, i), message)
            seen.add(value)

    def expression(
        self, path: Path, expected: TypeSpec, symbols: dict[str, TypeSpec]
    ) -> Expr:
        container: Any = self.tree
        for key in path[:-1]:
            container = container[key]
        try:
            expr = parse_expression(
                container[path[-1]], symbols, expected, actors=self.actors
            )
        except ValueError as exc:
            self.error(path, str(exc))
        self.expressions[path] = expr
        container[path[-1]] = expr.key
        return expr

    def action(self, index: int, action: Action) -> None:
        path: Path = ("actions", index)
        for role, parameter in (action.target_bindings or {}).items():
            if parameter not in action.params:
                self.error(
                    (*path, "target_bindings", role),
                    "Bind each target role to a declared parameter.",
                )
        if action.actors:
            self.references(
                action.actors,
                self.actors,
                (*path, "actors"),
                "Choose unique declared actors.",
            )
        if set(action.params) & self.symbols.keys():
            self.error(
                path + ("params",),
                "Parameters must have names distinct from state and ledger fields.",
            )
        symbols = self.symbols | {
            name: field_type(field) for name, field in action.params.items()
        }
        self.validate_names(action.params, path + ("params",))
        self.expression(path + ("guard",), BOOL, symbols)
        writes: set[str] = set()
        for j, effect in enumerate(action.effects):
            child = path + ("effects", j)
            self.expression(child + ("if",), BOOL, symbols)
            if isinstance(effect, SetEffect):
                if effect.set not in self.model.state or effect.set in writes:
                    self.error(
                        child + ("set",),
                        "Set one declared state variable at most once per action.",
                    )
                writes.add(effect.set)
                self.expression(child + ("value",), symbols[effect.set], symbols)
            elif isinstance(effect, RewardEffect):
                self.expression(child + ("add_reward",), INT, symbols)
            elif isinstance(effect, ContributionEffect):
                if effect.add_contribution not in self.model.contribution:
                    self.error(
                        child + ("add_contribution",),
                        "Choose a declared contribution field.",
                    )
                expr = self.expression(child + ("value",), INT, symbols)
                if not expr.refs:
                    try:
                        delta = expr.evaluate({})
                    except ValueError as exc:
                        self.error(child + ("value",), str(exc))
                    if type(delta) is int and delta < 0:
                        self.error(
                            child + ("value",),
                            "Contribution increments must be nonnegative.",
                        )

    def validate_names(self, values: dict[str, Any], path: Path) -> None:
        for name in values:
            if (
                keyword.iskeyword(name)
                or name in {"true", "false", "reward"}
                or name.startswith("__")
            ):
                self.error(
                    path + (name,),
                    "Choose an identifier distinct from a reserved expression word.",
                )

    def validate_setup(self) -> None:
        m = self.model
        for actor in m.game.roles if m.game else ():
            if actor not in m.actors:
                self.error(
                    ("game", "roles", actor), "Select a declared actor for this role."
                )
        for actor, setup in m.setup.items():
            path: Path = ("setup", actor)
            if actor not in m.actors:
                self.error(path, "Choose a declared actor for this starting position.")
            for name, value in setup.state.items():
                field = m.state.get(name)
                if field is None or field.scope != "actor":
                    self.error(
                        (*path, "state", name),
                        "Choose a declared actor-scoped state field.",
                    )
                if not in_domain(value, field):
                    self.error(
                        (*path, "state", name),
                        "Choose a starting value in the field's domain.",
                    )
            for name, amount in setup.contribution.items():
                bounds = m.contribution.get(name)
                if bounds is None or not bounds.min <= amount <= bounds.max:
                    self.error(
                        (*path, "contribution", name),
                        "Choose a declared contribution and a starting amount within its bounds.",
                    )
            if (
                setup.reward is not None
                and not m.reward.min <= setup.reward <= m.reward.max
            ):
                self.error((*path, "reward"), "Start inside the declared reward range.")

    def run(self) -> Compiled:
        m = self.model
        self.validate_names(m.state, ("state",))
        self.validate_names(m.contribution, ("contribution",))
        if set(m.state) & set(m.contribution):
            self.error(
                ("contribution",), "State and contribution names must be distinct."
            )
        for name, r in m.contribution.items():
            if r.min < 0:
                self.error(
                    ("contribution", name, "min"),
                    "Contribution counters must be nonnegative.",
                )
        self.symbols.update(dict.fromkeys(m.contribution, INT))
        self.symbols["reward"] = INT
        self.validate_setup()
        outcomes = set()
        for i, outcome in enumerate(m.outcomes):
            if outcome.id in outcomes:
                self.error(("outcomes", i, "id"), "Choose a unique outcome ID.")
            outcomes.add(outcome.id)
            self.expression(("outcomes", i, "when"), BOOL, self.symbols)
        names = set(self.action_indices)
        for i, name in enumerate(m.actors):
            if name in m.actors[:i]:
                self.error(("actors", i), "Choose a unique actor ID.")
        seen: set[str] = set()
        for i, action in enumerate(m.actions):
            if action.id in seen:
                self.error(("actions", i, "id"), "Choose a unique action ID.")
            seen.add(action.id)
        self.references(
            m.normal_actions,
            names,
            ("normal_actions",),
            "Choose unique declared actions for the normal policy.",
        )
        for i, steps in enumerate(m.normal_paths):
            path = ("normal_paths", i)
            if len(steps) > 16:
                self.error((*path, 16), "Choose up to 16 declared actions.")
            self.references(
                steps, names, path, "Choose a declared action.", unique=False
            )
        self.references(
            m.context,
            m.state,
            ("context",),
            "Choose unique state fields for the comparison context.",
        )
        choices = sum(
            len(a.actors or m.actors)
            * math.prod(domain_size(p) for p in a.params.values())
            for a in m.actions
        )
        if choices > 4096:
            self.error(
                ("actions",),
                "Limit actor and parameter combinations to 4096 per state.",
            )
        for i, a in enumerate(m.actions):
            self.action(i, a)
        for i in range(len(m.invariants)):
            self.expression(("invariants", i), BOOL, self.symbols)
        for key in ("endpoint", "terminal"):
            self.expression((key,), BOOL, self.symbols)
        for i, edit in enumerate(m.patch_allowlist):
            index = self.action_indices.get(edit.action)
            if index is None or edit.effect >= len(m.actions[index].effects):
                self.error(
                    ("patch_allowlist", i),
                    "Choose an existing action and effect index.",
                )
            action = m.actions[index]
            if edit.rewards and not isinstance(
                action.effects[edit.effect], RewardEffect
            ):
                self.error(
                    ("patch_allowlist", i, "rewards"),
                    "Change reward constants only on reward effects.",
                )
            if edit.once_per_actor:
                if not isinstance(action.effects[edit.effect], RewardEffect):
                    self.error(
                        ("patch_allowlist", i, "once_per_actor"),
                        "Apply a payment cap only to a reward effect.",
                    )
            else:
                # Omitted and explicit false mean the same thing; preserve v1 fingerprints.
                self.tree["patch_allowlist"][i].pop("once_per_actor", None)
            symbols = self.symbols | {
                k: field_type(v) for k, v in action.params.items()
            }
            for j in range(len(edit.guards)):
                self.expression(("patch_allowlist", i, "guards", j), BOOL, symbols)
        if m.obligations:
            binder = PropertyBinder(m)
            seen_properties: set[str] = set()
            for i, prop in enumerate(m.obligations):
                if prop.id in seen_properties:
                    self.error(
                        ("obligations", i, "id"), "Choose a unique obligation ID."
                    )
                seen_properties.add(prop.id)
                try:
                    binder.bind(prop)
                except PropertyError as exc:
                    self.error(("obligations", i, *exc.field), str(exc))
        canonical = json.dumps(
            self.tree, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        return Compiled(
            m,
            hashlib.sha256(canonical.encode()).hexdigest(),
            MappingProxyType(self.expressions.copy()),
            MappingProxyType(self.spans.copy()),
            canonical,
        )


def compile_model(source: str) -> Compiled:
    """Compile untrusted YAML into a checked finite policy without executing user code."""
    value, spans = load_source(source)
    if isinstance(value, dict) and type(value.get("schema_version")) is not int:
        raise CompileError(
            "SCHEMA_VERSION",
            "Use integer schema_version: 1.",
            ("schema_version",),
            spans.get(("schema_version",), (1, 1)),
        )
    try:
        model = Model.model_validate(value)
    except ValidationError as exc:
        first = exc.errors(include_input=False, include_url=False)[0]
        path: Path = ()
        locations = first["loc"]
        for index, part in enumerate(locations):
            if (
                index == 4
                and locations[0] == "actions"
                and locations[2] == "effects"
                and part in {"set", "add_reward", "add_contribution"}
            ):
                continue
            # Pydantic inserts union branch names which do not occur in source.
            child = path + (part,)
            if child in spans or part not in {
                "bool",
                "int",
                "enum",
                "SetEffect",
                "RewardEffect",
                "ContributionEffect",
                "constrained-str",
                "constrained-int",
                "[key]",
            }:
                path = child
        anchor = path
        while anchor and anchor not in spans:
            anchor = anchor[:-1]
        raise CompileError(
            "SCHEMA", first["msg"], path, spans.get(anchor, (1, 1))
        ) from None
    return Compiler(model, spans).run()

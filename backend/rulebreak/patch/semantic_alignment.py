"""Transport reference edit targets into the validated candidate edition vocabulary."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import BOOL, Expr, Scalar, TypeSpec
from rulebreak.dsl.source import Path
from rulebreak.verify.board_types import Alignment
from rulebreak.verify.semantic_types import ReferencePolicy, SemanticRequest

from .board import _formula


def preservation_request(request: SemanticRequest) -> SemanticRequest:
    """Compare original and repaired candidate observations in their local vocabulary."""

    def candidate_keys(names: list[str]) -> list[str]:
        out = []
        for name in names:
            group, sep, field = name.partition(".")
            out.append(group + sep + request.alignment.fields.get(field, field))
        return out

    policy = request.reference_policy
    return request.model_copy(
        update={
            "reference_policy": ReferencePolicy(
                required=candidate_keys(policy.required),
                allowed=candidate_keys(policy.allowed),
            )
        }
    )


def required_setup(
    current: dict[str, Any], target: dict[str, Any], policy: ReferencePolicy
) -> None:
    """A new setup block is one insertion; include only permitted corrections."""

    def required(name: str) -> bool:
        return name not in policy.allowed and (
            "*" in policy.required or name in policy.required
        )

    setup = target.get("setup", {})
    for actor in setup.keys() - current.get("setup", {}).keys():
        seat = setup[actor]
        for group in ("state", "contribution"):
            seat[group] = {
                name: value
                for name, value in seat.get(group, {}).items()
                if required(f"{group}.{name}")
            }
        if not required("reward"):
            seat.pop("reward", None)
        if not seat["state"] and not seat["contribution"] and "reward" not in seat:
            del setup[actor]


def _actor_tests(expr: Expr, actors: dict[str, str]) -> Expr:
    """Translate the acting player on its side of an equality.

    Ordinary enum values can have exactly the same spelling as a player.
    The edition contract compares those field and parameter values literally.
    """
    if not expr.children:
        return expr
    children = list(expr.children)
    if expr.op in {"eq", "ne"}:
        for i, actor in enumerate(children):
            if actor.op != "name" or actor.value != "active_player":
                continue
            other = children[1 - i]
            if other.op == "literal" and isinstance(other.value, str):
                children[1 - i] = replace(
                    other, value=actors.get(other.value, other.value)
                )
            elif (
                other.op == "name"
                and other.value != "active_player"
                and any(k != v for k, v in actors.items())
            ):
                # Position/parameter values remain in the reference enum. Up to
                # four seats permit an exact lookup using ordinary DSL predicates.
                pairs = {name: actors.get(name, name) for name in actor.kind.values}
                local_kind = TypeSpec("enum", tuple(sorted(pairs.values())))
                local_actor = replace(actor, kind=local_kind)
                choices = []
                for original, local in pairs.items():
                    seat = Expr(
                        "eq",
                        BOOL,
                        children=(local_actor, Expr("literal", local_kind, local)),
                    )
                    value = Expr(
                        "eq",
                        BOOL,
                        children=(other, Expr("literal", other.kind, original)),
                    )
                    choices.append(Expr("and", BOOL, children=(seat, value)))
                equals = Expr("or", BOOL, children=tuple(choices))
                return (
                    equals if expr.op == "eq" else Expr("not", BOOL, children=(equals,))
                )
    return replace(
        expr, children=tuple(_actor_tests(child, actors) for child in children)
    )


def reference_targets(
    base: Compiled, reference: Compiled, alignment: Alignment
) -> dict[str, Any]:
    """Project executable edits only. Comparison against the real reference remains independent."""
    other = reference.model.model_dump(by_alias=True, exclude_none=True)
    if not any(
        k != v
        for mapping in (alignment.fields, alignment.actions, alignment.actors)
        for k, v in mapping.items()
    ):
        return other
    current = base.model.model_dump(by_alias=True, exclude_none=True)
    fields = alignment.fields
    actors = alignment.actors
    reference_names = other["state"].keys() | other["contribution"].keys()
    candidate_names = current["state"].keys() | current["contribution"].keys()
    actions = {action["id"]: action for action in current["actions"]}

    def expression(raw: Scalar, path: Path, params: set[str]) -> Scalar | None:
        expr = reference.expressions[path]
        builtin = "active_player" not in reference_names | params
        if builtin and "active_player" in expr.refs:
            if "active_player" in candidate_names | params:
                return None  # The candidate would capture a builtin as a variable.
            translated = _actor_tests(expr, actors)
        else:
            translated = expr
        if translated == expr and not any(fields.get(k, k) != k for k in expr.refs):
            return raw
        return _formula(translated, fields)

    for i, action in enumerate(other["actions"]):
        action["id"] = alignment.actions.get(action["id"], action["id"])
        target = actions.get(action["id"])
        if target is None:
            continue
        if "actors" in action:
            action["actors"] = [actors.get(a, a) for a in action["actors"]]
        params = set(action["params"])
        if params != target["params"].keys():
            # Parameter names are observable raw choices and have no alignment.
            action["guard"], action["effects"] = target["guard"], target["effects"]
            continue
        path: Path = ("actions", i)
        guard = expression(action["guard"], (*path, "guard"), params)
        action["guard"] = target["guard"] if guard is None else guard
        for j, effect in enumerate(action["effects"]):
            for key in ("set", "add_contribution"):
                if key in effect:
                    effect[key] = fields.get(effect[key], effect[key])
            key = "add_reward" if "add_reward" in effect else "value"
            value = expression(effect[key], (*path, "effects", j, key), params)
            condition = expression(effect["if"], (*path, "effects", j, "if"), params)
            if value is None or condition is None:
                action["effects"] = target["effects"]
                break
            effect[key], effect["if"] = value, condition
    terminal = expression(other["terminal"], ("terminal",), set())
    other["terminal"] = current["terminal"] if terminal is None else terminal
    for i, rule in enumerate(other.get("outcomes", [])):
        condition = expression(rule["when"], ("outcomes", i, "when"), set())
        if condition is None:
            other["outcomes"] = current.get("outcomes", [])
            break
        rule["when"] = condition
        if i < len(current.get("outcomes", [])):
            rule["id"] = current["outcomes"][i]["id"]
    for key in ("state", "contribution"):
        other[key] = {fields.get(name, name): v for name, v in other[key].items()}
    if "setup" in other:
        other["setup"] = {
            actors.get(name, name): v for name, v in other["setup"].items()
        }
        for seat in other["setup"].values():
            for key in ("state", "contribution"):
                seat[key] = {fields.get(name, name): v for name, v in seat[key].items()}
    return other

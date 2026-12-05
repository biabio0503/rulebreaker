"""Check that a contract can be renamed without changing its binding or time frame."""

from collections.abc import Iterator
from dataclasses import dataclass

from pydantic import ValidationError

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Expr
from rulebreak.dsl.properties import PropertyBinder, PropertyError
from rulebreak.dsl.schema import Model, SemanticProperty
from rulebreak.verify.semantic_checks import Bound
from rulebreak.verify.symmetry import (
    Profile,
    action_role_pairs,
    render_expression,
    shape,
)


@dataclass
class Transfer:
    original: Bound
    proposed: SemanticProperty
    mapping: dict[str, str]
    rate_differs: bool


def _rate(expr: Expr) -> bool:
    return (
        expr.op in {"add", "sub"}
        and expr.children[0].op == "name"
        and expr.children[1].op == "literal"
        and type(expr.children[1].value) is int
        and expr.children[1].value >= 0
    )


def _compatible(peer: Profile, target: Profile, names: dict[str, str]) -> bool | None:
    """Allow quantitative variations only on corresponding, identically guarded writes."""
    if shape(peer.guard, names) != shape(target.guard, {}) or len(peer.writes) != len(
        target.writes
    ):
        return None
    varies = False
    for a, b in zip(peer.writes, target.writes, strict=True):
        if (names[a.field], a.op, shape(a.condition, names)) != (
            b.field,
            b.op,
            shape(b.condition, {}),
        ):
            return None
        if shape(a.value, names) != shape(b.value, {}):
            if not (
                _rate(a.value)
                and _rate(b.value)
                and a.value.op == b.value.op
                and shape(a.value.children[0], names) == shape(b.value.children[0], {})
            ):
                return None
            varies = True
    return varies


def _renaming(
    model: Model, duty: Bound, mapping: dict[str, str], target: Profile
) -> dict[str, str] | None:
    # Unanchored local names could denote another sibling's object. Only global
    # shared context outside both action programs can safely keep its name.
    result = {}
    for ref in duty.when.refs | duty.expect.refs:
        prefix, name = "", ref
        if (
            ref not in mapping
            and ref not in model.state
            and ref not in model.contribution
        ):
            for temporal in ("pre_", "post_"):
                if ref.startswith(temporal):
                    prefix, name = temporal, ref[len(temporal) :]
                    break
        if name in mapping:
            result[ref] = prefix + mapping[name]
        elif name in target.names:
            return None
        elif (
            name in model.state
            and model.state[name].scope == "shared"
            or (
                name in {"active_player", "game_result", "reward"} - model.state.keys()
                or name in model.contribution
            )
        ):
            result[ref] = ref
        else:
            return None
    return result


def transfers(
    compiled: Compiled, model: Model, duties: list[Bound]
) -> Iterator[Transfer]:
    sources: dict[str, list[Bound]] = {}
    for duty in duties:
        p = duty.spec
        if (
            p.action
            and p.kind in {"transition", "permission"}
            and not (p.rotation or p.prerequisite_actions or p.reset_action)
            and not (duty.when.op == "literal" and duty.when.value is False)
            and not (p.kind == "transition" and duty.expect.op == "literal")
        ):
            sources.setdefault(p.action, []).append(duty)
    binder = PropertyBinder(model)
    for peer, target, mapping in action_role_pairs(compiled, model, set(sources)):
        varies = _compatible(peer, target, mapping)
        if varies is None:
            continue
        for duty in sources[peer.action.id]:
            names = _renaming(model, duty, mapping, target)
            if names is None:
                continue
            p = duty.spec
            if p.actor and p.actor not in (target.action.actors or model.actors):
                continue
            data = p.model_dump()
            data.update(
                action=target.action.id,
                basis="inferred",
                source=f"{p.id}에서 유추한 {target.action.id} 계약",
                when=render_expression(duty.when, names),
                expect=render_expression(duty.expect, names),
                params={mapping[k]: v for k, v in p.params.items()},
            )
            try:
                spec = SemanticProperty.model_validate(data)
                bound = binder.bind(spec)
            except (PropertyError, ValidationError):
                continue
            if shape(bound.when, {}) != shape(duty.when, names) or shape(
                bound.expect, {}
            ) != shape(duty.expect, names):
                continue
            yield Transfer(duty, spec, mapping, varies)

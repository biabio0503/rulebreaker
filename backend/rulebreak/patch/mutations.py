"""Enumerate allowlisted finite edits without mutating the original revision."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterator
from copy import deepcopy
from dataclasses import dataclass, replace
from itertools import combinations, product
from typing import Any

import yaml

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Expr
from rulebreak.dsl.schema import BoolField, Model, RewardEffect, SetEffect
from rulebreak.dsl.source import Path


@dataclass(frozen=True)
class Edit:
    """One source-addressable change and its changed semantic AST node count."""

    path: Path
    before: Any
    after: Any
    cost: int


Choice = tuple[Edit, ...]


def _size(node: Expr) -> int:
    return 1 + sum(_size(child) for child in node.children)


def _distance(before: Expr, after: Expr) -> int:
    if before.key == after.key:
        return 0
    if any(before.key == child.key for child in after.children):
        return _size(after) - _size(before)
    if any(after.key == child.key for child in before.children):
        return _size(before) - _size(after)
    width = min(len(before.children), len(after.children))
    return (
        int(
            (before.op, before.kind, before.value)
            != (after.op, after.kind, after.value)
        )
        + sum(_distance(before.children[i], after.children[i]) for i in range(width))
        + sum(_size(c) for c in before.children[width:])
        + sum(_size(c) for c in after.children[width:])
    )


def _once(
    compiled: Compiled,
    model: Model,
    action_index: int,
    index: int,
    used_names: set[str],
) -> Choice:
    action = model.actions[action_index]
    # Leave enough room for the index and collision suffix within the identifier cap.
    stem = (
        action.id
        if len(action.id) <= 32
        else hashlib.sha256(action.id.encode()).hexdigest()[:24]
    )
    preferred = f"rb_once_{stem}_{index}"
    flag = preferred
    field = model.state.get(flag)
    reusable = (
        isinstance(field, BoolField)
        and field.scope == "actor"
        and field.initial is False
        and flag not in used_names
    )
    occupied = set(model.state) | used_names
    suffix = 1
    while not reusable and flag in occupied:
        flag = f"{preferred}_{suffix}"
        suffix += 1
    path: Path = ("actions", action_index, "effects", index)
    old = action.effects[index].when
    old_expr = compiled.expressions[(*path, "if")]
    unconditional = old_expr.op == "literal" and old_expr.value is True
    guard = f"not {flag}" if unconditional else f"({old}) and not {flag}"
    # Changing a literal True to (not flag) costs two nodes. Combining the old
    # predicate with (not flag) adds three. The original snapshot controls both rules.
    change = Edit((*path, "if"), old, guard, 2 if unconditional else 3)
    setter: dict[str, Any] = {"set": flag, "value": True}
    if not unconditional:
        setter["if"] = old
    # Count the set effect + its constant, and the explicit payout condition if present.
    mark = Edit(
        ("actions", action_index, "effects", len(action.effects)),
        None,
        setter,
        2 + (0 if unconditional else _size(old_expr)),
    )
    if reusable:
        return (change, mark)
    # A new Boolean declaration includes its initial-value node.
    return (
        change,
        Edit(
            ("state", flag),
            None,
            {"type": "bool", "initial": False, "scope": "actor"},
            2,
        ),
        mark,
    )


def mutation_groups(
    compiled: Compiled, expired: Callable[[], bool]
) -> list[list[Choice]]:
    """Group mutually exclusive alternatives by their original target effect."""
    model = compiled.model
    indices = {a.id: i for i, a in enumerate(model.actions)}
    groups: dict[tuple[int, int], list[Choice]] = {}
    used = set(model.context) | set(model.contribution) | {"reward"}
    for expr in compiled.expressions.values():
        used.update(expr.refs)
    for action in model.actions:
        used.update(action.params)
        used.update(
            effect.set for effect in action.effects if isinstance(effect, SetEffect)
        )
    for i, permission in enumerate(model.patch_allowlist):
        if expired():
            raise TimeoutError("Patch generation time budget exhausted.")
        a, j = indices[permission.action], permission.effect
        choices = groups.setdefault((a, j), [])
        path: Path = ("actions", a, "effects", j)
        effect = model.actions[a].effects[j]
        old_guard = compiled.expressions[(*path, "if")]
        for k, guard in enumerate(permission.guards):
            alternative = compiled.expressions[("patch_allowlist", i, "guards", k)]
            cost = _distance(old_guard, alternative)
            if cost:
                choices.append((Edit((*path, "if"), effect.when, guard, cost),))
        if isinstance(effect, RewardEffect):
            old_reward = compiled.expressions[(*path, "add_reward")]
            for reward in permission.rewards:
                cost = _distance(old_reward, Expr("literal", old_reward.kind, reward))
                if cost:
                    choices.append(
                        (Edit((*path, "add_reward"), effect.add_reward, reward, cost),)
                    )
        if permission.once_per_actor:
            choices.append(_once(compiled, model, a, j, used))
    return [options for _, options in sorted(groups.items()) if options]


def plans(
    groups: list[list[Choice]], budget: int, expired: Callable[[], bool]
) -> Iterator[Choice]:
    """Try one site first, then combinations of different sites within budget."""
    groups = [
        [choice for choice in options if sum(e.cost for e in choice) <= budget]
        for options in groups
    ]
    groups = [options for options in groups if options]
    cheapest = sorted(min(sum(e.cost for e in c) for c in g) for g in groups)
    for size in range(1, min(len(groups), budget) + 1):
        if sum(cheapest[:size]) > budget:
            break
        for selected in combinations(groups, size):
            for choices in product(*selected):
                if expired():
                    raise TimeoutError("Patch generation time budget exhausted.")
                edits = tuple(edit for choice in choices for edit in choice)
                if sum(edit.cost for edit in edits) <= budget:
                    yield edits


def materialize(tree: dict[str, Any], edits: Choice) -> tuple[str, Choice]:
    """Apply a plan to a fresh tree, resolving multiple appended effects in source order."""
    mutable = deepcopy(tree)
    actual = []
    for edit in edits:
        parent: Any = mutable
        for key in edit.path[:-1]:
            parent = parent[key]
        last = edit.path[-1]
        if isinstance(parent, list) and edit.before is None:
            edit = replace(edit, path=(*edit.path[:-1], len(parent)))
            parent.append(deepcopy(edit.after))
        else:
            parent[last] = deepcopy(edit.after)
        actual.append(edit)
    return yaml.safe_dump(mutable, sort_keys=False, allow_unicode=True), tuple(actual)

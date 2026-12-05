"""Finite, source-addressed intervention alternatives for the observed slice."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from copy import deepcopy
from typing import Any

from rulebreak.dsl.compiler import Compiled, Compiler
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import BoolField, EnumField, Model
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Step
from rulebreak.patch.board import _formula
from rulebreak.patch.mutations import Edit
from rulebreak.patch.semantic_edits import semantic_edits

from .cause_slice import Slice
from .semantic_checks import Bound
from .semantic_types import SemanticRequest, SemanticWitness

MAX_DOMAIN = 32
MAX_ALTERNATIVES = 256


class AnalysisLimit(Exception):
    """An unchecked part of the catalogue prevents reporting proved minimality."""


def _values(engine: Engine, name: str) -> Sequence[Scalar] | None:
    field = engine.model.state.get(name)
    if isinstance(field, BoolField):
        return (False, True)
    if isinstance(field, EnumField):
        return tuple(repr(value) for value in field.values)
    domain = field or (
        engine.model.reward if name == "reward" else engine.model.contribution[name]
    )
    lo, hi = domain.min, domain.max
    if field is None:
        hi = domain.max - domain.min
        lo = -hi if name == "reward" else 0
    if hi - lo + 1 > MAX_DOMAIN:
        return None
    return range(lo, hi + 1)


def _read(tree: dict[str, Any], path: Path) -> Any:
    value: Any = tree
    for part in path:
        value = value[part]
    return value


def compiled_edit(
    base: Compiled, tree: dict[str, Any], edits: tuple[Edit, ...]
) -> Compiled:
    """Apply edits on a fresh source tree and run the model's full compiler."""
    revised = deepcopy(tree)
    for edit in edits:
        parent = _read(revised, edit.path[:-1])
        if edit.before is None and isinstance(parent, list):
            parent.append(deepcopy(edit.after))
        else:
            parent[edit.path[-1]] = deepcopy(edit.after)
    return Compiler(Model.model_validate(revised), dict(base.spans)).run()


def _scoped_guard(engine: Engine, bound: Bound, step: Step) -> Edit | None:
    """A necessary precondition only narrows the original admission decision."""
    spec = bound.spec
    idx = next(
        (
            i
            for i, action in enumerate(engine.model.actions)
            if action.id == step.move.action
        ),
        None,
    )
    if idx is None or spec.kind != "permission":
        return None
    action = engine.model.actions[idx]
    path: Path = ("actions", idx, "guard")
    fields = (
        engine.model.state.keys()
        | engine.model.contribution.keys()
        | {"active_player", "reward"}
    )
    names = {f"pre_{name}": name for name in fields}
    required = _formula(bound.expect, names)
    when = _formula(bound.when, names)
    old = _formula(engine.compiled.expressions[path], {})
    if required is None or when is None or old is None:
        return None
    scope = [when]
    if spec.actor and set(action.actors or engine.actors) != {spec.actor}:
        if (
            "active_player"
            in action.params.keys()
            | engine.model.state.keys()
            | engine.model.contribution.keys()
        ):
            return None
        scope.append(f"active_player == {spec.actor!r}")
    for key, value in spec.params.items():
        literal = str(value).lower() if type(value) is bool else repr(value)
        scope.append(f"{key} == {literal}")
    applicable = " and ".join(f"({item})" for item in scope)
    return Edit(
        path, action.guard, f"({old}) and ((not ({applicable})) or ({required}))", 1
    )


def alternatives(
    engine: Engine,
    request: SemanticRequest,
    witness: SemanticWitness,
    bound: Bound,
    steps: tuple[Step, ...],
    traced: Slice,
    tree: dict[str, Any],
    check: Callable[[], None],
) -> tuple[dict[Path, list[Edit]], bool]:
    """Group single-source variants before testing every singleton and pair of sites."""
    groups: dict[Path, list[Edit]] = {}
    seen: set[tuple[Path, str]] = set()

    domains_complete = True

    def values_for(name: str) -> Sequence[Scalar]:
        nonlocal domains_complete
        values = _values(engine, name)
        if values is None:
            domains_complete = False
            return ()
        return values

    def add(site: Path, edit: Edit) -> None:
        check()
        key = (site, json.dumps(edit.after, sort_keys=True))
        if key in seen or (
            edit.before == edit.after and type(edit.before) is type(edit.after)
        ):
            return
        seen.add(key)
        if len(seen) > MAX_ALTERNATIVES:
            raise AnalysisLimit("alternative_limit")
        groups.setdefault(site, []).append(edit)

    for path, name in traced.writers.items():
        check()
        values = (False, True) if path[-1] == "if" else values_for(name)
        original = _read(tree, path)
        for value in values:
            add(path, Edit(path, original, value, 1))
    for site, names in traced.omitted.items():
        action = engine.model.actions[int(site[1])]
        if len(action.effects) >= 64:
            continue
        for name in sorted(names):
            for value in values_for(name):
                effect: dict[str, Any]
                if name == "reward":
                    effect = {"add_reward": value}
                elif name in engine.model.contribution:
                    effect = {"add_contribution": name, "value": value}
                else:
                    effect = {"set": name, "value": value}
                add(site, Edit((*site, len(action.effects)), None, effect, 1))
    if steps and bound.spec.kind == "permission":
        guard = _scoped_guard(engine, bound, steps[-1])
        if guard is not None:
            add(guard.path, guard)
    for edit in semantic_edits(engine.compiled, request, witness):
        check()
        if edit.path in traced.writers:
            add(edit.path, edit)
        elif edit.path[:-1] in traced.omitted and isinstance(edit.after, dict):
            target = edit.after.get("set", edit.after.get("add_contribution", "reward"))
            if target in traced.omitted[edit.path[:-1]]:
                add(edit.path[:-1], edit)
        elif (
            (
                steps
                and bound.spec.kind == "permission"
                and edit.path[-1] in {"guard", "actors"}
            )
            or bound.spec.kind == "terminal"
            and edit.path == ("terminal",)
        ):
            add(edit.path, edit)
    return groups, domains_complete

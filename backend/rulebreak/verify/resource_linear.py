"""Exact sparse positive null vectors of atomic, guard-indexed resource changes."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import combinations
from math import gcd
from typing import cast

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Expr, SemanticKey
from rulebreak.dsl.schema import ContributionEffect, IntField, RewardEffect, SetEffect

# Caps bound enumeration independently of the size of the state space.
MAX_GROUPS = 256
MAX_ROWS = 32
MAX_WEIGHT = 16
MAX_RELATIONS = 16


@dataclass(frozen=True)
class ActionRows:
    action: str
    rows: tuple[dict[str, int], ...]
    references: frozenset[str]
    unknown: frozenset[str]


@dataclass(frozen=True)
class Relation:
    fields: tuple[str, ...]
    weights: tuple[int, ...]
    support: tuple[str, ...]
    exceptions: tuple[str, ...]
    scoped: tuple[str, ...]


def _affine(expr: Expr, factor: int, terms: dict[str, int]) -> bool:
    if expr.kind.kind != "int":
        return False
    if expr.op == "name":
        terms[str(expr.value)] += factor
    elif expr.op == "literal":
        terms[""] += factor * cast(int, expr.value)
    elif expr.op == "neg":
        return _affine(expr.children[0], -factor, terms)
    elif expr.op in {"add", "sub"}:
        return _affine(expr.children[0], factor, terms) and _affine(
            expr.children[1], factor if expr.op == "add" else -factor, terms
        )
    else:
        return False
    return True


def action_rows(compiled: Compiled) -> list[ActionRows]:
    """Expand each symbolic delta into independent monomial and predicate rows."""
    model = compiled.model
    actions = []
    for i, action in enumerate(model.actions):
        base = ("actions", i)
        guard = compiled.expressions[(*base, "guard")]
        if guard.op == "literal" and guard.value is False:
            continue
        refs = set(guard.refs)
        matrix: dict[tuple[SemanticKey, str], dict[str, int]] = defaultdict(
            lambda: defaultdict(int)
        )
        unknown = set()
        for j, effect in enumerate(action.effects):
            path = (*base, "effects", j)
            condition = compiled.expressions[(*path, "if")]
            if condition.op == "literal" and condition.value is False:
                continue
            expr = compiled.expressions[
                (*path, "add_reward" if isinstance(effect, RewardEffect) else "value")
            ]
            if isinstance(effect, SetEffect):
                field = effect.set
                if not isinstance(model.state[field], IntField):
                    continue
            elif isinstance(effect, ContributionEffect):
                field = effect.add_contribution
            else:
                field = "reward"
            refs.update({field} | expr.refs | condition.refs)
            terms: dict[str, int] = defaultdict(int)
            if not _affine(expr, 1, terms):
                unknown.add(field)
                continue
            if isinstance(effect, SetEffect):
                terms[field] -= 1
            for monomial, coefficient in terms.items():
                matrix[condition.key, monomial][field] += coefficient
        rows = tuple(
            {f: v for f, v in row.items() if v}
            for row in matrix.values()
            if any(row.values())
        )
        actions.append(ActionRows(action.id, rows, frozenset(refs), frozenset(unknown)))
    return actions


def _positive(vector: tuple[int, ...]) -> tuple[int, ...] | None:
    if all(c < 0 for c in vector):
        vector = tuple(-c for c in vector)
    if not all(c > 0 for c in vector):
        return None
    scale = gcd(*vector)
    primitive = tuple(c // scale for c in vector)
    return primitive if max(primitive) <= MAX_WEIGHT else None


def _normals(rows: list[tuple[int, ...]], width: int) -> Iterator[tuple[int, ...]]:
    if width == 2:
        for a, b in rows:
            yield b, -a
    else:
        for (a, b, c), (d, e, f) in combinations(rows, 2):
            yield b * f - c * e, c * d - a * f, a * e - b * d


def infer(
    compiled: Compiled, check_time: Callable[[], None]
) -> tuple[list[Relation], set[str]]:
    """Find identifiable pair/triple exchange laws supported by a strict action majority."""
    actions = action_rows(compiled)
    limits = set()
    if any(a.unknown for a in actions):
        limits.add("unsupported_effect")
    neighbors: dict[str, set[str]] = defaultdict(set)
    for action in actions:
        for row in action.rows:
            for x, y in combinations(sorted(row), 2):
                if row[x] * row[y] < 0:
                    neighbors[x].add(y)
                    neighbors[y].add(x)
    pairs = sorted((x, y) for x in neighbors for y in neighbors[x] if x < y)
    triples = {
        tuple(sorted((x, y, z)))
        for x in neighbors
        for y, z in combinations(neighbors[x], 2)
    }
    groups = [*pairs, *sorted(triples)]
    if len(groups) > MAX_GROUPS:
        limits.add("group_limit")
    relations = []
    for fields in groups[:MAX_GROUPS]:
        check_time()
        projected = {}
        for action in actions:
            if action.unknown.intersection(fields):
                continue
            rows = {tuple(row.get(f, 0) for f in fields) for row in action.rows}
            rows.discard((0,) * len(fields))
            if rows:
                projected[action.action] = rows
        all_rows = sorted(set().union(*projected.values()))
        if len(all_rows) > MAX_ROWS:
            limits.add("row_limit")
            continue
        for weights in sorted(
            {w for v in _normals(all_rows, len(fields)) if (w := _positive(v))}
        ):
            check_time()
            support = tuple(
                name
                for name, rows in projected.items()
                if all(
                    sum(a * b for a, b in zip(row, weights, strict=True)) == 0
                    for row in rows
                )
            )
            if len(support) < 2 or 2 * len(support) <= len(projected):
                continue
            # A triple needs two independent rows inside its supporters themselves.
            if len(fields) == 3:
                conserved = sorted(set().union(*(projected[k] for k in support)))
                if not any(any(v) for v in _normals(conserved, 3)):
                    continue
            exceptions = tuple(k for k in projected if k not in support)
            scoped = tuple(
                a.action
                for a in actions
                if a.action in exceptions
                and len(a.references.intersection(fields)) >= 2
            )
            relations.append(Relation(fields, weights, support, exceptions, scoped))
            if len(relations) > MAX_RELATIONS:
                limits.add("relation_limit")
                return relations[:MAX_RELATIONS], limits
    return relations, limits

"""Find action families and instantiate role-preserving majority hypotheses."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from typing import Literal

from pydantic import ValidationError

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.expressions import Expr, SemanticKey
from rulebreak.dsl.properties import PropertyBinder, PropertyError
from rulebreak.dsl.schema import (
    Action,
    BoolField,
    ContributionEffect,
    Domain,
    EnumField,
    IntField,
    Model,
    RewardEffect,
    SemanticProperty,
    StateField,
)
from rulebreak.dsl.source import Path

from .semantic_types import DEFAULT_STRATEGY, Strategy

__all__ = [
    "DEFAULT_STRATEGY",
    "Hypothesis",
    "Profile",
    "Strategy",
    "Write",
    "action_role_pairs",
    "hypotheses",
    "render_expression",
    "shape",
    "symmetry_families",
]

OPS = {
    "eq": "==",
    "ne": "!=",
    "lt": "<",
    "gt": ">",
    "le": "<=",
    "ge": ">=",
    "sub": "-",
    "add": "+",
    "and": "and",
    "or": "or",
}


def _tokens(name: str) -> tuple[str, ...]:
    return tuple(
        t.lower()
        for t in re.findall(r"[A-Z]+(?=[A-Z][a-z]|$)|[A-Z]?[a-z]+|[A-Z]+|[0-9]+", name)
    )


def _domain(field: Domain | StateField) -> str:
    scope = getattr(field, "scope", "param")
    if isinstance(field, IntField):
        return f"{scope}:int:{field.min}:{field.max}"
    if isinstance(field, EnumField):
        return f"{scope}:enum:{tuple(sorted(field.values))}"
    assert isinstance(field, BoolField)
    return f"{scope}:bool"


def _total(expr: Expr) -> bool:
    # All referenced operands exist and are typed in a compiled action environment.
    # Arithmetic may overflow; a comparison containing it cannot be reordered.
    return expr.op not in {"add", "sub", "neg"} and all(
        _total(c) for c in expr.children
    )


def shape(expr: Expr, roles: Mapping[str, str]) -> SemanticKey:
    """Canonicalize typed, total comparisons; retain ordered arithmetic/short circuits."""
    if expr.op == "name":
        name = str(expr.value)
        return ("name", roles.get(name, name), expr.kind.kind, expr.kind.values)
    if expr.op == "literal":
        return expr.key
    op = expr.op
    children = [shape(c, roles) for c in expr.children]
    if _total(expr):
        if op == "not" and expr.children[0].op == "not":
            return shape(expr.children[0].children[0], roles)
        if op in {"gt", "ge"}:
            op = {"gt": "lt", "ge": "le"}[op]
            children.reverse()
        elif op in {"eq", "ne", "and", "or"}:
            children.sort(key=repr)
    return (op, *children)


def render_expression(
    expr: Expr, names: Mapping[str, str], before: frozenset[str] = frozenset()
) -> str:
    """Serialize the bound DSL tree using exact variable names and evaluation order."""
    if expr.op == "literal":
        return repr(expr.value)
    if expr.op == "name":
        name = names[str(expr.value)]
        return "pre_" + name if name in before else name
    children = [render_expression(c, names, before) for c in expr.children]
    if expr.op in {"not", "neg"}:
        return "(" + ("not " if expr.op == "not" else "-") + children[0] + ")"
    return "(" + (" " + OPS[expr.op] + " ").join(children) + ")"


@dataclass(frozen=True)
class Write:
    field: str
    op: str
    condition: Expr
    value: Expr
    index: int

    def key(self, roles: Mapping[str, str]) -> SemanticKey:
        return (
            self.op,
            roles.get(self.field, self.field),
            shape(self.condition, roles),
            shape(self.value, roles),
        )


@dataclass
class Profile:
    index: int
    action: Action
    guard: Expr
    writes: tuple[Write, ...]
    names: frozenset[str]


def _profiles(compiled: Compiled, model: Model) -> list[Profile]:
    profiles = []
    exprs = compiled.expressions
    for i, action in enumerate(model.actions):
        guard = exprs[("actions", i, "guard")]
        names = set(guard.refs) | set(action.params)
        writes = []
        for j, effect in enumerate(action.effects):
            base = ("actions", i, "effects", j)
            if isinstance(effect, RewardEffect):
                name, op, key = "reward", "reward", "add_reward"
            elif isinstance(effect, ContributionEffect):
                name, op, key = effect.add_contribution, "contribution", "value"
            else:
                name, op, key = effect.set, "set", "value"
            value, condition = exprs[(*base, key)], exprs[(*base, "if")]
            names |= {name} | value.refs | condition.refs
            writes.append(Write(name, op, condition, value, j))
        profiles.append(Profile(i, action, guard, tuple(writes), frozenset(names)))
    return profiles


def _roles(model: Model, family: Sequence[Profile]) -> dict[str, dict[str, str]]:
    uses = Counter(n for p in family for n in p.names)
    result = {}
    for p in family:
        roles = {}
        for name in p.names:
            if name in p.action.params:
                bindings = tuple(
                    sorted(
                        k
                        for k, v in (p.action.target_bindings or {}).items()
                        if v == name
                    )
                )
                roles[name] = (
                    "@param:" + _domain(p.action.params[name]) + repr(bindings)
                )
            elif name in model.state and uses[name] == 1:
                roles[name] = "@object:" + _domain(model.state[name])
        ambiguous = Counter(roles.values())
        result[p.action.id] = {
            name: roles[name] if name in roles and ambiguous[roles[name]] == 1 else name
            for name in p.names
        }
    return result


def _align_objects(
    model: Model, family: list[Profile], roles: dict[str, dict[str, str]]
) -> None:
    """Recover a repeated object role even when the outlier reads/writes a sibling's field."""
    anchors: dict[SemanticKey, dict[str, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for p in family:
        domains = {n: _domain(model.state[n]) for n in p.names if n in model.state}
        for clause in p.guard.children if p.guard.op == "and" else (p.guard,):
            for n in clause.refs & domains.keys():
                anchors[("test", shape(clause, domains), domains[n])][p.action.id].add(
                    n
                )
        for w in p.writes:
            if w.field in domains:
                anchors[("assign", w.key(domains))][p.action.id].add(w.field)
    # Only a one-to-one alignment with evidence in every member authorizes
    # replacing a field that is also mentioned by another action. Leave any
    # conflicting equally supported mapping unresolved.
    aligned: dict[str, dict[str, set[tuple[str, ...]]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for by_action in anchors.values():
        if len(by_action) != len(family) or any(
            len(v) != 1 for v in by_action.values()
        ):
            continue
        ordered = tuple(next(iter(by_action[p.action.id])) for p in family)
        if len(set(ordered)) != len(family):
            continue
        for p, field in zip(family, ordered, strict=True):
            aligned[p.action.id][field].add(ordered)
    for action, fields in aligned.items():
        for field, matches in fields.items():
            if len(matches) == 1:
                roles[action][field] = "@aligned:" + repr(next(iter(matches)))


def action_role_pairs(
    compiled: Compiled, model: Model, sources: set[str]
) -> Iterator[tuple[Profile, Profile, dict[str, str]]]:
    """Align pairs for an existing contract, without assuming a majority intention."""
    for left, right in combinations(_profiles(compiled, model), 2):
        if not sources.intersection((left.action.id, right.action.id)):
            continue
        if set(left.action.actors or model.actors) != set(
            right.action.actors or model.actors
        ):
            continue
        family = [left, right]
        roles = _roles(model, family)
        _align_objects(model, family, roles)
        for a, b in ((left, right), (right, left)):
            if a.action.id not in sources:
                continue
            src, dest = roles[a.action.id], roles[b.action.id]
            if (
                len(set(src.values())) != len(src)
                or set(src.values()) != set(dest.values())
                or len(src) != len(dest)
            ):
                continue
            reverse = {role: name for name, role in dest.items()}
            mapping = {name: reverse[role] for name, role in src.items()}
            if {mapping[n] for n in a.action.params} != set(b.action.params):
                continue
            if any(
                _domain(domain) != _domain(b.action.params[mapping[n]])
                for n, domain in a.action.params.items()
            ):
                continue
            if {k: mapping[n] for k, n in (a.action.target_bindings or {}).items()} != (
                b.action.target_bindings or {}
            ):
                continue
            if any(
                mapping[n] not in model.state
                or _domain(model.state[n]) != _domain(model.state[mapping[n]])
                for n in a.names & model.state.keys()
            ):
                continue
            yield a, b, mapping


def _features(p: Profile, roles: Mapping[str, str]) -> Counter[SemanticKey]:
    features: Counter[SemanticKey] = Counter()
    conjuncts = p.guard.children if p.guard.op == "and" else (p.guard,)
    for clause in conjuncts:
        if clause.op != "literal" or clause.value is not True:
            features[("guard", shape(clause, roles))] += 1
    for w in p.writes:
        features[("write", w.key(roles))] += 1
    return features


def _structural_groups(
    model: Model, profiles: list[Profile], strategy: Strategy
) -> list[list[Profile]]:
    # Build similarities over complete AST clauses and typed output roles. A
    # complete-link group requires every pair to match; a generic bridge action
    # cannot transitively join two dissimilar mechanisms.
    family_roles = _roles(model, profiles)
    features = []
    domains = []
    for p in profiles:
        abstract = {n: _domain(model.state[n]) for n in p.names if n in model.state}
        abstract.update({n: _domain(f) for n, f in p.action.params.items()})
        bag = _features(p, abstract)
        if strategy == "dependency":
            bag.update(
                {
                    ("bound", *k): v
                    for k, v in _features(p, family_roles[p.action.id]).items()
                }
            )
            # A comparator edit changes the exact AST while preserving its
            # inputs. Keep this weaker signal alongside exact clause evidence.
            roles = family_roles[p.action.id]
            clauses = p.guard.children if p.guard.op == "and" else (p.guard,)
            for clause in clauses:
                if clause.refs:
                    bag[
                        ("guard_inputs", tuple(sorted(roles[n] for n in clause.refs)))
                    ] += 1
        features.append(bag)
        domains.append(
            (
                frozenset(p.action.actors or model.actors),
                tuple(sorted(_domain(v) for v in p.action.params.values())),
            )
        )
    scores = {}
    for i, a in enumerate(features):
        for j in range(i):
            b = features[j]
            total = a.total() + b.total()
            scores[j, i] = (
                2 * (a & b).total() / total
                if total and domains[i] == domains[j]
                else 0.0
            )
    groups = [[i] for i in range(len(profiles))]
    while len(groups) > 1:
        best = 0.0
        pair = None
        for i, left in enumerate(groups):
            for j in range(i):
                score = min(
                    scores[min(x, y), max(x, y)] for x in left for y in groups[j]
                )
                if score >= 0.55 and score > best:
                    best, pair = score, (j, i)
        if pair is None:
            break
        j, i = pair
        groups[j].extend(groups.pop(i))
    return [[profiles[i] for i in sorted(group)] for group in groups if len(group) >= 3]


def _families(
    compiled: Compiled, model: Model, strategy: Strategy
) -> list[list[Profile]]:
    groups: dict[str, list[Profile]] = defaultdict(list)
    profiles = _profiles(compiled, model)
    if strategy != "prefix":
        return _structural_groups(model, profiles, strategy)
    for profile in profiles:
        parts = _tokens(profile.action.id)
        if parts:
            groups[parts[0]].append(profile)
    return [group for group in groups.values() if len(group) >= 3]


def symmetry_families(
    compiled: Compiled, strategy: Strategy = DEFAULT_STRATEGY
) -> list[tuple[str, ...]]:
    """Return the action IDs in each proposed family, before evidence collection."""
    return [
        tuple(p.action.id for p in family)
        for family in _families(compiled, compiled.model, strategy)
    ]


@dataclass(frozen=True)
class Hypothesis:
    spec: SemanticProperty
    peer: Profile
    target: Profile
    mapping: dict[str, str]
    field: str | None
    peer_field: str | None
    cause: Path


def _rate(expr: Expr, roles: Mapping[str, str]) -> SemanticKey | None:
    if expr.op in {"sub", "add"}:
        left, right = expr.children
        if (
            left.op == "name"
            and right.op == "literal"
            and type(right.value) is int
            and right.value > 0
        ):
            return (expr.op, shape(left, roles))
    return None


def _hypothesis(
    compiled: Compiled,
    model: Model,
    target: Profile,
    peers: list[Profile],
    peer: Profile,
    strategy: Strategy,
    roles: dict[str, dict[str, str]],
    ident: str,
) -> Hypothesis | None:
    # Actor restrictions and parameter roles define the applicable move domain.
    actors = set(model.actors)
    if any(
        set(p.action.actors or actors) != set(target.action.actors or actors)
        for p in peers
    ):
        return None
    target_roles, peer_roles = roles[target.action.id], roles[peer.action.id]
    reverse = {role: name for name, role in target_roles.items()}
    mapping = {}
    for name, role in peer_roles.items():
        if role.startswith("@") and role not in reverse:
            return None
        mapping[name] = reverse.get(role, name)
    if {mapping[n] for n in peer.action.params} != set(target.action.params):
        return None
    compatible_guard = shape(peer.guard, peer_roles) == shape(
        target.guard, target_roles
    )
    pw = [w.key(peer_roles) for w in peer.writes]
    tw = [w.key(target_roles) for w in target.writes]
    field = peer_field = None
    when = "True"
    cause: Path
    leading = ("actions", target.index)
    if not compatible_guard and pw == tw:
        kind: Literal["permission", "transition"] = "permission"
        expect = render_expression(peer.guard, mapping)
        cause = (
            (*leading, "guard") if (*leading, "guard") in compiled.spans else leading
        )
    elif compatible_guard and pw != tw:
        missing = [w for w in peer.writes if w.key(peer_roles) not in tw]
        extra = [w for w in target.writes if w.key(target_roles) not in pw]
        if len(missing) != 1 or len(extra) > 1:
            return None
        rule = missing[0]
        if sum(w.field == rule.field for w in peer.writes) != 1:
            return None
        field, peer_field = mapping[rule.field], rule.field
        kind = "transition"
        when = render_expression(rule.condition, mapping)
        fields = frozenset(
            mapping[n] for n in peer.names if n not in peer.action.params
        )
        rhs = render_expression(rule.value, mapping, fields)
        if rule.op != "set":
            rhs = f"(pre_{field} + {rhs})"
        expect = f"post_{field} == {rhs}"
        cause = (*leading, "effects")
        if extra:
            other = extra[0]
            # Preserve positive price/payout variation within an otherwise
            # identical constant-rate update. Missing or redirected writes
            # still supply a testable post-state hypothesis.
            rate = _rate(rule.value, peer_roles)
            if (
                strategy == "dependency"
                and field == other.field
                and rule.op == other.op
                and rate is not None
                and rate == _rate(other.value, target_roles)
                and shape(rule.condition, peer_roles)
                == shape(other.condition, target_roles)
            ):
                return None
            if field != other.field and other.op == rule.op == "set":
                cause = (*cause, other.index, "set")
            elif field == other.field:
                key = (
                    "if"
                    if shape(rule.condition, peer_roles)
                    != shape(other.condition, target_roles)
                    else ("add_reward" if other.op == "reward" else "value")
                )
                cause = (*cause, other.index, key)
    else:
        return None
    peer_ids = ", ".join(p.action.id for p in peers[:4])
    if len(peers) > 4:
        peer_ids += f" (+{len(peers) - 4})"
    source = f"Assuming {target.action.id} follows the same {kind} rule as {peer_ids}. A distinct ability, role or cost may be intentional."
    try:
        spec = SemanticProperty(
            id=ident,
            action=target.action.id,
            basis="inferred",
            kind=kind,
            when=when,
            expect=expect,
            source=source,
        )
        PropertyBinder(model).bind(spec)
    except (ValidationError, PropertyError):
        return None
    return Hypothesis(spec, peer, target, mapping, field, peer_field, cause)


def hypotheses(
    compiled: Compiled, strategy: Strategy, used_ids: set[str]
) -> list[Hypothesis]:
    """Instantiate only a strict majority of at least two equivalent sibling programs."""
    result = []
    model = compiled.model
    for family in _families(compiled, model, strategy):
        roles = _roles(model, family)
        if strategy == "dependency":
            _align_objects(model, family, roles)
        patterns: dict[SemanticKey, list[Profile]] = defaultdict(list)
        for profile in family:
            r = roles[profile.action.id]
            patterns[
                (shape(profile.guard, r), *(w.key(r) for w in profile.writes))
            ].append(profile)
        majority = max(patterns.values(), key=len)
        if len(majority) * 2 <= len(family):
            continue
        for p in family:
            if p in majority:
                continue
            ident = f"symmetry_{p.index}"
            while ident in used_ids:
                ident += "_"
                if len(ident) > 64:
                    break
            for peer in majority:
                h = _hypothesis(
                    compiled, model, p, majority, peer, strategy, roles, ident
                )
                if h:
                    result.append(h)
                    used_ids.add(ident)
    return result

"""Locate a single differing RHS or predicate in a reached preserving exchange."""

from rulebreak.dsl.expressions import SemanticKey
from rulebreak.dsl.schema import ContributionEffect, RewardEffect, SetEffect
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine

from .board_types import Location
from .cause_slice import source_location
from .semantic_types import SemanticWitness


def _clauses(
    engine: Engine, index: int, fields: set[str]
) -> dict[tuple[str, str], tuple[SemanticKey, Path]] | None:
    clauses = {}
    seen = set()
    for j, effect in enumerate(engine.model.actions[index].effects):
        if isinstance(effect, SetEffect):
            name = effect.set
        elif isinstance(effect, ContributionEffect):
            name = effect.add_contribution
        else:
            name = "reward"
        if name not in fields:
            continue
        if name in seen:
            return None  # Multiple additive lines need a separate alignment proof.
        seen.add(name)
        value_key = "add_reward" if isinstance(effect, RewardEffect) else "value"
        for key in (value_key, "if"):
            path: Path = ("actions", index, "effects", j, key)
            clauses[name, key] = engine.compiled.expressions[path].key, path
    return clauses


def source_candidates(
    engine: Engine, witness: SemanticWitness, fields: set[str], peers: list[str]
) -> list[Location]:
    """Compare like-for-like writes. Retain the verifier's alternatives on disagreement."""
    indices = {a.id: i for i, a in enumerate(engine.model.actions)}
    index = indices[witness.moves[-1].action]
    current = _clauses(engine, index, fields)
    if not current:
        return witness.causes
    if len({f for f, _ in current}) == 1 and len(fields) == 2:
        return [source_location(engine, ("actions", index, "effects"))]
    alternatives = set()
    for peer in peers:
        other = _clauses(engine, indices[peer], fields)
        if not other or current.keys() != other.keys():
            continue
        differences = [
            path for key, (expr, path) in current.items() if expr != other[key][0]
        ]
        if len(differences) == 1:
            alternatives.add(differences[0])
    if len(alternatives) == 1:
        return [source_location(engine, alternatives.pop())]
    return witness.causes

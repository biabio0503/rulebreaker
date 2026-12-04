"""Backward data and control dependencies for one independently replayable witness."""

from __future__ import annotations

from rulebreak.dsl.schema import ContributionEffect, RewardEffect, SetEffect
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, Step


def invariant_sources(
    engine: Engine, rule: str, moves: tuple[Move, ...]
) -> tuple[Path, ...]:
    """Return source paths that supplied or retained values in the failing actor's view."""
    trace = engine.replay(moves)
    if rule not in engine.invariants(trace.final) or not all(
        s.allowed for s in trace.steps
    ):
        raise ValueError("The trace does not witness this invariant.")
    actor, _, index = rule.split(".")
    equality: Path = ("invariants", int(index))
    refs = engine.compiled.expressions[equality].refs
    return (equality, *state_sources(engine, actor, refs, trace.steps))


def state_sources(
    engine: Engine,
    actor: str,
    refs: frozenset[str] | set[str],
    steps: tuple[Step, ...],
    *,
    legacy: bool = False,
) -> tuple[Path, ...]:
    """Slice the queried actor's named observations at the end of an accepted prefix."""
    positions: list[Path] = []
    fields = set(engine.model.state) | set(engine.contribution_names) | {"reward"}

    def slot(owner: str, field: str) -> tuple[str, str]:
        return ("shared" if field in engine.shared_names else "actor." + owner, field)

    needed = {slot(actor, k) for k in refs & fields}
    actions = {a.id: i for i, a in enumerate(engine.model.actions)}
    for step in reversed(steps):
        if not step.allowed and not legacy:
            continue
        action = engine.model.actions[actions[step.move.action]]
        base: Path = ("actions", actions[action.id])
        reads: set[str] = set()
        assigned: set[tuple[str, str]] = set()
        relevant = False
        for i, (effect, event) in enumerate(
            zip(action.effects, step.effects, strict=True)
        ):
            key = "value"
            if isinstance(effect, SetEffect):
                target = effect.set
            elif isinstance(effect, ContributionEffect):
                target = effect.add_contribution
            else:
                assert isinstance(effect, RewardEffect)
                target, key = "reward", "add_reward"
            current = slot(step.move.actor, target)
            if current not in needed:
                continue
            relevant = True
            path = (*base, "effects", i)
            for tail in ("if", key) if event.fired else ("if",):
                item = (*path, tail)
                if item in engine.compiled.spans:
                    positions.append(item)
                reads.update(engine.compiled.expressions[item].refs)
            if event.fired and isinstance(effect, SetEffect):
                assigned.add(current)
        if relevant:
            guard = (*base, "guard")
            if guard in engine.compiled.spans:
                positions.append(guard)
            reads.update(engine.compiled.expressions[guard].refs)
        needed.difference_update(assigned)
        params = set() if legacy else set(action.params)
        needed.update(slot(step.move.actor, k) for k in (reads - params) & fields)
        positions.extend((*base, "params", k) for k in sorted(reads & params))
    for owner, name in sorted(needed):
        positions.append(engine.initial_path(owner.removeprefix("actor."), name))
    return tuple(dict.fromkeys(positions))

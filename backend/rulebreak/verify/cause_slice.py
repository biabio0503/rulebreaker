"""Backward slice of committed values at the first violation, in atomic step order."""

from __future__ import annotations

from dataclasses import dataclass, field

from rulebreak.dsl.schema import ContributionEffect, RewardEffect, SetEffect
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Step

from .board_types import Location, location
from .semantic_causes import diagnostic_reads, observation_values
from .semantic_checks import Bound, env
from .semantic_types import SemanticWitness


@dataclass
class Slice:
    sources: dict[Path, None] = field(default_factory=dict)
    writers: dict[Path, str] = field(default_factory=dict)
    omitted: dict[Path, set[str]] = field(default_factory=dict)
    preceding: set[int] = field(default_factory=set)
    # Concrete original edges at which a changed precursor can reach this observation.
    producer_steps: dict[Path, set[int]] = field(default_factory=dict)


def source_location(engine: Engine, path: Path) -> Location:
    """Use an existing source node as the insertion site of a missing clause."""
    anchor = path
    while anchor and anchor not in engine.compiled.spans:
        anchor = anchor[:-1]
    return location(engine.compiled, "candidate", anchor or path)


def trace_sources(
    engine: Engine, bound: Bound, witness: SemanticWitness, steps: tuple[Step, ...]
) -> Slice:
    """Follow the actor-qualified reads and guards that supplied the observed result."""
    result = Slice()
    actor = witness.actor
    fields = engine.model.state.keys() | engine.model.contribution.keys() | {"reward"}
    last = steps[-1] if steps else None
    spec = bound.spec
    positions = {action.id: i for i, action in enumerate(engine.model.actions)}

    def slot(owner: str, name: str) -> tuple[str, str]:
        return ("" if name in engine.shared_names else owner, name)

    def reads_at(names: set[str], owner: str) -> set[tuple[str, str]]:
        return {slot(owner, name) for name in names & fields}

    post = set(spec.fields)
    pre: set[str] = set()
    params = dict(last.move.params) if last and spec.kind == "transition" else {}
    if spec.kind in {"transition", "invariant", "response", "terminal"}:
        try:
            reads = diagnostic_reads(
                bound.expect, observation_values(engine, actor, steps, spec.kind)
            )
        except ValueError:
            reads = bound.expect.refs
        for name in reads - params.keys():
            if name in fields:
                post.add(name)
            elif name.startswith("pre_"):
                pre.add(name[4:])
            elif name.startswith("post_"):
                post.add(name[5:])
    if spec.rotation:
        post.add(spec.rotation.field)
    pending = reads_at(post, actor)
    context: set[tuple[str, str]] = set()
    when = {n if n in fields else n.removeprefix("pre_") for n in bound.when.refs}
    # State conditions observe the post-state. Edge conditions observe the pre-state.
    state_condition = spec.kind in {"invariant", "response", "terminal", "reachability"}
    if state_condition:
        context.update(reads_at(when, actor))

    for t in reversed(range(len(steps))):
        step = steps[t]
        i = positions.get(step.move.action)
        if i is None:
            continue
        action = engine.model.actions[i]
        root: Path = ("actions", i)
        guarded = False
        values = env(engine, step.before, step.move.actor) | dict(step.move.params)
        next_reads: set[tuple[str, str]] = set()
        next_context: set[tuple[str, str]] = set()
        replaced: set[tuple[str, str]] = set()
        assigned: set[str] = set()
        final = t == len(steps) - 1
        if step.allowed:
            for j, (effect, event) in enumerate(
                zip(action.effects, step.effects, strict=True)
            ):
                name = (
                    effect.set
                    if isinstance(effect, SetEffect)
                    else effect.add_contribution
                    if isinstance(effect, ContributionEffect)
                    else "reward"
                )
                assigned.add(name)
                key = slot(step.move.actor, name)
                if key not in pending | context:
                    continue
                guarded = True
                path: Path = (*root, "effects", j)
                tail = "add_reward" if isinstance(effect, RewardEffect) else "value"
                tails = ([tail] if event.fired else []) + ["if"]
                for suffix in tails:
                    place = (*path, suffix)
                    expr = engine.compiled.expressions[place]
                    if suffix == "if" and place not in engine.compiled.spans:
                        continue
                    if suffix == "if" and expr.op == "literal" and expr.value is True:
                        continue
                    result.sources[place] = None
                    if key in pending:
                        result.writers[place] = name
                        result.producer_steps.setdefault(place, set()).add(t)
                    target = next_reads if key in pending else next_context
                    target.update(
                        reads_at(set(diagnostic_reads(expr, values)), step.move.actor)
                    )
                if event.fired and isinstance(effect, SetEffect):
                    replaced.add(key)
        if (
            final
            and step.allowed
            and spec.kind in {"transition", "invariant", "response"}
        ):
            missing = {
                name
                for name in post & fields - assigned
                if name in engine.shared_names or actor == step.move.actor
            }
            if missing:
                site = (*root, "effects")
                result.omitted[site] = missing
                result.sources[site] = None
        direct_guard = final and spec.kind == "permission"
        if guarded or direct_guard or (final and step.allowed):
            place = (*root, "guard")
            if direct_guard or (guarded and place in engine.compiled.spans):
                result.sources[place] = None
            if step.guard is not None:
                read = reads_at(
                    set(diagnostic_reads(engine.compiled.expressions[place], values)),
                    step.move.actor,
                )
                if direct_guard:
                    next_reads.update(read)
                else:
                    next_context.update(read)
            if not final and guarded:
                result.preceding.add(t)
        pending.difference_update(replaced)
        context.difference_update(replaced)
        pending.update(next_reads)
        context.update(next_context)
        if final:
            pending.update(reads_at(pre, actor))
            if not state_condition:
                context.update(reads_at(when, actor))
    for owner, name in sorted(pending | context):
        result.sources[engine.initial_path(owner or actor, name)] = None
    return result

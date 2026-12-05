"""Infer exchange hypotheses from rules and verify them in a separate bounded search."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from time import monotonic
from typing import Literal, cast

from pydantic import Field

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.schema import Record, SemanticProperty
from rulebreak.engine import Engine, Step

from .board_types import BoardMove, Location
from .resource_causes import source_candidates
from .resource_linear import Relation, infer
from .semantic_types import (
    SearchExtent,
    SemanticBounds,
    SemanticRequest,
    SemanticWitness,
)
from .semantic_v2 import replay_semantic_witness, verify_semantic

Strategy = Literal["all", "leave_one", "majority", "family", "context", "exchange"]


class ResourceRelation(Record):
    weights: dict[str, int]
    preserving_actions: list[str]
    reached_preserving: list[str]
    support_paths: dict[str, list[BoardMove]]
    anchor_actions: list[str]
    other_actions: list[str]
    checked_actions: list[str]
    reached_other: list[str]


class ResourceWarning(Record):
    relation: int
    witness: SemanticWitness
    before: dict[str, int]
    after: dict[str, int]
    difference: int
    cause_candidates: list[Location]


class PendingResourceReplay(Record):
    """A reached deviation whose independent check did not fit in the remaining budget."""

    relation: int
    witness: SemanticWitness


class ResourceReport(Record):
    candidate_hash: str
    bounds: SemanticBounds
    relations: list[ResourceRelation]
    warnings: list[ResourceWarning]
    pending_replays: list[PendingResourceReplay] = Field(
        default_factory=list, exclude_if=lambda items: not items
    )
    limits: list[str]
    reason: str
    search_extent: SearchExtent | None = None
    states: int = 0
    transitions: int = 0
    replay_request: SemanticRequest | None = None


def _scope(
    relation: Relation, strategy: Strategy, families: list[tuple[str, ...]]
) -> tuple[str, ...]:
    if strategy in {"context", "exchange"}:
        return relation.scoped
    if strategy == "family":
        return tuple(
            k
            for k in relation.exceptions
            if any(
                k in group and len(set(group).intersection(relation.support)) >= 2
                for group in families
            )
        )
    return relation.exceptions


def _totals(
    compiled: Compiled, witness: SemanticWitness, fields: tuple[str, ...]
) -> tuple[dict[str, int], dict[str, int]]:
    model = compiled.model
    frame = witness.trace[-1]
    totals = []
    for views in (frame.before, frame.after):
        result = {}
        for field in fields:
            values = []
            for actor in sorted(views):
                view = views[actor]
                value = (
                    view.state[field]
                    if field in view.state
                    else view.reward
                    if field == "reward"
                    else view.contribution[field]
                )
                values.append(cast(int, value))
                if field in model.state and model.state[field].scope == "shared":
                    break
            result[field] = sum(values)
        totals.append(result)
    return totals[0], totals[1]


def analyze_resources(
    compiled: Compiled, bounds: SemanticBounds, *, strategy: Strategy = "exchange"
) -> ResourceReport:
    """Return rules-only hypotheses with two reached supporters and replayed deviations."""
    deadline = monotonic() + bounds.seconds

    def check_time() -> None:
        if monotonic() >= deadline:
            raise TimeoutError

    report = ResourceReport(
        candidate_hash=compiled.digest,
        bounds=bounds,
        relations=[],
        warnings=[],
        limits=[],
        reason="no_candidates",
    )
    try:
        relations, limits = infer(compiled, check_time, isolated=strategy == "exchange")
    except TimeoutError:
        report.reason = "timeout"
        report.search_extent = "partial"
        report.limits = ["timeout"]
        return report
    families: list[tuple[str, ...]] = []
    if strategy == "family":
        from .symmetry import symmetry_families

        families = symmetry_families(compiled)
    props: list[SemanticProperty] = []
    by_id = {}
    by_action: dict[str, list[int]] = defaultdict(list)
    kept: list[Relation] = []
    model = compiled.model
    used = {spec.id for spec in model.obligations}
    for rel in relations:
        if (
            strategy == "all"
            and rel.exceptions
            or strategy == "leave_one"
            and len(rel.exceptions) > 1
        ):
            continue
        index = len(kept)
        kept.append(rel)
        weights = dict(zip(rel.fields, rel.weights, strict=True))
        checked = []
        for action in _scope(rel, strategy, families):
            if len(props) >= 64:
                limits.add("property_limit")
                break
            name = f"resource_{index}_{len(props)}"
            suffix = 0
            stem = name
            while name in used:
                suffix += 1
                name = f"{stem}_{suffix}"
            used.add(name)
            props.append(
                SemanticProperty(
                    id=name,
                    kind="resource_conservation",
                    basis="inferred",
                    source="Assumed conservation across resource transfers. Supply, consumption and intentional exchange rates may differ.",
                    fields=list(rel.fields),
                    weights=weights,
                    action=action,
                )
            )
            by_id[name] = index
            checked.append(action)
        for action in (*rel.support, *rel.exceptions):
            by_action[action].append(index)
        report.relations.append(
            ResourceRelation(
                weights=weights,
                preserving_actions=list(rel.support),
                reached_preserving=[],
                support_paths={},
                anchor_actions=list(rel.anchor_actions),
                other_actions=list(rel.exceptions),
                checked_actions=checked,
                reached_other=[],
            )
        )
    report.limits = sorted(limits)
    if not kept:
        return report
    reached = [set[str]() for _ in kept]

    def observe(
        engine: Engine, step: Step, path: Callable[[], list[BoardMove]]
    ) -> None:
        action = step.move.action
        if not step.allowed or action not in by_action or step.before == step.after:
            return
        remaining = [i for i in by_action[action] if action not in reached[i]]
        if not remaining:
            return
        before = engine.snapshot(step.before, step.move.actor)
        after = engine.snapshot(step.after, step.move.actor)
        changed = {
            f for f in before["state"] if before["state"][f] != after["state"][f]
        }
        changed.update(
            f
            for f in before["contribution"]
            if before["contribution"][f] != after["contribution"][f]
        )
        if before["reward"] != after["reward"]:
            changed.add("reward")
        for i in remaining:
            if changed.intersection(kept[i].fields):
                reached[i].add(action)
                if action in kept[i].support:
                    report.relations[i].support_paths[action] = path()

    remaining_time = deadline - monotonic()
    if remaining_time <= 0:
        report.reason = "timeout"
        report.search_extent = "partial"
        return report
    request = SemanticRequest(
        mode="intent" if props else "rules",
        properties=props,
        bounds=bounds.model_copy(update={"seconds": remaining_time}),
    )
    result = verify_semantic(compiled, request, observe_transition=observe)
    report.search_extent = result.search_extent
    report.states, report.transitions, report.reason = (
        result.states,
        result.transitions,
        result.reason,
    )
    report.replay_request = (
        request.model_copy(update={"bounds": bounds}) if props else None
    )
    for i, summary in enumerate(report.relations):
        summary.reached_preserving = sorted(reached[i].intersection(kept[i].support))
        summary.reached_other = sorted(reached[i].intersection(kept[i].exceptions))
    cause_engine = None
    for witness in result.findings:
        if witness.property_id not in by_id or witness.certainty != "POTENTIAL_RISK":
            continue
        i = by_id[witness.property_id]
        if len(reached[i].intersection(kept[i].anchor_actions)) < 2:
            continue
        if monotonic() >= deadline:
            report.limits = sorted(set(report.limits) | {"replay_timeout"})
            report.pending_replays.append(
                PendingResourceReplay(relation=i, witness=witness)
            )
            continue
        if not replay_semantic_witness(compiled, request, witness):
            report.limits = sorted(set(report.limits) | {"replay_failed"})
            continue
        before, after = _totals(compiled, witness, kept[i].fields)
        w = report.relations[i].weights
        difference = sum(w[f] * (after[f] - before[f]) for f in w)
        if not difference or difference != cast(int, witness.actual) - cast(
            int, witness.expected
        ):
            raise ValueError("Resource totals disagree with replayed transition")
        if cause_engine is None:
            cause_engine = Engine(compiled)
        causes = source_candidates(
            cause_engine, witness, set(w), report.relations[i].reached_preserving
        )
        report.warnings.append(
            ResourceWarning(
                relation=i,
                witness=witness,
                before=before,
                after=after,
                difference=difference,
                cause_candidates=causes,
            )
        )
    return report

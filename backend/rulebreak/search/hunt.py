"""Keep independent best normal and alternative paths within each contribution class."""

from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from rulebreak.dsl.expressions import Expr, Scalar
from rulebreak.dsl.invariant_domains import alternative_domains, still_possible
from rulebreak.engine import Engine, Move, State

from .progress import ForcedEdge, ProgressFinding, forced_cycle


@dataclass(frozen=True, slots=True)
class Bounds:
    depth: int = 8
    max_states: int = 50000
    timeout_s: float = 10.0

    def __post_init__(self) -> None:
        if type(self.depth) is not int or not 0 <= self.depth <= 16:
            raise ValueError("depth must be in 0..16")
        if type(self.max_states) is not int or not 1 <= self.max_states <= 200000:
            raise ValueError("max_states must be in 1..200000")
        if (
            isinstance(self.timeout_s, bool)
            or not math.isfinite(self.timeout_s)
            or not 0 < self.timeout_s <= 60
        ):
            raise ValueError("timeout_s must be positive and at most 60 seconds")


@dataclass(frozen=True, slots=True)
class Signature:
    initial_revision: str
    actor: str
    schedule: tuple[str, ...]
    contributions: tuple[tuple[int, ...], ...]
    shared: tuple[Scalar, ...]
    context: tuple[tuple[Scalar, ...], ...]


def signature(
    engine: Engine, state: State, moves: tuple[Move, ...], actor: str
) -> Signature | None:
    """Compare one beneficiary at an eligible endpoint, holding actor ledgers fixed."""
    if not engine.endpoint(state, actor):
        return None
    schedule = tuple(m.actor for m in moves)
    if not schedule:
        schedule = (actor,)
    elif len(set(schedule)) == 1:
        schedule = schedule[:1]
    context = tuple(
        tuple(snap["state"][name] for name in engine.model.context)
        for snap in (engine.snapshot(state, a) for a in engine.actors)
    )
    return Signature(
        engine.compiled.digest,
        actor,
        schedule,
        state.contributions,
        state.shared,
        context,
    )


@dataclass(frozen=True, slots=True)
class Witness:
    moves: tuple[Move, ...]
    reward: int


@dataclass(frozen=True, slots=True)
class Pair:
    signature: Signature
    normal: tuple[Move, ...]
    alternative: tuple[Move, ...]
    normal_reward: int
    alternative_reward: int

    @property
    def actor(self) -> str:
        return self.signature.actor

    @property
    def gap(self) -> int:
        return self.alternative_reward - self.normal_reward

    @property
    def ratio(self) -> float:
        return self.gap / max(1, abs(self.normal_reward))


@dataclass(frozen=True)
class Hunt:
    revision_hash: str
    bounds: Bounds
    status: Literal["COMPLETE", "PARTIAL"]
    cutoff: str | None
    visited: int
    depth_reached: int
    comparable: int
    missing_baseline: int
    pairs: tuple[Pair, ...]
    violations: dict[str, tuple[Move, ...]]
    baselines: dict[Signature, Witness] = field(repr=False)
    progress_findings: tuple[ProgressFinding, ...] = ()
    shortest_violations: dict[str, tuple[Move, ...]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Node:
    state: State
    moves: tuple[Move, ...]
    normal_only: bool
    policy_prefix: tuple[str, ...] | None
    schedule: tuple[str, ...]

    def key(
        self, compare_rewards: bool
    ) -> State | tuple[State, bool, tuple[str, ...] | None, tuple[str, ...]]:
        if not compare_rewards:
            return self.state
        return self.state, self.normal_only, self.policy_prefix, self.schedule


def _may_be_true(predicate: Expr) -> bool:
    """A variable or undefined predicate still requires evaluation during the hunt."""
    try:
        return bool(predicate.refs) or bool(predicate.evaluate({}))
    except ValueError:
        return True


class Exploration:
    def __init__(
        self, engine: Engine, bounds: Bounds, cancelled: Callable[[], bool] | None
    ) -> None:
        self.engine, self.bounds, self.cancelled = engine, bounds, cancelled
        self.deadline = time.monotonic() + bounds.timeout_s
        self.normal_actions = frozenset(engine.model.normal_actions)
        self.paths = {tuple(p) for p in engine.model.normal_paths}
        self.prefixes = {p[:i] for p in self.paths for i in range(len(p) + 1)}
        root = Node(engine.initial, (), True, () if self.paths else None, ())
        self.queue = deque([root])
        self.compare_rewards = _may_be_true(engine.compiled.expressions[("endpoint",)])
        self.seen = {root.key(self.compare_rewards)}
        self.normal: dict[Signature, Witness] = {}
        self.other: dict[Signature, Witness] = {}
        self.violations: dict[str, tuple[Move, ...]] = {}
        self.specific_violations: dict[str, tuple[Move, ...]] = {}
        self.domains = {
            f"{actor}.invariants.{i}": domains
            for i in range(len(engine.model.invariants))
            if (
                domains := alternative_domains(
                    engine.compiled.expressions[("invariants", i)]
                )
            )
            for actor in engine.actors
        }
        self.check_progress = bool(engine.model.outcomes) or _may_be_true(
            engine.compiled.expressions[("terminal",)]
        )
        self.forced: dict[State, ForcedEdge] = {}
        self.progress: dict[str, ProgressFinding] = {}
        self.depth = 0
        self.cutoff: str | None = None

    def observe(self, node: Node) -> None:
        self.depth = max(self.depth, len(node.moves))
        for rule, observed in self.engine.invariant_failures(node.state):
            domains = self.domains.get(rule)
            if rule not in self.violations:
                self.violations[rule] = node.moves
                if domains:
                    self.domains[rule] = still_possible(
                        domains, observed, self.engine.model
                    )
            elif domains and any(
                observed[k] not in values for k, values in domains.items()
            ):
                self.specific_violations[rule] = node.moves
                del self.domains[rule]
        if not self.compare_rewards:
            return
        normal = node.normal_only or node.policy_prefix in self.paths
        target = self.normal if normal else self.other
        for actor in self.engine.actors:
            key = signature(self.engine, node.state, node.moves, actor)
            if key is None:
                continue
            reward = node.state.rewards[self.engine.actors.index(actor)]
            # FIFO order and sorted moves already give the shortest, then lexical tie.
            if key not in target or reward > target[key].reward:
                target[key] = Witness(node.moves, reward)

    def interrupted(self) -> bool:
        if self.cancelled and self.cancelled():
            self.cutoff = "CANCELLED"
        elif time.monotonic() >= self.deadline:
            self.cutoff = "TIMEOUT"
        return self.cutoff is not None

    def expand(self, node: Node) -> None:
        first: ForcedEdge | None = None
        branching = False
        accepted = False
        for move in self.engine.moves:
            if self.interrupted():
                return
            step = self.engine.step(node.state, move)
            if not step.allowed:
                if step.reason == "EVALUATION_ERROR":
                    self.cutoff = "PREDICATE_ERROR"
                    return
                continue
            accepted = True
            if self.check_progress and not branching:
                if first is None:
                    first = ForcedEdge(step.after, move, node.moves)
                elif first.after != step.after:
                    branching = True
            prefix = (
                None
                if node.policy_prefix is None
                else (*node.policy_prefix, move.action)
            )
            if prefix not in self.prefixes:
                prefix = None
            schedule = (
                (*node.schedule, move.actor) if len(self.engine.actors) > 1 else ()
            )
            child = Node(
                step.after,
                (*node.moves, move),
                node.normal_only and move.action in self.normal_actions,
                prefix,
                schedule,
            )
            key = child.key(self.compare_rewards)
            if key in self.seen:
                continue
            if len(self.seen) >= self.bounds.max_states:
                self.cutoff = "STATE_LIMIT"
                return
            self.seen.add(key)
            self.queue.append(child)

        if first is not None and not branching:
            self.forced.setdefault(node.state, first)
        if (
            self.check_progress
            and not accepted
            and "deadlock" not in self.progress
            # Some actors may have no declared moves. Check every actor view.
            and not all(self.engine.terminal(node.state, a) for a in self.engine.actors)
        ):
            self.progress["deadlock"] = ProgressFinding(
                "deadlock", "terminal", node.moves, ("terminal",)
            )

    def run(self) -> Hunt:
        while self.queue and not self.interrupted():
            node = self.queue.popleft()
            try:
                self.observe(node)
                if len(node.moves) < self.bounds.depth:
                    self.expand(node)
            except ValueError:
                self.cutoff = "PREDICATE_ERROR"
                break
        if self.forced and not self.interrupted():
            cycle = forced_cycle(self.forced, self.bounds.depth, self.interrupted)
            if cycle:
                self.progress["closed_cycle"] = cycle
        comparable = self.normal.keys() & self.other.keys()
        pairs = []
        for key in comparable:
            normal, alt = self.normal[key], self.other[key]
            if alt.reward > normal.reward:
                pairs.append(
                    Pair(key, normal.moves, alt.moves, normal.reward, alt.reward)
                )
        pairs.sort(
            key=lambda p: (
                -p.gap,
                max(1, abs(p.normal_reward)),
                len(p.alternative),
                len(p.normal),
                p.alternative,
                p.normal,
                p.actor,
            )
        )
        return Hunt(
            self.engine.compiled.digest,
            self.bounds,
            "PARTIAL" if self.cutoff else "COMPLETE",
            self.cutoff,
            len(self.seen),
            self.depth,
            len(comparable),
            len(self.other.keys() - self.normal.keys()),
            tuple(pairs),
            self.violations | self.specific_violations,
            self.normal,
            tuple(self.progress.values()),
            self.violations,
        )


def run_hunt(
    engine: Engine,
    bounds: Bounds = Bounds(),
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Hunt:
    """Enumerate reachable equivalence classes, retaining evidence and cutoff reason."""
    return Exploration(engine, bounds, cancelled).run()

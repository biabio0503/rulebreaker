"""Reduce witnesses inside the original comparison class and reconcile earned reward."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from rulebreak.dsl.schema import RewardEffect
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, Trace
from rulebreak.search import Bounds, Hunt, Pair, run_hunt, signature

Moves = tuple[Move, ...]
_DEFAULT_BOUNDS = Bounds()


@dataclass(frozen=True, slots=True)
class BlameEntry:
    """Observed credits to the selected actor, grouped by the rule that issued them."""

    rule_id: str
    path: Path
    line: int
    normal_reward: int
    alternative_reward: int
    delta: int


@dataclass(frozen=True, slots=True)
class Replay:
    """Original and reduced witnesses against the same immutable rule revision."""

    original_normal: Trace
    original_alternative: Trace
    minimal_normal: Trace
    minimal_alternative: Trace
    blame: tuple[BlameEntry, ...]
    minimal_blame: tuple[BlameEntry, ...]
    one_minimal: bool
    status: Literal["COMPLETE", "INCONCLUSIVE"]
    detail: str


def _credits(trace: Trace, actor: str) -> Counter[str]:
    totals: Counter[str] = Counter()
    for step in trace.steps:
        if step.move.actor == actor:
            for event in step.effects:
                totals[event.rule_id] += event.reward_delta
    return totals


def _blame(
    engine: Engine, actor: str, normal: Trace, alternative: Trace
) -> tuple[BlameEntry, ...]:
    left, right = _credits(normal, actor), _credits(alternative, actor)
    observed = left.keys() | right.keys()
    entries = []
    for i, action in enumerate(engine.model.actions):
        for j, effect in enumerate(action.effects):
            name = f"{action.id}.effects.{j}"
            if not isinstance(effect, RewardEffect) or name not in observed:
                continue
            path: Path = ("actions", i, "effects", j)
            entries.append(
                BlameEntry(
                    name,
                    path,
                    engine.compiled.spans[path][0],
                    left[name],
                    right[name],
                    right[name] - left[name],
                )
            )
    return tuple(entries)


class _Predicate:
    def __init__(self, engine: Engine, pair: Pair, bounds: Bounds):
        self.engine, self.pair, self.bounds = engine, pair, bounds
        self.normal_actions = frozenset(engine.model.normal_actions)
        self.explicit = {tuple(p) for p in engine.model.normal_paths}

    def check(self, path: Moves, normal: bool) -> Trace | None:
        if len(path) > self.bounds.depth or (
            path and path[-1].actor != self.pair.actor
        ):
            return None
        names = tuple(m.action for m in path)
        if (
            all(n in self.normal_actions for n in names) or names in self.explicit
        ) != normal:
            return None
        trace = self.engine.replay(path)
        if not all(s.allowed for s in trace.steps):
            return None
        if (
            signature(self.engine, trace.final, path, self.pair.actor)
            != self.pair.signature
        ):
            return None
        reward = self.engine.snapshot(trace.final, self.pair.actor)["reward"]
        if (normal and reward == self.pair.normal_reward) or (
            not normal and reward > self.pair.normal_reward
        ):
            return trace
        return None


def _reduce(path: Moves, accepted: Callable[[Moves], Trace | None]) -> Moves:
    # Removing a block can preserve legality where removing just its join or leave fails.
    # The depth cap is 16, so trying longer contiguous blocks first is inexpensive.
    width = len(path)
    while width:
        for start in range(len(path) - width + 1):
            candidate = path[:start] + path[start + width :]
            if accepted(candidate) is not None:
                path = candidate
                width = len(path)
                break
        else:
            width -= 1
    return path


def replay_pair(
    engine: Engine,
    pair: Pair,
    bounds: Bounds = _DEFAULT_BOUNDS,
    baseline_hunt: Hunt | None = None,
) -> Replay:
    """Replay an observed pair and certify 1-minimality only against a complete baseline.

    The reducer keeps the original signature, endpoint, highest normal reward and a
    positive gap. The remaining gap may be smaller than the one in the original.
    """
    if pair.signature.initial_revision != engine.compiled.digest:
        raise ValueError("Pair belongs to a different rule revision.")
    if baseline_hunt and (
        baseline_hunt.revision_hash != engine.compiled.digest
        or baseline_hunt.bounds != bounds
    ):
        raise ValueError("Baseline run must match this revision and these bounds.")
    predicate = _Predicate(engine, pair, bounds)
    left = predicate.check(pair.normal, True)
    right = predicate.check(pair.alternative, False)
    if (
        left is None
        or right is None
        or engine.snapshot(right.final, pair.actor)["reward"] != pair.alternative_reward
    ):
        raise ValueError(
            "Stored paths, rewards or contribution signature do not match replay."
        )
    original = _blame(engine, pair.actor, left, right)
    baseline = baseline_hunt or run_hunt(engine, bounds)
    if baseline.status != "COMPLETE":
        return Replay(
            left,
            right,
            left,
            right,
            original,
            original,
            False,
            "INCONCLUSIVE",
            f"Normal maximum is unconfirmed ({baseline.cutoff}).",
        )
    witness = baseline.baselines.get(pair.signature)
    if witness is None or witness.reward != pair.normal_reward:
        raise ValueError(
            "Pair reward does not match the highest normal reward in this scope."
        )
    short_left = _reduce(pair.normal, lambda p: predicate.check(p, True))
    short_right = _reduce(pair.alternative, lambda p: predicate.check(p, False))
    # Re-run each single deletion on the final paths as a separate certificate check.
    minimal = all(
        predicate.check(path[:i] + path[i + 1 :], normal) is None
        for path, normal in ((short_left, True), (short_right, False))
        for i in range(len(path))
    )
    reduced_left, reduced_right = engine.replay(short_left), engine.replay(short_right)
    return Replay(
        left,
        right,
        reduced_left,
        reduced_right,
        original,
        _blame(engine, pair.actor, reduced_left, reduced_right),
        minimal,
        "COMPLETE" if minimal else "INCONCLUSIVE",
        "Every single deletion checked in the original comparison class."
        if minimal
        else "A further deletion preserved the witness.",
    )

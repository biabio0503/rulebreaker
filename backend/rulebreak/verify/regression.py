"""Verify fixed expectations, recorded counterexamples, and all reachable scoped states."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from rulebreak.dsl.compiler import Compiled
from rulebreak.engine import Engine
from rulebreak.search import Bounds, Hunt, Pair, run_hunt, signature

if TYPE_CHECKING:
    from rulebreak.patch.scenarios import GoldenCase, GoldenResult


@dataclass(frozen=True)
class OldPairResult:
    index: int
    blocked: bool
    gap: int | None
    reason: str


@dataclass(frozen=True)
class Verification:
    verdict: Literal["PASS", "FAIL", "INCONCLUSIVE"]
    candidate_hash: str
    bounds: Bounds
    reasons: tuple[str, ...]
    goldens: tuple[GoldenResult, ...]
    old_pairs: tuple[OldPairResult, ...]
    fresh: Hunt | None


def _replay(engine: Engine, pair: Pair, index: int) -> OldPairResult:
    normal = engine.replay(pair.normal)
    alt = engine.replay(pair.alternative)
    if not all(step.allowed for step in normal.steps):
        return OldPairResult(index, False, None, "NORMAL_PATH_REJECTED")
    if not all(step.allowed for step in alt.steps):
        return OldPairResult(index, True, None, "ALTERNATIVE_BLOCKED")
    first = signature(engine, normal.final, pair.normal, pair.actor)
    second = signature(engine, alt.final, pair.alternative, pair.actor)
    if first is None or second is None or first != second:
        return OldPairResult(index, False, None, "NO_LONGER_COMPARABLE")
    delta = (
        engine.snapshot(alt.final, pair.actor)["reward"]
        - engine.snapshot(normal.final, pair.actor)["reward"]
    )
    return OldPairResult(
        index, False, max(0, delta), "GAP_REMAINS" if delta > 0 else "GAP_ELIMINATED"
    )


def _same_policy(base: Compiled, candidate: Compiled) -> bool:
    a, b = base.model, candidate.model
    # Repair edits may introduce private flags. The definition of fair comparison and
    # all original field domains, protections and action signatures remain fixed.
    return (
        a.actors == b.actors
        and a.reward == b.reward
        and a.contribution == b.contribution
        and a.context == b.context
        and a.normal_actions == b.normal_actions
        and a.normal_paths == b.normal_paths
        and all(b.state.get(k) == v for k, v in a.state.items())
        and [(x.id, x.params, x.actors) for x in a.actions]
        == [(x.id, x.params, x.actors) for x in b.actions]
        and len(a.invariants) == len(b.invariants)
        and all(
            base.expressions[path].key == candidate.expressions[path].key
            for path in [
                ("endpoint",),
                ("terminal",),
                *(("invariants", i) for i in range(len(a.invariants))),
            ]
        )
    )


def verify(
    base: Compiled,
    candidate: Compiled,
    baseline: Hunt,
    cases: tuple[GoldenCase, ...],
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Verification:
    """A PASS applies only to this candidate, fixed examples and these exact bounds."""
    from rulebreak.patch.scenarios import evaluate_goldens

    bounds = baseline.bounds

    def insufficient(reason: str) -> Verification:
        return Verification(
            "INCONCLUSIVE", candidate.digest, bounds, (reason,), (), (), None
        )

    if baseline.revision_hash != base.digest or not _same_policy(base, candidate):
        return insufficient("POLICY_OR_REVISION_MISMATCH")
    if baseline.status != "COMPLETE":
        return insufficient("INCOMPLETE_BASELINE")
    if not cases or len({g.id for g in cases}) != len(cases):
        return insufficient("MISSING_OR_DUPLICATE_GOLDENS")
    engine = Engine(candidate)
    evaluated: list[GoldenResult] = []
    for case in cases:
        if cancelled and cancelled():
            return insufficient("CANCELLED")
        evaluated.extend(evaluate_goldens(engine, (case,)))
    prior = []
    for i, pair in enumerate(baseline.pairs):
        if cancelled and cancelled():
            return insufficient("CANCELLED")
        if pair.signature.initial_revision != base.digest:
            return insufficient("STALE_WITNESS")
        try:
            prior.append(_replay(engine, pair, i))
        except ValueError:
            prior.append(OldPairResult(i, False, None, "PREDICATE_ERROR"))
    fresh = run_hunt(engine, bounds, cancelled=cancelled)
    failures = []
    if any(not r.passed for r in evaluated):
        failures.append("GOLDEN_MISMATCH")
    if any(r.reason in {"GAP_REMAINS", "NORMAL_PATH_REJECTED"} for r in prior):
        failures.append("PREVIOUS_WITNESS_FAILED")
    if fresh.pairs:
        failures.append("FRESH_GAP")
    if fresh.violations:
        failures.append("INVARIANT_VIOLATION")
    unknown = []
    if fresh.progress_findings:
        unknown.append("TERMINATION_REQUIRES_REVIEW")
    if fresh.status != "COMPLETE":
        unknown.append(fresh.cutoff or "INCOMPLETE_SEARCH")
    if not fresh.comparable or not baseline.comparable or fresh.missing_baseline:
        unknown.append("INSUFFICIENT_BASELINE_COVERAGE")
    if any(r.reason in {"NO_LONGER_COMPARABLE", "PREDICATE_ERROR"} for r in prior):
        unknown.append("OLD_WITNESS_INCOMPARABLE")
    verdict: Literal["PASS", "FAIL", "INCONCLUSIVE"]
    if fresh.status != "COMPLETE":
        verdict = "INCONCLUSIVE"
    elif failures:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE" if unknown else "PASS"
    return Verification(
        verdict,
        candidate.digest,
        bounds,
        tuple(failures + unknown) or ("COMPLETE_WITHIN_BOUNDS",),
        tuple(evaluated),
        tuple(prior),
        fresh,
    )

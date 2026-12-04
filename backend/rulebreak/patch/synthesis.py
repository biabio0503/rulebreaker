"""Score finite allowlisted candidates with protected traces and fresh bounded search."""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from rulebreak.dsl.compiler import Compiled, CompileError, compile_model
from rulebreak.engine import Engine
from rulebreak.search import Hunt, Pair, run_hunt, signature

from .invariants import new_violations
from .mutations import Choice, materialize, mutation_groups, plans
from .scenarios import GoldenCase, GoldenResult, evaluate_goldens


@dataclass(frozen=True)
class Candidate:
    sha256: str
    source: str
    edits: Choice
    edit_cost: int
    residual_gap: int | None
    failed_goldens: int
    reward_loss: int
    search_status: str
    cutoff: str | None
    eligible: bool
    golden_results: tuple[GoldenResult, ...]
    violations: tuple[str, ...]
    new_violations: tuple[str, ...]
    old_witnesses_blocked: int | None
    new_pairs: int
    comparable: int


@dataclass(frozen=True)
class Rejected:
    edits: Choice
    reason: str


@dataclass(frozen=True)
class Synthesis:
    status: Literal["COMPLETE", "PARTIAL", "INCONCLUSIVE"]
    cutoff: str | None
    candidates: tuple[Candidate, ...]
    frontier: tuple[str, ...]
    rejected: tuple[Rejected, ...] = ()


def nondominated(candidates: tuple[Candidate, ...]) -> tuple[str, ...]:
    """Return every eligible nondominated AST, including distinct ASTs tied on metrics."""
    costs = {
        row.sha256: (
            row.residual_gap,
            (row.failed_goldens, row.reward_loss),
            row.edit_cost,
        )
        for row in candidates
        if row.eligible and row.residual_gap is not None
    }
    return tuple(
        sorted(
            key
            for key, point in costs.items()
            if not any(
                other[0] <= point[0]
                and other[1] <= point[1]
                and other[2] <= point[2]
                and other != point
                for other in costs.values()
            )
        )
    )


def _blocked(engine: Engine, pair: Pair) -> bool:
    left, right = (engine.replay(path) for path in (pair.normal, pair.alternative))
    if not all(step.allowed for step in left.steps):
        # Breaking a normal baseline is not credit for repairing its alternative.
        return False
    if not all(step.allowed for step in right.steps):
        return True
    normal_key = signature(engine, left.final, pair.normal, pair.actor)
    alt_key = signature(engine, right.final, pair.alternative, pair.actor)
    return (
        normal_key is not None
        and normal_key == alt_key
        and (
            engine.snapshot(right.final, pair.actor)["reward"]
            <= engine.snapshot(left.final, pair.actor)["reward"]
        )
    )


def _evaluate(
    source: str,
    policy: Compiled,
    edits: Choice,
    base_engine: Engine,
    baseline: Hunt,
    cases: tuple[GoldenCase, ...],
    expired: Callable[[], bool],
) -> Candidate:
    engine = Engine(policy)
    goldens: list[GoldenResult] = []
    for case in cases:
        if expired():
            raise TimeoutError
        goldens.extend(evaluate_goldens(engine, (case,)))
    search = run_hunt(engine, baseline.bounds, cancelled=expired)
    cutoff = "TIMEOUT" if search.cutoff == "CANCELLED" else search.cutoff
    complete = search.status == "COMPLETE"
    gap = (
        max((pair.gap for pair in search.pairs), default=0)
        if complete and search.comparable
        else None
    )
    extra, invariant_cutoff = (
        new_violations(base_engine, engine, baseline, search, expired)
        if complete
        else (set(), None)
    )
    if invariant_cutoff:
        complete = False
        cutoff = invariant_cutoff
        gap = None
    blocked = 0
    for pair in baseline.pairs if complete else ():
        if expired():
            raise TimeoutError
        blocked += _blocked(engine, pair)
    old_paths = {(p.actor, p.normal, p.alternative) for p in baseline.pairs}
    return Candidate(
        policy.digest,
        source,
        edits,
        sum(e.cost for e in edits),
        gap,
        sum(not g.passed for g in goldens),
        sum(g.reward_loss for g in goldens),
        "COMPLETE" if complete else "PARTIAL",
        cutoff,
        gap is not None and not extra,
        tuple(goldens),
        tuple(sorted(search.violations)),
        tuple(sorted(extra)),
        blocked if complete else None,
        sum((p.actor, p.normal, p.alternative) not in old_paths for p in search.pairs),
        search.comparable,
    )


def _validate_cases(engine: Engine, cases: tuple[GoldenCase, ...]) -> None:
    identifiers = {case.id for case in cases}
    if "" in identifiers or len(identifiers) != len(cases):
        raise ValueError("Provide unique, nonempty golden scenario identifiers.")
    actions = {a.id for a in engine.model.actions}
    for case in cases:
        if case.actor not in engine.actors or any(
            m.actor not in engine.actors or m.action not in actions for m in case.moves
        ):
            raise ValueError(
                f"Golden {case.id} references an undeclared actor or action."
            )
        if len(case.moves) != len(case.allowed) or any(
            type(a) is not bool for a in case.allowed
        ):
            raise ValueError(
                f"Golden {case.id} requires one boolean decision per step."
            )
        if (
            type(case.reward) is not int
            or set(dict(case.contribution)) != set(engine.contribution_names)
            or any(
                type(amount) is not int or amount < 0 for _, amount in case.contribution
            )
        ):
            raise ValueError(
                f"Golden {case.id} requires integer reward and the complete contribution vector."
            )
        if any(k not in engine.model.state for k, _ in case.state):
            raise ValueError(f"Golden {case.id} references an undeclared state field.")


def synthesize(
    base: Compiled,
    baseline: Hunt,
    cases: tuple[GoldenCase, ...],
    *,
    max_candidates: int = 200,
    edit_budget: int = 4,
    timeout_s: float = 30,
) -> Synthesis:
    """Evaluate an edit-budgeted grammar; a global cutoff withholds frontier certification."""
    if type(max_candidates) is not int or not 1 <= max_candidates <= 500:
        raise ValueError("Use 1..500 candidates.")
    if type(edit_budget) is not int or not 1 <= edit_budget <= 32:
        raise ValueError("Use an edit budget of 1..32.")
    if (
        isinstance(timeout_s, bool)
        or not math.isfinite(timeout_s)
        or not 0 < timeout_s <= 120
    ):
        raise ValueError("Use a patch time budget above zero and at most 120 seconds.")
    if baseline.revision_hash != base.digest:
        raise ValueError("Baseline search belongs to another revision.")
    if baseline.status != "COMPLETE":
        return Synthesis("PARTIAL", baseline.cutoff or "BASELINE_PARTIAL", (), ())
    if not baseline.comparable or not cases:
        return Synthesis(
            "INCONCLUSIVE",
            "NO_COMPARISON" if not baseline.comparable else "NO_GOLDENS",
            (),
            (),
        )
    deadline = time.monotonic() + timeout_s

    def expired() -> bool:
        return time.monotonic() >= deadline

    source_tree = base.model.model_dump(
        by_alias=True, exclude_unset=True, exclude_none=True
    )
    candidates: list[Candidate] = []
    rejected: list[Rejected] = []
    seen = {base.digest}
    global_cutoff = None
    engine = Engine(base)
    _validate_cases(engine, cases)
    try:
        for plan in plans(mutation_groups(base, expired), edit_budget, expired):
            source, edits = materialize(source_tree, plan)
            try:
                compiled = compile_model(source)
            except CompileError as exc:
                if len(candidates) + len(rejected) >= max_candidates:
                    global_cutoff = "CANDIDATE_LIMIT"
                    break
                rejected.append(Rejected(edits, exc.message))
                continue
            if compiled.digest in seen:
                continue
            if len(candidates) + len(rejected) >= max_candidates:
                global_cutoff = "CANDIDATE_LIMIT"
                break
            seen.add(compiled.digest)
            candidate = _evaluate(
                source, compiled, edits, engine, baseline, cases, expired
            )
            candidates.append(candidate)
            if candidate.search_status != "COMPLETE":
                global_cutoff = candidate.cutoff or "SEARCH_PARTIAL"
        if expired():
            global_cutoff = "TIMEOUT"
    except TimeoutError:
        global_cutoff = "TIMEOUT"
    all_rows = tuple(candidates)
    if global_cutoff:
        return Synthesis("PARTIAL", global_cutoff, all_rows, (), tuple(rejected))
    frontier = nondominated(all_rows)
    if expired():
        return Synthesis("PARTIAL", "TIMEOUT", all_rows, (), tuple(rejected))
    return Synthesis("COMPLETE", None, all_rows, frontier, tuple(rejected))

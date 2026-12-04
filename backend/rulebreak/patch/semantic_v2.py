"""Counterexample-guided repair with rechecking and protected-behavior validation."""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from itertools import combinations
from time import monotonic

from rulebreak.dsl.compiler import Compiled, CompileError, compile_model
from rulebreak.dsl.expressions import Scalar
from rulebreak.engine import Engine
from rulebreak.verify.semantic_types import (
    ReferencePolicy,
    SemanticRequest,
    SemanticResult,
)
from rulebreak.verify.semantic_v2 import verify_semantic

from .compared import ComparedPatch
from .mutations import Edit, materialize
from .scenarios import GoldenCase, GoldenResult, evaluate_goldens
from .semantic_alignment import preservation_request, reference_targets, required_setup
from .semantic_edits import quota_plan, semantic_edits
from .semantic_preservation import check_preservation


@dataclass(frozen=True)
class SemanticProposal(ComparedPatch):
    original_steps: int
    contract_steps: int
    counterfactual_steps: int
    protected_scenarios: tuple[GoldenResult, ...]


@dataclass(frozen=True)
class RepairDifference:
    first_digest: str
    second_digest: str
    actor: str
    property_id: str
    first_value: Scalar
    second_value: Scalar
    moves: list[dict[str, str | dict[str, Scalar]]]


@dataclass(frozen=True)
class SemanticRepairResult:
    status: str
    attempted: int = 0
    candidates: tuple[SemanticProposal, ...] = ()
    rejections: dict[str, int] = field(default_factory=dict)
    ambiguity: RepairDifference | None = None


def repair_semantic(
    base: Compiled,
    request: SemanticRequest,
    *,
    reference: Compiled | None = None,
    goldens: tuple[GoldenCase, ...] = (),
) -> SemanticRepairResult:
    """Rank small executable edits; return only exhaustively rechecked candidates."""
    if (request.mode == "reference") != (reference is not None):
        return SemanticRepairResult("INPUT_MISMATCH")
    deadline = monotonic() + min(55.0, request.bounds.seconds * 5)

    def expired() -> bool:
        return monotonic() >= deadline

    baseline = verify_semantic(base, request, reference=reference, cancelled=expired)
    if baseline.status != "CONFIRMED" or not baseline.witness:
        return SemanticRepairResult(
            "NO_WITNESS" if baseline.status == "PROVEN" else baseline.status
        )
    tree = base.model.model_dump(by_alias=True, exclude_none=True)
    reference_tree = (
        reference_targets(base, reference, request.alignment) if reference else None
    )
    protected = preservation_request(request) if reference else request
    if reference_tree:
        required_setup(tree, reference_tree, protected.reference_policy)
    queue: deque[tuple[Compiled, tuple[Edit, ...], str]] = deque([(base, (), "")])
    seen = {base.digest}
    inspected = 0
    incomplete = False
    original = Engine(base)
    rejections: Counter[str] = Counter()

    def rejected(reason: str) -> None:
        rejections[reason] += 1

    def result(status: str, *candidates: SemanticProposal) -> SemanticRepairResult:
        return SemanticRepairResult(status, inspected, candidates, dict(rejections))

    def checked(
        model: Compiled, plan: tuple[Edit, ...], source: str
    ) -> SemanticProposal | None:
        fixed = Engine(model)
        # Always check the executable model's own assertions as well as external evidence.
        structural = verify_semantic(
            model,
            SemanticRequest(mode="rules", bounds=request.bounds),
            cancelled=expired,
        )
        if (
            structural.reason
            not in {
                "reachable_state_space_exhausted",
                "no_explicit_safety_or_progress_obligation",
            }
            or structural.status == "CONFIRMED"
        ):
            rejected("structural_recheck_failed")
            return None
        protected_scenarios = evaluate_goldens(fixed, goldens)
        if not all(case.passed for case in protected_scenarios):
            rejected("protected_scenario_failed")
            return None
        try:
            preservation = check_preservation(
                original, fixed, protected, expired, rejected
            )
        except ValueError:
            rejected("invalid_protection_observation")
            return None
        if not preservation:
            return None
        if (
            not preservation.steps
            and not preservation.counterfactual_steps
            and not preservation.contract_steps
            and not goldens
            and not reference
        ):
            rejected("no_protected_transition")
            return None
        covered_actions = set(
            preservation.original_actions | preservation.contract_actions
        )
        for golden in goldens:
            covered_actions.update(
                m.action
                for m, allowed in zip(golden.moves, golden.allowed, strict=True)
                if allowed
            )
        changed_actions = {
            fixed.model.actions[int(edit.path[1])].id
            for edit in plan
            if edit.path[0] == "actions"
        }
        supported = bool(
            reference
            or (
                (
                    preservation.original_steps
                    or preservation.contract_steps
                    or preservation.counterfactual_steps
                    or any(g.moves and any(g.allowed) for g in goldens)
                )
                and changed_actions <= covered_actions
            )
        )
        return SemanticProposal(
            model.digest,
            source,
            plan,
            preservation.progress,
            preservation.steps,
            preservation.states,
            "PROVEN" if supported else "NEEDS_PROTECTION_EVIDENCE",
            "reachable_graph_and_protected_decisions"
            if supported
            else "no_shared_progressing_prefix",
            preservation.original_steps,
            preservation.contract_steps,
            preservation.counterfactual_steps,
            protected_scenarios,
        )

    def alternatives(
        model: Compiled, outcome: SemanticResult
    ) -> Iterator[tuple[Edit, ...]]:
        witnesses = (
            [outcome.witness] if reference and outcome.witness else outcome.findings
        )
        for witness in witnesses:
            if witness.certainty != "CONFIRMED":
                continue
            if witness.condition and witness.kind == "action_limit":
                quota = quota_plan(Engine(model), witness.condition)
                if quota:
                    yield quota
            for edit in semantic_edits(model, request, witness, reference_tree):
                yield (edit,)

    selected: tuple[Compiled, SemanticProposal] | None = None
    provisional: SemanticProposal | None = None
    compare_alternatives = SemanticRequest(
        mode="reference",
        bounds=request.bounds,
        reference_policy=ReferencePolicy(required=["*"]),
    )

    def consider(
        model: Compiled, patch: SemanticProposal
    ) -> SemanticRepairResult | None:
        nonlocal selected
        if request.mode != "rules":
            return result("CANDIDATES", patch)
        if selected is None or len(patch.edits) < len(selected[1].edits):
            selected = model, patch
            return None
        first_model, first = selected
        if first.digest == patch.digest or len(first.edits) != len(patch.edits):
            return None
        comparison = verify_semantic(
            model, compare_alternatives, reference=first_model, cancelled=expired
        )
        if comparison.status == "CONFIRMED" and comparison.witness:
            witness = comparison.witness
            difference = RepairDifference(
                first.digest,
                patch.digest,
                witness.actor,
                witness.property_id,
                witness.expected,
                witness.actual,
                [
                    {"actor": m.actor, "action": m.action, "params": m.params}
                    for m in witness.moves
                ],
            )
            # Neither satisfying behavior is privileged by the supplied rules.
            alternatives = result(
                "NEEDS_DESIGN_DECISION",
                *(
                    replace(
                        p,
                        verification="NEEDS_DESIGN_DECISION",
                        reason="distinct_compliant_outcomes",
                    )
                    for p in (first, patch)
                ),
            )
            return replace(alternatives, ambiguity=difference)
        if comparison.status != "PROVEN":
            rejected("alternative_comparison_inconclusive")
            return result(
                "INCONCLUSIVE",
                *(
                    replace(
                        p,
                        verification="INCONCLUSIVE",
                        reason="alternative_comparison_inconclusive",
                    )
                    for p in (first, patch)
                ),
            )
        return None

    while queue and inspected < 64 and not expired():
        model, plan, source = queue.popleft()
        if selected and len(plan) > len(selected[1].edits):
            continue
        inspected += int(bool(plan))
        outcome = (
            baseline
            if not plan
            else verify_semantic(model, request, reference=reference, cancelled=expired)
        )
        if outcome.status == "PROVEN" and plan:
            try:
                patch = checked(model, plan, source)
                if patch:
                    # Every proper subset must fail the same contract; the empty subset
                    # already has the verified original witness.
                    minimum = None
                    for size in range(1, len(plan)):
                        for subset in combinations(plan, size):
                            sub_source, sub_edits = materialize(tree, subset)
                            try:
                                submodel = compile_model(sub_source)
                            except CompileError:
                                continue
                            proof = verify_semantic(
                                submodel,
                                request,
                                reference=reference,
                                cancelled=expired,
                            )
                            if proof.status == "PROVEN":
                                smaller = checked(submodel, sub_edits, sub_source)
                                if smaller and smaller.verification == "PROVEN":
                                    minimum = submodel, smaller
                                    break
                            elif proof.status not in {"CONFIRMED"}:
                                return result("INCONCLUSIVE")
                        if minimum:
                            break
                    if minimum:
                        model, patch = minimum
                    if patch.verification == "PROVEN":
                        decision = consider(model, patch)
                        if decision:
                            return decision
                        continue
                    if provisional is None:
                        provisional = patch
            except TimeoutError:
                return result("INCONCLUSIVE")
            continue
        if outcome.status != "CONFIRMED" or not outcome.witness:
            rejected("incomplete_or_unconfirmed_recheck")
            incomplete |= outcome.status in {"INCONCLUSIVE", "BOUNDED_NO_FINDING"}
            continue
        if plan:
            rejected("contract_violation_remains")
        if len(plan) >= (len(selected[1].edits) if selected else 4):
            continue
        for proposed in alternatives(model, outcome):
            if expired() or len(seen) >= 128:
                incomplete = True
                break
            if len(proposed) + len(plan) > 4 or any(
                e.path == edit.path
                or e.path[: len(edit.path)] == edit.path
                or edit.path[: len(e.path)] == e.path
                for e in plan
                for edit in proposed
            ):
                continue
            edits = (*plan, *proposed)
            candidate, actual = materialize(tree, edits)
            try:
                compiled = compile_model(candidate)
            except CompileError:
                rejected("candidate_compile_error")
                continue
            if compiled.digest not in seen:
                seen.add(compiled.digest)
                queue.append((compiled, actual, candidate))
    if selected:
        available = selected[1]
        if any(len(plan) <= len(available.edits) for _, plan, _ in queue):
            rejected("alternative_search_budget")
            return result(
                "BUDGET_LIMIT",
                replace(
                    available,
                    verification="INCONCLUSIVE",
                    reason="alternative_search_budget",
                ),
            )
        return result("CANDIDATES", available)
    if inspected == 0 and not rejections:
        rejected("no_applicable_edit")
    if provisional:
        return result("NEEDS_PROTECTION_EVIDENCE", provisional)
    return result(
        "BUDGET_LIMIT" if queue or incomplete or expired() else "NO_VERIFIED_CANDIDATE"
    )

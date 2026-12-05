"""On-demand counterfactual attribution for one verified semantic witness."""

from __future__ import annotations

from collections.abc import Callable
from itertools import combinations, product
from time import monotonic

from rulebreak.dsl.compiler import Compiled, CompileError
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move
from rulebreak.patch.mutations import Edit
from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens

from .board_types import BoardMove, Location, location
from .cause_catalogue import AnalysisLimit, alternatives, compiled_edit
from .cause_preservation import fixes_observation, protected
from .cause_slice import source_location, trace_sources
from .cause_types import CauseAnalysis, CauseEdit, CauseIntervention
from .semantic_causes import direct_causes
from .semantic_checks import Checks
from .semantic_types import SemanticRequest, SemanticWitness
from .semantic_v2 import replay_semantic_witness, verify_semantic
from .witness_timing import first_violation

MAX_INTERVENTIONS = 512
SCOPE = "Finite source interventions on the first violation's dynamic slice, up to two sites; original setup and obligations fixed."


def analyze_causes(
    compiled: Compiled,
    request: SemanticRequest,
    witness: SemanticWitness,
    goldens: tuple[GoldenCase, ...] = (),
    *,
    cancelled: Callable[[], bool] | None = None,
) -> CauseAnalysis:
    """Test source interventions against a replay, its contracts, and protected play."""
    deadline = monotonic() + request.bounds.seconds

    def expired() -> bool:
        return monotonic() >= deadline or bool(cancelled and cancelled())

    def check() -> None:
        if cancelled and cancelled():
            raise AnalysisLimit("cancelled")
        if monotonic() >= deadline:
            raise AnalysisLimit("timeout")

    result = CauseAnalysis(
        first_violation_step=None,
        observation_sites=[],
        direct_move=None,
        predecessors=[],
        candidates=[],
        minimal_sets=[],
        scope=SCOPE,
        complete=False,
        interventions_tested=0,
        protected_checked=0,
    )
    try:
        check()
        if witness.kind not in {
            "closed_cycle",
            "reachability",
            "deadlock",
        } and not replay_semantic_witness(compiled, request, witness):
            result.scope += (
                " Witness does not replay against this revision and contract."
            )
            return result
        check()
        base = Engine(compiled, reuse_step_inputs=True)
        checks = Checks(base, request)
        history = base.replay(
            Move(m.actor, m.action, tuple(m.params.items())) for m in witness.moves
        ).steps
        if witness.basis == "inferred" and witness.property_id not in checks.coverage:
            # Replay already verified the peer, observations and first matching edge.
            index = witness.first_violation_step
            result.first_violation_step = index
            result.direct_move = witness.moves[index - 1] if index else None
            result.observation_sites = witness.locations
            result.candidates = witness.causes
            result.scope += (
                " Source candidates under the inferred sibling assumption only."
            )
            return result
        index = first_violation(witness, checks, history)
        result.first_violation_step = index
        bound = next(
            (b for b in checks.checks if b.spec.id == witness.property_id), None
        )
        if bound is None or index is None:
            result.observation_sites = witness.locations
            result.candidates = witness.causes
            result.scope += (
                " Graph or contradictory obligations have no local intervention proof."
            )
            return result
        if bound.path:
            result.observation_sites = [
                Location(side="intent", path=list(bound.path))
                if bound.path[0] == "properties"
                else location(compiled, "candidate", bound.path)
            ]
        steps = history[:index]
        result.direct_move = BoardMove.of(steps[-1].move) if steps else None
        memory = list(checks.initial_slots)
        matches = checks.state(base.initial, memory, None)
        for step in steps:
            check()
            matches = checks.edge(step, memory)
            if step.allowed:
                matches.extend(checks.state(step.after, memory, step.move))
        first = next(
            (
                m
                for m in matches
                if m.property_id == witness.property_id
                and m.actor == witness.actor
                and m.kind == witness.kind
            ),
            None,
        )
        if first is None:
            result.scope += " No matching first violation was observed."
            return result
        first = first.model_copy(
            update={
                "condition": bound.spec,
                "moves": [BoardMove.of(s.move) for s in steps],
            }
        )
        traced = trace_sources(base, bound, first, steps)
        result.predecessors = [
            BoardMove.of(steps[t].move) for t in sorted(traced.preceding)
        ]
        direct = direct_causes(base, first, steps, bound)
        # The contract location is the observation. The source slice holds
        # executed producers, omissions and guards explaining that observation.
        sites = {tuple(site.path): site for site in direct}
        for path in traced.sources:
            site = source_location(base, path)
            sites.setdefault(tuple(site.path), site)
        result.candidates = list(sites.values())
        if (
            bound.basis not in {"explicit", "intent"}
            or bound.spec.kind
            not in {
                "invariant",
                "permission",
                "transition",
                "resource_conservation",
                "resource_growth",
                "terminal",
            }
            or not steps
        ):
            result.scope += " Candidate evidence only for this observation kind or initial position."
            return result
        for case in goldens:
            check()
            result.protected_checked += 1
            if not evaluate_goldens(base, (case,))[0].passed:
                result.scope += (
                    " A supplied protected scenario fails on the original revision."
                )
                return result
        tree = base.model.model_dump(by_alias=True, exclude_none=True)
        groups = alternatives(base, request, first, bound, steps, traced, tree, check)
        for path in groups:
            site = source_location(base, path)
            sites.setdefault(tuple(site.path), site)
        result.candidates = list(sites.values())
        minimal: list[tuple[tuple[Path, ...], CauseIntervention]] = []
        tested: dict[str, CauseIntervention | None] = {compiled.digest: None}
        rules = SemanticRequest(mode="rules", bounds=request.bounds)

        def test(edits: tuple[Edit, ...]) -> CauseIntervention | None:
            check()
            if result.interventions_tested >= MAX_INTERVENTIONS:
                raise AnalysisLimit("intervention_limit")
            result.interventions_tested += 1
            try:
                modified = compiled_edit(compiled, tree, edits)
            except (CompileError, ValueError):
                return None
            if modified.digest in tested:
                return tested[modified.digest]
            tested[modified.digest] = None
            check()
            fixed = Engine(modified, reuse_step_inputs=True)
            if not fixes_observation(fixed, request, bound, first, steps):
                return None
            states = transitions = 0
            for obligation in (
                (request, rules) if request.mode == "intent" else (request,)
            ):
                check()
                validation = verify_semantic(modified, obligation, cancelled=expired)
                if any(w.certainty == "CONFIRMED" for w in validation.findings):
                    return None
                if validation.search_extent == "partial":
                    raise AnalysisLimit(validation.reason)
                if validation.reason not in {
                    "reachable_state_space_exhausted",
                    "no_explicit_safety_or_progress_obligation",
                }:
                    return None
                states += validation.states
                transitions += validation.transitions
            changed_prefix = [
                (t, edit.path)
                for edit in edits
                for t in traced.producer_steps.get(edit.path, ())
                if t < len(steps) - 1
            ]
            protection = protected(
                base, fixed, request, first, steps, changed_prefix, goldens, check
            )
            if protection is None:
                return None
            count = protection.golden_count + protection.progressing_controls
            proof = CauseIntervention(
                edits=[
                    CauseEdit(path=list(e.path), before=e.before, after=e.after)
                    for e in edits
                ],
                protected_scenarios=count,
                contract_states=states,
                contract_transitions=transitions,
            )
            tested[modified.digest] = proof
            return proof

        for size in (1, 2):
            for family in combinations(groups, size):
                check()
                if any(set(known) <= set(family) for known, _ in minimal):
                    continue
                for plan in product(*(groups[path] for path in family)):
                    proof = test(plan)
                    if proof is not None:
                        minimal.append((family, proof))
                        break
        check()
        for family, proof in minimal:
            result.minimal_sets.append([source_location(base, path) for path in family])
            result.interventions.append(proof)
        result.complete = bool(minimal)
        if not minimal:
            result.scope += " No supported intervention in this catalogue."
    except (AnalysisLimit, ValueError) as exc:
        result.scope += f" Candidate evidence only ({exc})."
    return result

"""Corroborate inferred properties using two actual executions from one reachable state."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.properties import PropertyBinder, PropertyExpressions
from rulebreak.engine import Engine, Move, State, Step

from .board_types import World, location, precise
from .semantic_checks import env, prefix
from .semantic_types import SemanticWitness
from .symmetry import Hypothesis, Strategy, hypotheses


@dataclass
class Probe:
    hypothesis: Hypothesis
    expressions: PropertyExpressions


class SymmetryChecks:
    def __init__(self, engine: Engine, strategy: Strategy, reserved: set[str]):
        self.engine = engine
        binder = PropertyBinder(engine.model)
        self.actions: dict[str, Probe] = {}
        self.peers: dict[str, list[Hypothesis]] = {}
        for h in hypotheses(engine.compiled, strategy, reserved):
            name = h.target.action.id
            if name not in self.actions:
                self.actions[name] = Probe(h, binder.bind(h.spec))
                self.peers[name] = []
            if h.spec == self.actions[name].hypothesis.spec:
                self.peers[name].append(h)
        self.coverage = {p.hypothesis.spec.id: 0 for p in self.actions.values()}

    def all_found(self, found: Mapping[str, SemanticWitness]) -> bool:
        return all(key in found for key in self.coverage)

    def scan(
        self,
        worlds: Sequence[World],
        depths: Sequence[int],
        max_depth: int,
        found: Mapping[str, SemanticWitness],
        check_time: Callable[[], None],
        step: Callable[[State, Move], Step],
        collect: Callable[[Step, int], None],
    ) -> None:
        """Spend residual budget on reached boards after explicit monitors finish.

        These comparisons depend only on the current board and attempted move.
        The original product-state BFS parent supplies the path to that board.
        """
        moves = [m for m in self.engine.moves if m.action in self.actions]
        seen: set[State] = set()
        for node, (state, _) in enumerate(worlds):
            check_time()
            if self.all_found(found):
                break
            if depths[node] >= max_depth or state in seen:
                continue
            seen.add(state)
            for move in moves:
                if self.actions[move.action].hypothesis.spec.id not in found:
                    collect(step(state, move), node)

    def observe(
        self, step: Step, peer_step: Callable[[State, Move], Step]
    ) -> SemanticWitness | None:
        """Check an outlier on its original move and a matched, executable sibling move."""
        m = step.move
        probe = self.actions.get(m.action)
        if probe is None or step.reason not in {"ALLOWED", "GUARD_FALSE"}:
            return None
        h = probe.hypothesis
        target_args = dict(m.params)
        old = env(self.engine, step.before, m.actor)
        before = old | prefix(old, "pre_") | target_args
        bound = probe.expressions
        try:
            if not bound.when.evaluate(before):
                return None
            self.coverage[h.spec.id] += 1
            if h.field is None:
                expected_permission = bool(bound.expect.evaluate(before))
                if expected_permission == step.allowed:
                    return None
                actual: Scalar = step.allowed
            else:
                if not step.allowed:
                    return None
                new = env(self.engine, step.after, m.actor)
                if bound.expect.evaluate(
                    before | new | prefix(new, "post_") | target_args
                ):
                    return None
                actual = new[h.field]
        except ValueError:
            # A translated expression can overflow outside the original role.
            # It then supplies no well-defined expectation for this observation.
            return None
        for h in self.peers[m.action]:
            args = {n: target_args[h.mapping[n]] for n in h.peer.action.params}
            if any(
                precise(old[n]) != precise(old[v])
                for n, v in h.mapping.items()
                if n not in args
            ):
                continue
            sibling = peer_step(
                step.before, Move(m.actor, h.peer.action.id, tuple(args.items()))
            )
            if sibling.reason not in {"ALLOWED", "GUARD_FALSE"}:
                continue
            observed = {
                "step_reason": step.reason,
                "peer_action": sibling.move.action,
                "peer_allowed": sibling.allowed,
                "peer_reason": sibling.reason,
                **{"peer_param." + k: v for k, v in args.items()},
            }
            expected: Scalar
            if h.field is None:
                expected = sibling.allowed
            else:
                if not sibling.allowed or h.peer_field is None:
                    continue
                expected = env(self.engine, sibling.after, m.actor)[h.peer_field]
                observed.update(
                    field=h.field, peer_field=h.peer_field, before=old[h.field]
                )
            if precise(expected) != precise(actual):
                break
        else:
            return None
        site = location(self.engine.compiled, "candidate", h.cause)
        return SemanticWitness(
            condition=h.spec,
            basis="inferred",
            certainty="POTENTIAL_RISK",
            property_id=h.spec.id,
            kind=h.spec.kind,
            source=h.spec.source,
            actor=m.actor,
            actual=actual,
            expected=expected,
            observed=observed,
            causes=[site],
            locations=[
                site,
                location(
                    self.engine.compiled, "candidate", ("actions", h.peer.index, "id")
                ),
            ],
        )

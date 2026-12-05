"""Corroborate inferred properties using two actual executions from one reachable state."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.properties import PropertyBinder, PropertyExpressions
from rulebreak.engine import Engine, Move, State, Step

from .board_types import location, precise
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
        self.actions = {
            h.target.action.id: Probe(h, binder.bind(h.spec))
            for h in hypotheses(engine.compiled, strategy, reserved)
        }
        self.coverage = {p.hypothesis.spec.id: 0 for p in self.actions.values()}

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
        if not bound.when.evaluate(before):
            return None
        self.coverage[h.spec.id] += 1
        if h.field is None:
            if bool(bound.expect.evaluate(before)) == step.allowed:
                return None
        else:
            if not step.allowed:
                return None
            new = env(self.engine, step.after, m.actor)
            if bound.expect.evaluate(before | new | prefix(new, "post_") | target_args):
                return None

        args = {n: target_args[h.mapping[n]] for n in h.peer.action.params}
        # Shared fields retain identity. Distinct object fields must have equal
        # role values in this very state, including any pre-existing output.
        if any(
            precise(old[n]) != precise(old[v])
            for n, v in h.mapping.items()
            if n not in args
        ):
            return None
        sibling = peer_step(
            step.before, Move(m.actor, h.peer.action.id, tuple(args.items()))
        )
        if sibling.reason not in {"ALLOWED", "GUARD_FALSE"}:
            return None
        observed = {
            "step_reason": step.reason,
            "peer_action": sibling.move.action,
            "peer_allowed": sibling.allowed,
            "peer_reason": sibling.reason,
            **{"peer_param." + k: v for k, v in args.items()},
        }
        expected: Scalar
        actual: Scalar
        if h.field is None:
            expected, actual = sibling.allowed, step.allowed
        else:
            if not sibling.allowed or h.peer_field is None:
                return None
            expected = env(self.engine, sibling.after, m.actor)[h.peer_field]
            actual = new[h.field]
            observed.update(field=h.field, peer_field=h.peer_field, before=old[h.field])
        if precise(expected) == precise(actual):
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

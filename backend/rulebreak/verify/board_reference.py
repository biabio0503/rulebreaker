"""Observable equality on the reachable product of two deterministic games."""

from __future__ import annotations

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import Domain, EnumField, Model, StateField
from rulebreak.engine import Engine, Move, Step

from .board_types import (
    Alignment,
    Choice,
    Kind,
    Witness,
    World,
    move_key,
    precise,
    rule_locations,
)


def _names(
    ref: set[str], cand: set[str], explicit: dict[str, str], exact: bool
) -> dict[str, str]:
    if explicit.keys() - ref or set(explicit.values()) - cand:
        raise ValueError("An explicit alignment names an unknown identifier.")
    mapped = {n: explicit.get(n, n) for n in sorted(ref)}
    if len(set(mapped.values())) != len(mapped):
        raise ValueError("Identifier alignment must be one-to-one.")
    if exact and set(mapped.values()) != cand:
        raise ValueError(
            "Actor, state and contribution names require a complete explicit correspondence."
        )
    # An extra candidate action reusing a renamed reference name must have a
    # different logical action label before its trace can be replayed directly.
    if not exact and ((cand - set(mapped.values())) & ref):
        raise ValueError(
            "An unmapped candidate action reuses a renamed reference name."
        )
    return mapped


def check_choice_labels(
    reference: Model,
    candidate: Model,
    actions: dict[str, str] | None = None,
    fields: dict[str, str] | None = None,
) -> None:
    """Require a shared meaning for named inputs before comparing the same raw choice."""

    def check(path: str, left: Domain | StateField, right: Domain | StateField) -> None:
        if not isinstance(left, EnumField) or not isinstance(right, EnumField):
            return
        for value in left.values:
            if value in right.values and left.labels.get(value) != right.labels.get(
                value
            ):
                raise ValueError(
                    f"{path}.{value}의 원문 대응이 다릅니다. "
                    "같은 대상을 가리키는지 확인하여 두 규칙의 표시 이름을 맞추세요."
                )

    candidate_actions = {action.id: action for action in candidate.actions}
    for action in reference.actions:
        other = candidate_actions.get((actions or {}).get(action.id, action.id))
        if other is not None:
            if (
                action.target_bindings is not None
                and other.target_bindings is not None
                and action.target_bindings != other.target_bindings
            ):
                raise ValueError(
                    f"{action.id}: target roles have different parameter bindings."
                )
            for name, domain in action.params.items():
                if name in other.params:
                    check(f"{action.id}.{name}", domain, other.params[name])
    for field, domain in reference.state.items():
        candidate_name = (fields or {}).get(field, field)
        if candidate_name in candidate.state:
            check(f"state.{field}", domain, candidate.state[candidate_name])


class ReferenceCheck:
    def __init__(self, candidate: Engine, reference: Engine, alignment: Alignment):
        self.c = candidate
        self.r = reference
        actions = _names(
            {a.id for a in reference.model.actions},
            {a.id for a in candidate.model.actions},
            alignment.actions,
            False,
        )
        self.actors = _names(
            set(reference.actors), set(candidate.actors), alignment.actors, True
        )
        all_fields = set(reference.model.state) | set(reference.model.contribution)
        if alignment.fields.keys() - all_fields:
            raise ValueError("An aligned field is absent from the reference.")
        self.fields = _names(
            set(reference.model.state),
            set(candidate.model.state),
            {k: v for k, v in alignment.fields.items() if k in reference.model.state},
            True,
        )
        self.ledger = _names(
            set(reference.model.contribution),
            set(candidate.model.contribution),
            {
                k: v
                for k, v in alignment.fields.items()
                if k in reference.model.contribution
            },
            True,
        )
        check_choice_labels(reference.model, candidate.model, actions, self.fields)
        ra = {v: k for k, v in self.actors.items()}
        rx = {v: k for k, v in actions.items()}
        choices = {}
        for move in reference.moves:
            cm = Move(self.actors[move.actor], actions[move.action], move.params)
            choices[move_key(cm)] = Choice(cm, move)
        for cm in candidate.moves:
            rm = Move(ra[cm.actor], rx.get(cm.action, cm.action), cm.params)
            choices.setdefault(move_key(cm), Choice(cm, rm))
        self.choices = tuple(choices[k] for k in sorted(choices))
        self.coverage: dict[str, int] = {"states": 0, "permissions": 0}

    def observe(self, world: World, cm: Step | None, rm: Step | None) -> Witness | None:
        cstate, rstate, _ = world
        assert rstate is not None
        self.coverage["states"] += 1
        for ar in sorted(self.actors):
            ac = self.actors[ar]
            rs, cs = self.r.snapshot(rstate, ar), self.c.snapshot(cstate, ac)
            values: list[tuple[Kind, str | None, str | None, Scalar, Scalar]] = [
                ("state", k, v, rs["state"][k], cs["state"][v])
                for k, v in sorted(self.fields.items())
            ]
            values.extend(
                ("contribution", k, v, rs["contribution"][k], cs["contribution"][v])
                for k, v in sorted(self.ledger.items())
            )
            values.extend(
                [
                    ("reward", None, None, rs["reward"], cs["reward"]),
                    (
                        "terminal",
                        None,
                        None,
                        self.r.terminal(rstate, ar),
                        self.c.terminal(cstate, ac),
                    ),
                ]
            )
            if self.c.model.outcomes or self.r.model.outcomes:
                values.append(
                    (
                        "outcome",
                        None,
                        None,
                        self.r.outcome(rstate, ar) or "undecided",
                        self.c.outcome(cstate, ac) or "undecided",
                    )
                )
            for kind, rfield, cfield, expect, actual in values:
                if precise(expect) != precise(actual):
                    return Witness(
                        kind=kind,
                        field=cfield,
                        actor=ac,
                        expected=expect,
                        actual=actual,
                        locations=rule_locations(
                            self.c, "candidate", cm, kind, cfield, ac
                        )
                        + rule_locations(self.r, "reference", rm, kind, rfield, ar),
                    )
        return None

    def edge(self, world: World, choice: Choice) -> tuple[World | None, Witness | None]:
        cstate, rstate, _ = world
        assert rstate is not None and choice.reference is not None
        cm = self.c.step(cstate, choice.candidate)
        rm = self.r.step(rstate, choice.reference)
        if "EVALUATION_ERROR" in {cm.reason, rm.reason}:
            raise ValueError("A modeled transition could not be evaluated.")
        self.coverage["permissions"] += 1
        if cm.allowed != rm.allowed:
            return None, Witness(
                kind="permission",
                actor=cm.move.actor,
                expected=rm.allowed,
                actual=cm.allowed,
                observed={"candidate_reason": cm.reason, "reference_reason": rm.reason},
                locations=rule_locations(self.c, "candidate", cm, "permission", None)
                + rule_locations(self.r, "reference", rm, "permission", None),
            )
        if not cm.allowed:
            return None, None
        world = (cm.after, rm.after, ())
        return world, self.observe(world, cm, rm)

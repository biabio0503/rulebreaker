"""Read typed obligations and verifier evidence after search has completed."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import Field

from rulebreak.api.models import DTO
from rulebreak.dsl.expressions import BOOL, Expr, Scalar
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.verify.semantic_types import ActorView, SemanticWitness
from rulebreak.verify.symmetry import render_expression

Kind = Literal[
    "exact",
    "upper",
    "lower",
    "range",
    "different",
    "permission",
    "all",
    "any",
    "condition",
    "unavailable",
]


class ExpectedOutcome(DTO):
    """A value, a constraint, or nested obligations at the witness endpoint."""

    kind: Kind
    field: str | None = None
    before: Scalar | None = None
    expected: Scalar | None = None
    actual: Scalar | None = None
    inclusive: bool | None = None
    expected_delta: int | None = None
    actual_delta: int | None = None
    difference: int | None = None
    children: list[ExpectedOutcome] = Field(default_factory=list)
    reason: str | None = None


def unavailable(reason: str) -> ExpectedOutcome:
    return ExpectedOutcome(kind="unavailable", reason=reason)


def comparison(
    kind: Kind,
    field: str | None,
    actual: Scalar,
    expected: Scalar,
    before: Scalar | None = None,
    inclusive: bool | None = None,
) -> ExpectedOutcome:
    outcome = ExpectedOutcome(
        kind=kind,
        field=field,
        before=before,
        actual=actual,
        expected=expected,
        inclusive=inclusive,
    )
    if kind == "exact" and type(actual) is int and type(expected) is int:
        outcome.difference = actual - expected
        if type(before) is int:
            outcome.expected_delta = expected - before
            outcome.actual_delta = actual - before
    # Weighted resource totals can exceed the exact integer domain of the UI.
    numbers = (
        before,
        expected,
        actual,
        outcome.expected_delta,
        outcome.actual_delta,
        outcome.difference,
    )
    if any(type(n) is int and abs(n) > 2**53 - 1 for n in numbers):
        return unavailable(
            "가중 합계 또는 차이가 화면에서 정확하게 표현할 수 있는 정수 범위를 넘습니다."
        )
    return outcome


def snapshot(view: ActorView | None) -> dict[str, Scalar]:
    if view is None:
        return {}
    return {**view.state, **view.contribution, "reward": view.reward}


@dataclass
class Operands:
    observations: dict[str, Scalar]
    targets: dict[str, str]
    inputs: set[str]
    before: dict[str, Scalar]
    after: dict[str, Scalar]

    def comparison(
        self, expr: Expr, kind: Kind, expected: Scalar, inclusive: bool | None = None
    ) -> ExpectedOutcome:
        field = self.targets[str(expr.value)]
        actual = expr.evaluate(self.observations)
        if field not in self.after or (type(self.after[field]), self.after[field]) != (
            type(actual),
            actual,
        ):
            raise ValueError("The endpoint does not match the recorded binding.")
        return comparison(
            kind, field, actual, expected, self.before.get(field), inclusive
        )

    def describe(self, expr: Expr) -> ExpectedOutcome:
        if expr.op in {"and", "or"}:
            children = [self.describe(child) for child in expr.children]
            if (
                expr.op == "and"
                and len(children) == 2
                and {c.kind for c in children} == {"upper", "lower"}
                and children[0].field == children[1].field
            ):
                return ExpectedOutcome(
                    kind="range",
                    field=children[0].field,
                    actual=children[0].actual,
                    children=sorted(children, key=lambda c: c.kind != "lower"),
                )
            return ExpectedOutcome(
                kind="all" if expr.op == "and" else "any", children=children
            )
        boolean = expr.children[0] if expr.op == "not" else expr
        if (
            boolean.op == "name"
            and boolean.kind == BOOL
            and str(boolean.value) in self.targets
        ):
            return self.comparison(boolean, "exact", expr.op != "not")
        if expr.op in {"eq", "ne", "lt", "le", "gt", "ge"}:
            left, right = expr.children
            op = expr.op
            if right.op == "name" and str(right.value) in self.targets:
                left, right = right, left
                op = {"lt": "gt", "le": "ge", "gt": "lt", "ge": "le"}.get(op, op)
            # An observed post-state on the other side may also be wrong.
            # Only literals, pre-state and grounded inputs fix a comparison value.
            if (
                left.op == "name"
                and str(left.value) in self.targets
                and right.refs <= self.inputs
            ):
                expected = right.evaluate(self.observations)
                if op in {"lt", "le", "gt", "ge"}:
                    return self.comparison(
                        left,
                        "upper" if op in {"lt", "le"} else "lower",
                        expected,
                        op in {"le", "ge"},
                    )
                return self.comparison(
                    left, "exact" if op == "eq" else "different", expected
                )
        expression = render_expression(expr, {name: name for name in expr.refs})
        try:
            result = expr.evaluate(self.observations)
        except ValueError:
            return unavailable(
                f"기록된 값으로 이 부분 조건을 평가할 수 없습니다. {expression}"
            )
        return ExpectedOutcome(
            kind="condition",
            expected=True,
            actual=result,
            reason=f"개별 상태의 기대값은 정해지지 않습니다. 부분 조건 {expression}",
        )


def extract_expectation(
    binder: PropertyBinder, witness: SemanticWitness
) -> ExpectedOutcome:
    """Explain an endpoint without changing receipts or the original verdict."""
    spec = witness.condition
    if not spec or spec.id != witness.property_id:
        return unavailable("기대 결과를 계산할 설계 계약이 기록되지 않았습니다.")
    if len(witness.moves) != len(witness.trace):
        return unavailable("행동 순서와 전후 상태 기록이 대응하지 않습니다.")
    frame = witness.trace[-1] if witness.trace else None
    if frame and frame.reason == "EVALUATION_ERROR":
        return unavailable("행동 평가 중 오류가 발생해 값을 비교할 수 없습니다.")
    before = snapshot(frame.before.get(witness.actor)) if frame else {}
    after = snapshot((frame.after if frame else witness.initial).get(witness.actor))
    expected, actual = witness.expected, witness.actual
    facts = witness.observed
    if spec.kind in {"permission", "transition", "action_limit"} and (
        not frame
        or witness.moves[-1].actor != witness.actor
        or witness.moves[-1].action != spec.action
        or (spec.kind != "permission" and not frame.allowed)
    ):
        return unavailable("행동 주체와 실행 기록을 계약에 대응할 수 없습니다.")
    if spec.kind == "permission":
        if frame and frame.allowed is actual and type(expected) is bool:
            return comparison("permission", None, actual, expected)
        return unavailable("허용 판정에 대응하는 행동 기록이 없습니다.")
    if (
        spec.kind in {"resource_growth", "resource_conservation", "action_limit"}
        and type(expected) is int
        and type(actual) is int
    ):
        kind: Kind = "exact" if spec.kind == "resource_conservation" else "upper"
        previous = facts.get("total_before")
        return comparison(
            kind,
            None,
            actual,
            expected,
            previous if type(previous) is int else None,
            True if kind == "upper" else None,
        )
    if spec.kind == "terminal" and type(expected) is bool and type(actual) is bool:
        return comparison("exact", None, actual, expected)
    if spec.kind not in {"transition", "invariant", "response"}:
        return unavailable("이 계약은 개별 상태의 기대값을 지정하지 않습니다.")
    if spec.prerequisite_actions and facts.get("prerequisites_met") is not True:
        return unavailable("선행 행동의 충족 여부를 함께 확인해야 하는 계약입니다.")
    if spec.kind == "response" and spec.fulfill_action:
        return unavailable("이행 기한과 지정 행동을 함께 확인해야 하는 계약입니다.")
    turn = None
    if spec.rotation:
        field = spec.rotation.field
        previous, successor, current = (
            facts.get(k) for k in ("previous_turn", "expected_turn", "next_turn")
        )
        if (
            type(successor) is not str
            or type(current) is not str
            or previous != before.get(field)
            or current != after.get(field)
        ):
            return unavailable("차례에 대한 상태 기록이 일치하지 않습니다.")
        turn = comparison("exact", field, current, successor, previous)
    turn_violated = turn is not None and turn.expected != turn.actual
    if turn and turn_violated:
        if expected != turn.expected or actual != turn.actual:
            return unavailable("기록된 차례 판정과 전후 상태가 일치하지 않습니다.")
    elif expected is not True or actual is not False:
        return unavailable("기록된 판정을 단일 상태 조건에 대응할 수 없습니다.")
    try:
        expr = binder.bind(spec).expect
        observations = {
            name: facts["field." + name] if "field." + name in facts else facts[name]
            for name in expr.refs
        }
        if not turn_violated and expr.evaluate(observations) is not False:
            return unavailable("기록된 피연산자로 위반 조건을 확인할 수 없습니다.")
        if turn and expr.op == "literal" and expr.value is True:
            return turn
        targets = {name: name for name in binder.fields}
        inputs: set[str] = set()
        if spec.kind == "transition":
            action = binder.actions.get(spec.action or "")
            if action:
                params = witness.moves[-1].params
                inputs.update(
                    name
                    for name in action.params
                    if name in params
                    and type(params[name]) is type(observations.get(name))
                    and params[name] == observations[name]
                )
            targets.update({"post_" + name: name for name in binder.fields})
            # Pre-state operands may be used to calculate an expected post-state.
            for name in expr.refs:
                if name.startswith("pre_") and name[4:] in binder.fields:
                    old = before.get(name[4:])
                    inputs.add(name)
                    value = observations[name]
                    if old is None or (type(old), old) != (type(value), value):
                        return unavailable(
                            "계약의 이전 상태와 반례 기록이 일치하지 않습니다."
                        )
        predicate = Operands(observations, targets, inputs, before, after).describe(
            expr
        )
        if turn:
            return ExpectedOutcome(kind="all", children=[turn, predicate])
        return predicate
    except (ValueError, KeyError):
        return unavailable(
            "계약의 자료형과 피연산자를 반례 기록에서 확인할 수 없습니다."
        )

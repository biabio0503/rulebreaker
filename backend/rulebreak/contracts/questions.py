"""Review implications only at the observation instant defined by the original duty."""

from rulebreak.dsl.schema import Model
from rulebreak.verify.coverage_types import StaticCoverage
from rulebreak.verify.semantic_checks import Bound

from .types import ReviewNote


def logic_notes(model: Model, duties: list[Bound]) -> list[ReviewNote]:
    notes: list[ReviewNote] = []

    def ask(relation: str, targets: list[str], text: str) -> None:
        notes.append(
            ReviewNote(
                kind="NEEDS_INTENT", relation=relation, targets=targets, text=text
            )
        )

    for duty in duties:
        p = duty.spec
        if p.kind == "invariant" and duty.when.op != "literal":
            notes.append(
                ReviewNote(
                    kind="LOGICAL_CONSEQUENCE",
                    relation="contrapositive",
                    targets=[p.id],
                    text=f"같은 주체·상태에서 두 식이 정의되면, 원래 의무 ({p.when}) → ({p.expect})의 대우는 ¬({p.expect}) → ¬({p.when})입니다.",
                )
            )
            ask(
                "converse",
                [p.id],
                f"({p.expect})가 성립할 다른 경로가 있나요? 역방향 의무에는 별도 설계 의도가 필요합니다.",
            )
            if duty.expect.op == "not":
                notes.append(
                    ReviewNote(
                        kind="LOGICAL_CONSEQUENCE",
                        relation="mutual_exclusion",
                        targets=[p.id],
                        text=f"이 의무가 적용되는 같은 상태에서 ({p.when})와 ({p.expect}) 안의 부정 대상은 함께 참일 수 없습니다.",
                    )
                )
        if (
            p.kind == "invariant"
            and duty.expect.op == "not"
            and duty.expect.children[0].op == "and"
            and len(duty.expect.children[0].children) == 2
        ):
            ask(
                "exclusion_exhaustiveness",
                [p.id],
                "두 조건이 동시에 참일 수 없다는 의무가 있습니다. 둘 다 거짓인 상태도 허용하나요?",
            )
        if p.kind == "permission" and p.criterion in {"ownership", "precondition"}:
            ask(
                "necessary_sufficient",
                [p.id],
                f"{p.action}의 필요조건을 모두 충족한 뒤에도 비용·차례 등으로 거부할 수 있나요?",
            )
        if p.prerequisite_actions or p.fulfill_action:
            ask(
                "order",
                [p.id],
                "선행 행동이 후행 행동을 반드시 요구하나요? 필요한 경우 적용 주체, 기한, 취소·초기화 조건을 지정하세요.",
            )
        if (
            p.fields
            or p.kind == "transition"
            and any(n.startswith("pre_") for n in duty.expect.refs)
        ):
            ask(
                "resource_action",
                [p.id],
                "같은 상태 변화를 만들 수 있는 다른 행동·공급·소비가 있나요? 어느 방향을 의무화할지 지정하세요.",
            )
    if model.outcomes or model.terminal is not False:
        ask(
            "termination_victory",
            [o.id for o in model.outcomes],
            "종료 시 어떤 주체가 승리·패배·무승부인가요? 승리에서 종료로 가는 역방향도 의무인가요?",
        )
    return notes


def coverage_notes(model: Model, coverage: StaticCoverage) -> list[ReviewNote]:
    actions = {a.id for a in model.actions}
    fields = set(model.state) | set(model.contribution) | {"reward"}
    for row in coverage.duties.values():
        actions.difference_update(row.assertion_actions)
        fields.difference_update(row.constraint_variables)
    notes = []
    for relation, targets, prompt in (
        (
            "action_coverage",
            actions,
            "정적 계약 범위 밖의 행동입니다. 누가 언제 실행할 수 있고 어떤 결과·정상 예외를 허용하나요?",
        ),
        (
            "variable_coverage",
            fields,
            "정적 계약이 결과를 제약하지 않는 변수입니다. 허용 범위·변화량·면제 조건은 무엇인가요?",
        ),
    ):
        if targets:
            notes.append(
                ReviewNote(
                    kind="NEEDS_INTENT",
                    relation=relation,
                    targets=sorted(targets),
                    text=prompt,
                )
            )
    return notes

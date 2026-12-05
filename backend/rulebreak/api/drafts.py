"""Stateless Studio drafting and trace-based interpretation comparison."""

from __future__ import annotations

from dataclasses import asdict
from typing import Literal

from fastapi import APIRouter
from pydantic import Field

from rulebreak.api.models import DTO, GoldenStep
from rulebreak.api.wire import Simulation, simulation, to_move
from rulebreak.drafts import local
from rulebreak.drafts.templates import draft_text
from rulebreak.dsl.compiler import CompileError, compile_model
from rulebreak.dsl.schema import Domain, EnumField, Model, StateField
from rulebreak.engine import Engine

router = APIRouter(prefix="/api/v1")


def check_choice_labels(
    draft: Model,
    candidate: Model,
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
    for action in draft.actions:
        other = candidate_actions.get(action.id)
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
    for field, domain in draft.state.items():
        if field in candidate.state:
            check(f"state.{field}", domain, candidate.state[field])


class DraftRequest(DTO):
    text: str = Field(min_length=1, max_length=4000)
    provider: Literal["auto", "template", "ollama"] = "auto"
    allow_local_model: bool = False


class Origin(DTO):
    start: int
    end: int
    field: str


class DraftCandidate(DTO):
    id: str
    label: str
    source: str
    sha256: str
    mapping: list[Origin]
    example_actions: list[GoldenStep]


class Suggestions(DTO):
    text: str
    candidates: list[DraftCandidate]
    questions: list[str]
    clarification_clauses: list[str] = Field(default_factory=list)
    mappings: list[Origin]
    provider: Literal["template", "ollama"]
    requires_confirmation: bool
    route: Literal["template", "ollama-board", "ollama-reward"]
    decision: str
    model: str | None
    semantic_checks: int
    message: str


class CompareRequest(DTO):
    left: str
    right: str
    moves: list[GoldenStep] = Field(max_length=128)


class Comparison(DTO):
    comparable: bool
    reason: str
    first_divergence: int | None
    left: Simulation | None
    right: Simulation | None


@router.post("/draft")
async def draft(data: DraftRequest) -> Suggestions:
    """Return suggestions without writing a project or committing a revision."""
    if data.provider == "ollama":
        result = await local.suggest(data.text, data.allow_local_model)
        use_model = True
    else:
        result = draft_text(data.text)
        use_model = (
            data.provider == "auto"
            and data.allow_local_model
            and not result.candidates
            and not result.questions
        )
        if use_model:
            result = await local.suggest(data.text, True)
    route: Literal["template", "ollama-board", "ollama-reward"] = "template"
    if use_model:
        route = "ollama-reward" if local.is_reward_note(data.text) else "ollama-board"
    candidates = [
        DraftCandidate(
            id=c.id,
            label=c.label,
            source=c.source,
            sha256=c.sha256,
            mapping=[Origin(**asdict(m)) for m in c.mapping],
            example_actions=(
                [
                    GoldenStep(action=m.action, actor=m.actor, params=dict(m.params))
                    for m in c.example_moves
                ]
                if c.example_moves
                else [GoldenStep(action=action, actor=c.actor) for action in c.example]
            ),
        )
        for c in result.candidates
    ]
    mappings = {(m.start, m.end, m.field): m for c in candidates for m in c.mapping}
    return Suggestions(
        text=data.text,
        candidates=candidates,
        questions=result.questions,
        clarification_clauses=list(result.clarification_clauses),
        mappings=list(mappings.values()),
        provider="ollama" if use_model else "template",
        route=route,
        decision=result.decision
        or (
            "CANDIDATE"
            if candidates
            else "CLARIFY"
            if result.questions
            else "UNAVAILABLE"
            if use_model and not result.model
            else "UNSUPPORTED"
        ),
        model=result.model,
        semantic_checks=result.semantic_checks,
        requires_confirmation=True,
        message=result.message,
    )


def incomparable(reason: str) -> Comparison:
    return Comparison(
        comparable=False, reason=reason, first_divergence=None, left=None, right=None
    )


@router.post("/interpretations/compare")
def compare(data: CompareRequest) -> Comparison:
    """Replay identical actor/action/parameter sequences in two independently compiled models."""
    try:
        left_engine, right_engine = (
            Engine(compile_model(s)) for s in (data.left, data.right)
        )
    except CompileError as exc:
        return incomparable(
            f"규칙을 검증할 수 없습니다 ({exc.code}, {exc.span[0]}행 {exc.span[1]}열)."
        )
    try:
        check_choice_labels(left_engine.model, right_engine.model)
    except ValueError as exc:
        return incomparable(str(exc))
    if left_engine.compiled.digest == right_engine.compiled.digest:
        return incomparable("서로 다른 두 해석을 선택하세요.")
    if not data.moves:
        return incomparable("비교할 행동을 하나 이상 선택하세요.")
    if (
        left_engine.actors != right_engine.actors
        or left_engine.contribution_names != right_engine.contribution_names
    ):
        return incomparable("두 해석의 행위자와 기여 항목을 일치시키세요.")
    moves = [to_move(m) for m in data.moves]
    left = simulation(left_engine, left_engine.replay(moves))
    right = simulation(right_engine, right_engine.replay(moves))
    if any(
        step.reason in {"UNKNOWN_ACTION", "UNKNOWN_ACTOR", "PARAMETER"}
        for trace in (left, right)
        for step in trace.steps
    ):
        return incomparable(
            "두 해석에 모두 선언된 행위자·행동·매개변수로 경로를 구성하세요."
        )
    if left.initial != right.initial:
        return incomparable("같은 초기 상태와 보상·기여로 비교를 시작하세요.")
    first = next(
        (
            i
            for i, (a, b) in enumerate(zip(left.steps, right.steps, strict=True), 1)
            if a.allowed != b.allowed or a.after != b.after
        ),
        None,
    )
    return Comparison(
        comparable=True,
        reason="이 경로에서 허용 여부 또는 결과 상태가 달라집니다."
        if first
        else "이 경로의 각 단계에서 허용 여부와 결과 상태가 같습니다.",
        first_divergence=first,
        left=left,
        right=right,
    )

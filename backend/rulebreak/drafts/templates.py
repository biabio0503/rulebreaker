"""Bilingual, full-sentence reward templates with character-to-field provenance."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import yaml

from rulebreak.dsl.compiler import CompileError, compile_model
from rulebreak.engine import Engine, Move

from .board import from_prose
from .board_language import Clarification

POINT = r"(?P<points>[0-9]{1,4})"
BONUS = r"(?P<bonus>[0-9]{1,4})"
LIMIT = r"(?P<limit>[0-9]{1,3})"
GRAMMAR = {
    "attendance": (
        rf"출석할\s*때마다\s*{POINT}\s*점",
        rf"(?:award|give)\s+{POINT}\s+points?\s+per\s+attendance",
    ),
    "welcome": (
        rf"출석할\s*때마다\s*{POINT}\s*점\s*,\s*(?:(?P<scope>가입\s*기간마다|평생)\s*)?(?P<first>첫|최초)\s*출석에\s*보너스\s*{BONUS}\s*점",
        rf"(?:award|give)\s+{POINT}\s+points?\s+per\s+attendance,\s*plus\s+{BONUS}\s+points?\s+for\s+the\s+(?P<first>first)\s+attendance(?:\s+(?P<scope>in each membership|in a lifetime))?",
    ),
    "quest": (
        rf"퀘스트를\s*(?P<first>처음)\s*완료하면\s*{POINT}\s*점",
        rf"(?:award|give)\s+{POINT}\s+points?\s+for\s+the\s+(?P<first>first)\s+quest\s+completion",
    ),
    "volunteer": (
        rf"봉사\s*1회마다\s*{POINT}\s*점",
        rf"(?:award|give)\s+{POINT}\s+points?\s+per\s+volunteer\s+session",
    ),
    "capped": (
        rf"처음\s*{LIMIT}\s*회\s*봉사에\s*회당\s*{POINT}\s*점",
        rf"(?:award|give)\s+{POINT}\s+points?\s+for\s+each\s+of\s+the\s+first\s+{LIMIT}\s+volunteer\s+sessions",
    ),
}


@dataclass(frozen=True)
class Mapping:
    start: int
    end: int
    field: str


@dataclass(frozen=True)
class Suggestion:
    id: str
    label: str
    source: str
    sha256: str
    mapping: list[Mapping]
    example: list[str]
    actor: str
    example_moves: tuple[Move, ...] = ()


@dataclass(frozen=True)
class Draft:
    candidates: list[Suggestion]
    questions: list[str]
    message: str
    clarification_clauses: tuple[str, ...] = ()
    decision: str = ""
    model: str | None = None
    semantic_checks: int = 0


def manual(message: str) -> Draft:
    return Draft(
        [], [], message + " 원문을 보관한 상태에서 폼 또는 YAML로 편집할 수 있습니다."
    )


def candidate(
    ident: str,
    label: str,
    model: dict[str, Any],
    mapped: list[Mapping],
    example: list[str],
    example_moves: tuple[Move, ...] = (),
) -> Suggestion:
    source = yaml.safe_dump(model, allow_unicode=True, sort_keys=False)
    compiled = compile_model(source)
    if not example and not example_moves:
        engine = Engine(compiled)
        first = next(
            (m for m in engine.moves if engine.step(engine.initial, m).allowed), None
        )
        if first is not None:
            example_moves = (first,)
    return Suggestion(
        ident,
        label,
        source,
        compiled.digest,
        mapped,
        example,
        compiled.model.actors[0],
        example_moves,
    )


def base(ident: str, ledger: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": ident,
        "actors": ["member"],
        "state": {},
        "reward": {"min": 0, "max": 2147483647, "initial": 0},
        "contribution": {ledger: {"min": 0, "max": 2147483647, "initial": 0}},
        "actions": [],
        "normal_actions": [],
        "invariants": ["reward >= 0"],
    }


def mapped(match: re.Match[str], group: str, field: str) -> Mapping:
    start, end = match.span(group)
    return Mapping(start, end, field)


def simple(kind: str, match: re.Match[str]) -> Draft:
    action, ledger, label = {
        "attendance": ("attend", "attended", "출석마다 지급"),
        "volunteer": ("volunteer", "sessions", "봉사마다 지급"),
        "quest": ("complete", "quests", "최초 퀘스트 완료"),
        "capped": ("volunteer", "sessions", "지정한 횟수까지 봉사 보상"),
    }[kind]
    model = base(kind, ledger)
    grant: dict[str, Any] = {"add_reward": int(match["points"])}
    effects: list[dict[str, Any]] = [grant, {"add_contribution": ledger, "value": 1}]
    mapping = [mapped(match, "points", "actions[0].effects[0].add_reward")]
    example = [action] * 2
    if kind == "quest":
        model["state"]["completed"] = {"type": "bool", "initial": False}
        grant["if"] = "not completed"
        mapping.append(mapped(match, "first", "actions[0].effects[0].if"))
        effects.append({"set": "completed", "value": True})
    elif kind == "capped":
        limit = int(match["limit"])
        if not 1 <= limit <= 128:
            return manual("봉사 횟수는 1~128 사이로 입력하세요.")
        # Conditions read the pre-step contribution ledger.
        grant["if"] = f"sessions < {limit}"
        mapping.append(mapped(match, "limit", "actions[0].effects[0].if"))
        example = [action] * min(limit + 1, 128)
    model["actions"] = [{"id": action, "guard": True, "effects": effects}]
    model["normal_actions"] = [action]
    return Draft(
        [candidate(kind, label, model, mapping, example)],
        [],
        "행동, 기여 항목, 지급액을 확인한 뒤 초안을 선택하세요.",
    )


def welcome(match: re.Match[str]) -> Draft:
    model = base("first-attendance", "attended")
    model["state"] = {
        name: {"type": "bool", "initial": False}
        for name in ("joined", "attended_in_membership", "lifetime_attended")
    }
    model["actions"] = [
        {
            "id": "join",
            "guard": "not joined",
            "effects": [
                {"set": "joined", "value": True},
                {"set": "attended_in_membership", "value": False},
            ],
        },
        {
            "id": "leave",
            "guard": "joined",
            "effects": [{"set": "joined", "value": False}],
        },
        {
            "id": "attend",
            "guard": "joined",
            "effects": [
                {"add_reward": int(match["points"])},
                {"add_reward": int(match["bonus"])},
                {"set": "attended_in_membership", "value": True},
                {"set": "lifetime_attended", "value": True},
                {"add_contribution": "attended", "value": 1},
            ],
        },
    ]
    model["context"], model["endpoint"], model["normal_actions"] = (
        ["joined"],
        "joined",
        ["join", "attend"],
    )
    scope = re.sub(r"\s+", " ", match["scope"] or "").lower()
    variants = [
        ("membership", "가입 기간마다 최초", "attended_in_membership"),
        ("lifetime", "평생 최초", "lifetime_attended"),
    ]
    if scope:
        variants = [variants[1] if scope in ("평생", "in a lifetime") else variants[0]]
    mapping = [
        mapped(match, "points", "actions[2].effects[0].add_reward"),
        mapped(match, "bonus", "actions[2].effects[1].add_reward"),
    ]
    mapping.append(mapped(match, "first", "actions[2].effects[1].if"))
    if scope:
        mapping.append(mapped(match, "scope", "actions[2].effects[1].if"))
    candidates = []
    for ident, label, flag in variants:
        model["actions"][2]["effects"][1]["if"] = f"not {flag}"
        candidates.append(
            candidate(
                ident,
                label,
                model,
                mapping,
                ["join", "attend", "leave", "join", "attend"],
            )
        )
    questions = (
        ["첫 출석 보너스는 재가입할 때 다시 지급하나요, 평생 한 번 지급하나요?"]
        if len(variants) > 1
        else []
    )
    return Draft(
        candidates,
        questions,
        "회원이 가입한 뒤 출석하는 모델입니다. 같은 재가입 경로에서 두 해석의 보상을 비교할 수 있습니다.",
    )


def contains_reward_clause(text: str) -> bool:
    """Recognize a supported reward clause inside an otherwise unparsed instruction."""
    return any(
        re.search(form, text, re.IGNORECASE)
        for forms in GRAMMAR.values()
        for form in forms
    )


def draft_text(text: str) -> Draft:
    """Match only complete supported sentences; preserve unresolved input for manual editing."""
    for kind, forms in GRAMMAR.items():
        for form in forms:
            match = re.fullmatch(
                r"\s*(?:" + form + r")\s*[.!]?\s*", text, flags=re.IGNORECASE
            )
            if match:
                return welcome(match) if kind == "welcome" else simple(kind, match)
    try:
        board = from_prose(text)
        item = candidate(
            "board-position",
            "보드게임 국면",
            board.model(),
            [Mapping(*m) for m in board.mappings],
            [],
            tuple(board.example_moves),
        )
    except Clarification as exc:
        return Draft(
            [],
            [exc.question],
            f"검토 필요. {exc}",
            exc.choices,
        )
    except (ValueError, CompileError) as exc:
        return manual(f"검토 필요. {exc}")
    return Draft(
        [item],
        [],
        board.description
        or "명시된 국면의 행동, 종료 조건과 불변식을 검토하세요. "
        + (
            "한 명의 행동으로 표시합니다."
            if len(board.actors) == 1
            else "정해진 플레이어 순서를 적용합니다."
        ),
    )

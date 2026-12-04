"""Recognize complete board-rule clauses. Arguments contain nouns and finite counts only."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

WORD = r"[가-힣A-Za-z][가-힣A-Za-z0-9_-]{0,30}?"
N = r"[0-9]{1,3}"
SMALL_NUMBERS = {
    "한": 1,
    "하나": 1,
    "두": 2,
    "둘": 2,
    "세": 3,
    "셋": 3,
    "네": 4,
    "넷": 4,
    "다섯": 5,
    "여섯": 6,
    "일곱": 7,
    "여덟": 8,
    "아홉": 9,
    "열": 10,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twenty": 20,
    "스무": 20,
}
NUMBER = "(?:" + N + "|" + "|".join(SMALL_NUMBERS) + ")"
UNIT = r"(?:개|장|알|칸)"
AMOUNTS = rf"{N}(?:\s*{UNIT})?(?:\s*(?:또는|혹은|이나|나|에서|부터|~|~부터|,|or|to)\s*{N}(?:\s*{UNIT})?)*"
COUNT = rf"(?P<n>{N})"
ITEM = rf"(?P<item>{WORD})"
PLACE = rf"(?P<place>{WORD})"
OPS = {
    "이상": ">=",
    "이하": "<=",
    "초과": ">",
    "미만": "<",
    "정확히": "==",
    "at least": ">=",
    "at most": "<=",
    "more than": ">",
    "less than": "<",
    "exactly": "==",
}

# Each pattern consumes its entire sentence. All amounts and nouns are input-derived.
FORMS = {
    "quota": [
        rf"(?:한|매)\s*(?:차례|턴)에\s*(?P<object>{WORD})(?:을|를)\s*최대\s*(?P<n>{NUMBER})\s*번\s*(?P<verb>던질|울릴|돌릴)\s*수\s*있다",
        rf"(?:on a turn|per turn) you may (?P<verb>roll|ring|spin) (?:the |a )?(?P<object>{WORD}) up to (?P<n>{NUMBER}) times?",
    ],
    "stock_gate": [
        rf"같은 (?P<group>색|무늬) (?P<object>{WORD}(?: {WORD})?)\s*(?P<take>{NUMBER})\s*(?:개|장)를 가져가려면 가져가기 전에 그 (?P=group) 더미에 (?P<n>{NUMBER})\s*(?:개|장) 이상 있어야 한다",
        rf"you may take (?P<take>{NUMBER}) matching (?P<object>{WORD}(?: {WORD})?) only if at least (?P<n>{NUMBER}) remain in that pile before you take them",
    ],
    "ascending": [
        rf"공개된 (?P<object>{WORD})(?:은|는) 숫자가 작은 것부터 차례로 배치한다",
        rf"place the revealed (?P<object>{WORD}) in ascending numerical order",
    ],
    "players": [
        rf"플레이어\s*{COUNT}명(?:이|은)\s*1번부터\s*(?:차례대로|번갈아)\s*(?:행동|진행)한다",
        rf"{COUNT} players take turns in order, starting with player 1",
    ],
    "pile": [
        rf"(?:공용\s*|공동\s*)?{PLACE}에(?:는)?\s*{ITEM}\s*{COUNT}\s*(?:개|장|알)(?:가|이)\s*있다",
        rf"(?:the )?{PLACE} (?:contains|starts with) {COUNT} {ITEM}",
    ],
    "take": [
        rf"(?:한\s*번에|자기\s*차례에|매\s*차례)\s*{ITEM}(?:을|를)?\s*(?P<amounts>{AMOUNTS})(?:씩)?\s*(?:가져간다|꺼낸다|제거한다)",
        rf"(?:on your turn, )?(?:take|remove) (?P<amounts>{AMOUNTS}) {ITEM}(?: at a time| per turn)?",
    ],
    "guard_stock": [
        rf"남은\s*{ITEM}보다\s*(?:많이|많은\s*수량을)\s*가져갈\s*수\s*없다",
        rf"you cannot take more {ITEM} than remain",
    ],
    "last": [
        rf"마지막\s*{ITEM}(?:을|를)\s*(?:가져가면|꺼내면)\s*게임이\s*끝난다",
        rf"the game ends when the last {ITEM} is taken",
    ],
    "last_wins": [
        rf"마지막\s*{ITEM}(?:을|를)\s*가져간\s*(?:사람|플레이어)(?:이|가)\s*(?:승리한다|이긴다)",
        rf"the player who takes the last {ITEM} wins",
    ],
    "transfer": [
        rf"(?P<origin>{WORD})에서\s*(?P<target>{WORD})(?:으로|로)\s*{ITEM}\s*{COUNT}\s*(?:개|장|알)(?:를|을)?\s*(?:옮긴다|이동한다|이동시킨다)",
        rf"move {COUNT} {ITEM} from (?:the )?(?P<origin>{WORD}) to (?:the )?(?P<target>{WORD})",
    ],
    "invariant": [
        rf"{PLACE}의\s*{ITEM}(?:은|는)\s*항상\s*{COUNT}\s*(?:개|장|알)\s*(?P<op>이상|이하|미만|초과)(?:여야|이어야|야)\s*한다",
        rf"(?:the )?{PLACE} must always (?:hold|contain) (?P<op>at least|at most|more than|less than|exactly) {COUNT} {ITEM}",
    ],
    "threshold_end": [
        rf"{PLACE}의\s*{ITEM}(?:이|가)\s*{COUNT}\s*(?:개|장|알)\s*(?P<op>이상|이하|미만|초과)(?:이면|라면)\s*게임이\s*끝난다",
        rf"the game ends (?:when|if) (?:the )?{PLACE} (?:holds|contains) (?P<op>at least|at most|more than|less than|exactly) {COUNT} {ITEM}",
    ],
    "start": [
        rf"말(?:은|이)\s*{COUNT}번\s*칸에서\s*(?:출발|시작)한다",
        rf"(?:each|the) piece starts (?:on|at) (?:space|square) {COUNT}",
    ],
    "goal": [
        rf"{COUNT}번\s*칸이\s*(?:도착점|목적지)이다",
        rf"(?:space|square) {COUNT} is the finish",
    ],
    "advance": [
        rf"(?:한\s*번에|자기\s*차례에|매\s*차례)\s*(?P<amounts>{AMOUNTS})(?:씩)?\s*(?:전진한다|앞으로\s*이동한다)",
        rf"(?:on your turn, )?(?:advance|move forward) (?P<amounts>{AMOUNTS}) (?:spaces?|squares?)(?: at a time| per turn)?",
    ],
    "exact": [
        r"(?:도착점|목적지)(?:을|를)\s*(?:넘는|넘어가는)\s*이동은\s*할\s*수\s*없다",
        r"(?:a move past the finish is illegal|you cannot move past the finish)",
    ],
    "clamp": [
        r"(?:도착점|목적지)(?:을|를)\s*넘어가면\s*(?:도착점|목적지)에\s*멈춘다",
        r"(?:if a move would pass the finish, stop at the finish|stop at the finish on an overshoot)",
    ],
    "finish": [
        r"(?:도착점|목적지)에\s*(?:도달|도착)하면\s*게임이\s*끝난다",
        r"the game ends when a piece reaches the finish",
    ],
    "finish_wins": [
        r"(?:도착점|목적지)에\s*(?:도달|도착)한\s*(?:사람|플레이어)(?:이|가)\s*(?:승리한다|이긴다)",
        r"the player who reaches the finish wins",
    ],
}
PATTERNS = [
    (kind, re.compile(pattern, re.IGNORECASE))
    for kind, forms in FORMS.items()
    for pattern in forms
]


@dataclass(frozen=True)
class Clause:
    kind: str
    values: dict[str, str]
    text: str
    start: int
    end: int

    def count(self, key: str = "n") -> int:
        value = self.values[key]
        return (
            int(value) if value.isascii() and value.isdigit() else SMALL_NUMBERS[value]
        )

    def amounts(self) -> tuple[int, ...]:
        raw = self.values["amounts"]
        if (self.kind == "take" and "칸" in raw) or (
            self.kind == "advance" and re.search(r"개|장|알", raw)
        ):
            raise Review(self, "자원 수량과 트랙 칸 수의 단위를 확인하세요.")
        numbers = [int(n) for n in re.findall(r"[0-9]+", raw)]
        if re.search(r"~|에서|부터|\bto\b", raw):
            if len(numbers) != 2 or numbers[0] > numbers[1]:
                raise Review(self, "선택 범위의 시작과 끝을 확인하세요.")
            numbers = list(range(numbers[0], numbers[1] + 1))
        if (
            not numbers
            or min(numbers) < 1
            or len(numbers) > 16
            or len(set(numbers)) != len(numbers)
        ):
            raise Review(self, "서로 다른 양의 이동량을 최대 16개로 명시하세요.")
        return tuple(sorted(numbers))


class Review(ValueError):
    def __init__(self, clause: Clause, reason: str):
        super().__init__(f"«{clause.text}» — {reason}")


def read_clauses(
    text: str, conditional: Callable[[str], dict[str, str] | None]
) -> list[Clause]:
    if len(text) > 4000:
        raise ValueError("규칙 문서는 4,000자 이하로 입력하세요.")
    clauses = []
    errors = []
    for part in re.finditer(r"[^.。;\n]+", text):
        value = part.group().strip()
        if not value:
            continue
        start = part.start() + len(part.group()) - len(part.group().lstrip())
        normalized = " ".join(value.lower().split())
        for kind, pattern in PATTERNS:
            match = pattern.fullmatch(normalized)
            if match:
                clauses.append(
                    Clause(kind, match.groupdict(), value, start, start + len(value))
                )
                break
        else:
            rule = conditional(normalized)
            if rule is None:
                errors.append(f"«{value}»")
            else:
                clauses.append(
                    Clause("conditional", rule, value, start, start + len(value))
                )
    if errors:
        raise ValueError("지원하지 않는 규칙 문장이 있습니다. " + " / ".join(errors))
    if not clauses:
        raise ValueError("초기 상태와 허용되는 행동을 문장으로 입력하세요.")
    return clauses

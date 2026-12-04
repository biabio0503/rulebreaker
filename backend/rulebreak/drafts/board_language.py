"""Recognize complete board-rule clauses. Arguments contain nouns and finite counts only."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

WORD = r"[가-힣A-Za-z][가-힣A-Za-z0-9_-]{0,30}?"
N = r"[0-9]{1,3}"
SMALL_NUMBERS = {
    "영": 0,
    "zero": 0,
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
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "스무": 20,
}
TENS_EN = dict(
    zip(
        ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"],
        range(20, 100, 10),
        strict=True,
    )
)
TENS_KO = dict(
    zip(
        ["열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔"],
        range(10, 100, 10),
        strict=True,
    )
)


def number_words(words: list[str]) -> str:
    return "(?:" + "|".join(sorted(words, key=len, reverse=True)) + ")"


ONES_EN = number_words(
    [w for w, v in SMALL_NUMBERS.items() if w.isascii() and 1 <= v <= 9]
)
ONES_KO = number_words(
    [w for w, v in SMALL_NUMBERS.items() if not w.isascii() and 1 <= v <= 9]
)
NUMBER = rf"(?:{N}|{number_words(list(TENS_EN))}(?:[ -]{ONES_EN})?|{number_words(list(TENS_KO))}(?: ?{ONES_KO})?|{number_words(list(SMALL_NUMBERS))})"
UNIT = r"(?:개|장|알|칸)"
QUANTITY = rf"{NUMBER}(?:\s*{UNIT})?"
CHOICES = r"(?:또는|혹은|이나|나|,|or)"
RANGE = r"(?:에서|부터|~부터|~|to)"
AMOUNTS = (
    rf"{QUANTITY}(?:(?:\s*{CHOICES}\s*{QUANTITY})+|\s*{RANGE}\s*{QUANTITY}(?:까지)?)?"
)
COUNT = rf"(?P<n>{NUMBER})"
ITEM = rf"(?P<item>{WORD})"
PLACE = rf"(?P<place>{WORD})"
KO_PLAYER = r"(?:플레이어|참가자)"
KO_TURN = r"(?:한\s*번에|자기\s*차례에|자신의\s*차례에|매\s*차례)"
EN_TURN = r"(?:(?:on (?:your|their) turn|each turn),? )?"
RESOURCE_UNIT = r"(?:개|장|알)"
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
        rf"{KO_PLAYER}\s*{COUNT}\s*명(?:이|은)\s*(?P<first>{NUMBER})\s*번부터\s*(?:차례대로|번갈아|번호 순서로)\s*(?:행동|진행)한다",
        rf"{COUNT} (?:players|participants) take turns in (?:numerical )?order,? starting with player (?P<first>{NUMBER})",
    ],
    "player_count": [
        rf"{KO_PLAYER}(?:는|가)\s*{COUNT}\s*명이다",
        rf"there (?:are|is) {COUNT} (?:players?|participants?)",
    ],
    "turn_order": [
        rf"(?P<first>{NUMBER})\s*번부터 (?:번호 순서로|차례대로) 차례를 진행한다",
        rf"starting with player (?P<first>{NUMBER}), (?:players|participants) take turns in (?:numerical )?order",
    ],
    "pile": [
        rf"(?:공용\s*|공동\s*)?{PLACE}에(?:는)?\s*{ITEM}\s*{COUNT}\s*(?:개|장|알)(?:가|이)\s*있다",
        rf"(?:the )?{PLACE} (?:contains|holds|starts with) {COUNT} {ITEM}",
        rf"there (?:are|is) {COUNT} {ITEM} in (?:the )?{PLACE}",
    ],
    "take": [
        rf"{KO_TURN}\s*(?:{PLACE}에서\s*)?{ITEM}(?:을|를)?\s*(?P<amounts>{AMOUNTS})(?:씩)?\s*(?:가져간다|꺼낸다|제거한다)",
        rf"{EN_TURN}(?:take|remove) (?P<amounts>{AMOUNTS}) {ITEM}(?: from (?:the )?{PLACE})?(?: at a time| per turn)?",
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
        rf"(?P<origin>{WORD})의 {ITEM} {COUNT}\s*{RESOURCE_UNIT}(?:를|을) (?P<target>{WORD})(?:으로|로) (?:옮긴다|보낸다)",
        rf"{EN_TURN}(?:move|transfer) {COUNT} {ITEM} from (?:the )?(?P<origin>{WORD}) to (?:the )?(?P<target>{WORD})",
    ],
    "holding": [
        rf"각 {KO_PLAYER}(?:는|가) {ITEM} {COUNT}\s*{RESOURCE_UNIT}(?:로|으로) 시작한다",
        rf"each (?:player|participant) (?:starts|begins) with {COUNT} {ITEM}",
    ],
    "holding_bounds": [
        rf"한 {KO_PLAYER}가 보유할 수 있는 {ITEM}(?:은|는) (?P<low>{NUMBER})\s*{RESOURCE_UNIT}부터 (?P<high>{NUMBER})\s*{RESOURCE_UNIT}까지다",
        rf"a (?:player|participant) (?:may|can) hold between (?P<low>{NUMBER}) and (?P<high>{NUMBER}) {ITEM}",
    ],
    "reject_bounds": [
        r"범위를 벗어나는 행동은 (?:허용되지 않는다|할 수 없다)",
        r"(?:a move|an action) outside these limits is (?:illegal|not allowed)",
    ],
    "gain": [
        rf"{KO_TURN} {ITEM} {COUNT}\s*{RESOURCE_UNIT}(?:를|을) (?:얻는다|받는다|획득한다)",
        rf"{EN_TURN}(?:gain|receive|collect) {COUNT} {ITEM}",
    ],
    "spend": [
        rf"{KO_TURN} {ITEM} {COUNT}\s*{RESOURCE_UNIT}(?:를|을) (?:소비한다|지불한다|쓴다)",
        rf"{EN_TURN}(?:spend|pay) {COUNT} {ITEM}",
    ],
    "holding_wins": [
        rf"{ITEM}(?:를|을) {COUNT}\s*{RESOURCE_UNIT} (?P<op>이상|이하|미만|초과) 보유한 {KO_PLAYER}(?:가|는) (?:승리한다|이긴다)",
        rf"a (?:player|participant) holding (?P<op>at least|at most|more than|less than|exactly) {COUNT} {ITEM} wins",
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
        return parse_count(self.values[key])

    def amounts(self) -> tuple[int, ...]:
        raw = self.values["amounts"]
        if (self.kind == "take" and "칸" in raw) or (
            self.kind == "advance" and re.search(r"개|장|알", raw)
        ):
            raise Review(self, "자원 수량과 트랙 칸 수의 단위를 확인하세요.")
        numbers = [parse_count(n) for n in re.findall(NUMBER, raw)]
        if re.search(RANGE, raw):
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


class Clarification(Review):
    """A missing designer decision with explicit, independently compilable alternatives."""

    def __init__(
        self, clause: Clause, missing: str, question: str, choices: tuple[str, ...]
    ):
        super().__init__(clause, missing)
        self.question = question
        self.choices = choices


def parse_count(value: str) -> int:
    if value.isascii() and value.isdigit():
        return int(value)
    if value in SMALL_NUMBERS:
        return SMALL_NUMBERS[value]
    for stem, tens in (TENS_EN if value.isascii() else TENS_KO).items():
        if value.startswith(stem):
            suffix = value[len(stem) :].lstrip(" -")
            return tens + (SMALL_NUMBERS[suffix] if suffix else 0)
    raise ValueError("지원하지 않는 수량 표현입니다.")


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
                    Clause(
                        kind,
                        {k: v for k, v in match.groupdict().items() if v is not None},
                        value,
                        start,
                        start + len(value),
                    )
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

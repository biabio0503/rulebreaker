"""Read an event predicate and its consequence independently, then compile their product."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from typing import Any

from rulebreak.engine import Move

from .board_language import NUMBER, OPS, WORD, Clause, Review
from .board_model import Board, write

COUNT = f"(?P<n>{NUMBER})"
SUBJECT = f"(?P<subject>{WORD})"
OBJECT = f"(?P<object>{WORD})"
EN_OP = "(?P<op>at least|at most|exactly|more than|less than)"
KO_OP = "(?P<op>이상|이하|초과|미만)"
# Named event participants are arguments, not keywords. Quotes delimit arbitrary
# compound names; capitalized names retain their original spelling and source span.
NAMED = (
    rf'(?:"[^".,;]{{1,64}}"|(?-i:[A-Z][a-zA-Z-]*(?: [A-Z][a-zA-Z-]*){{1,3}})|{WORD})'
)
CAUSE = rf"(?P<subject>{NAMED})"
DISCARDED = rf"(?P<object>{NAMED})"
ARTICLE = r"(?:(?:the|a|an) )?"
DIRECTIVE = rf"{CAUSE}의 (?:지시|명령|효과)로"
KO_OBJECT = rf"{DISCARDED}(?:를|을)"
DISCARD = r"(?:discard|throw away)"
MANDATORY = r"(?:are forced to|are required to|must)"
CONDITIONS = {
    "count": [
        rf"(?:a|an|the) {SUBJECT} (?:with|contains|has) {EN_OP} {COUNT} {OBJECT}",
        rf"{SUBJECT}에 {OBJECT}(?:가|이) {COUNT}\s*(?:개|장|알) {KO_OP}(?:이|라)?",
    ],
    "landing": [
        rf"(?:the|your) last {OBJECT} (?:lands|arrives) in (?P<owner>your own|an opposing) {SUBJECT}",
        rf"마지막 {OBJECT}(?:이|가) (?P<owner>자기|상대) {SUBJECT}에 (?:들어가|도착하)",
    ],
    "discard": [
        rf"(?:the|a) {SUBJECT} (?:forces|requires) you to discard (?:the|a|an) {OBJECT}",
        rf"{SUBJECT}의 (?:효과|지시)로 {OBJECT}(?:을|를) (?:버리|폐기하)",
        rf"{ARTICLE}{CAUSE} (?:requires you to|forces you to|makes you) {DISCARD} {ARTICLE}{DISCARDED}",
        rf"you (?:are forced|required) to {DISCARD} {ARTICLE}{DISCARDED} by {ARTICLE}{CAUSE}",
        rf"you {MANDATORY} {DISCARD} {ARTICLE}{DISCARDED} (?:under orders from|at the direction of|because of) {ARTICLE}{CAUSE}",
        rf"(?:당신이 )?(?:{DIRECTIVE} {KO_OBJECT}) (?:버려야|폐기해야)",
        rf"(?:당신이 )?(?:{KO_OBJECT} {DIRECTIVE}) (?:버려야|폐기해야)",
    ],
}
EFFECTS = {
    "extra_turn": [
        r"(?:take another|gain an extra|get another) turn",
        r"(?:한 번 더 차례를 갖는다|추가 차례를 얻는다)",
    ],
    "eliminate": [
        r"(?:you are|is) eliminated from (?:the|this|that) round",
        r"(?:you are|you're) out of (?:the|this|that) round",
        r"(?:그|이번) 라운드에서 탈락한다",
    ],
    "points": [
        rf"(?:earn|earns|gain|gains|add) (?P<points>{NUMBER}) (?:extra |bonus )?points?(?: (?P<order>before|after) applying (?:its|the) (?:{WORD} )?multiplier)?",
        rf"(?:(?:{WORD} )?배수를 적용(?:한 (?P<after>뒤|후)|하기 (?P<before>전))(?:에)? )?(?P<points>{NUMBER})\s*점을 (?:더한다|얻는다|받는다)",
    ],
}


def atoms(text: str, table: dict[str, list[str]]) -> tuple[str, re.Match[str]] | None:
    for kind, forms in table.items():
        for form in forms:
            if match := re.fullmatch(form, text, re.IGNORECASE):
                return kind, match
    return None


def parse_conditional(sentence: str, start: int) -> Clause | None:
    """Match both sides in full. An unknown condition or effect disqualifies the rule."""
    divisions = [
        r"(?:if|when|whenever|every time) (?P<c>[^,]+), (?P<e>.+)",
        r"(?P<e>.+) (?:when|if|whenever|every time) (?P<c>.+)",
        r"(?P<c>.+?) (?:할 때|하는 경우)(?:에는|에|라면)?[,]? (?P<e>.+)",
        r"(?P<e>.+?), (?P<c>.+?) (?:하는 경우|할 때)",
        r"(?P<c>.+?)면,? (?P<e>.+)",
        r"(?P<c>(?:a|an|the) .+?) (?P<e>(?:earns|gains|is eliminated) .+)",
    ]
    surface = " ".join(sentence.split())
    for division in divisions:
        if match := re.fullmatch(division, surface, re.IGNORECASE):
            condition = atoms(match["c"], CONDITIONS)
            effect = atoms(match["e"], EFFECTS)
            if condition and effect:
                values = {"event": condition[0], "effect": effect[0]}
                for part in (condition[1], effect[1]):
                    values.update(
                        {
                            k: v.lower()
                            for k, v in part.groupdict().items()
                            if v is not None
                        }
                    )
                noun_spans: dict[str, tuple[int, int]] = {}
                if condition[0] == "discard":
                    # Each normalized character corresponds to one nonspace
                    # character or one whitespace run in the original clause.
                    chars = list(re.finditer(r"\S|\s+", sentence))
                    for name in ("subject", "object"):
                        lo, hi = condition[1].span(name)
                        if condition[1][name].startswith('"') and condition[1][
                            name
                        ].endswith('"'):
                            lo += 1
                            hi -= 1
                        left = chars[match.start("c") + lo].start()
                        right = chars[match.start("c") + hi - 1].end()
                        values[name] = sentence[left:right]
                        noun_spans[name] = (start + left, start + right)
                return Clause(
                    "conditional",
                    values,
                    sentence,
                    start,
                    start + len(sentence),
                    noun_spans,
                )
    return None


def category(*choices: str, labels: dict[str, str] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "type": "enum",
        "values": list(choices),
        "initial": choices[0],
    }
    if labels:
        result["labels"] = labels
    return result


def number(low: int, high: int, initial: int = 0) -> dict[str, Any]:
    return {"type": "int", "min": low, "max": high, "initial": initial}


def flag() -> dict[str, Any]:
    return {"type": "bool", "initial": False}


@dataclass
class Event:
    ident: str
    params: dict[str, dict[str, Any]]
    predicate: str
    sample: dict[str, int | str | bool]
    scope: str


def event(c: Clause) -> Event:
    subject, obj = c.values["subject"], c.values["object"]
    if c.values["event"] == "count":
        n = c.count()
        if n > 60:
            raise Review(
                c,
                "개수·배수·기본점수를 함께 열거할 수 있도록 기준 개수를 60 이하로 지정하세요.",
            )
        return Event(
            "score",
            {"count": number(0, n + 1)},
            f"count {OPS[c.values['op']]} {n}",
            {"count": n},
            f"‘{subject}’의 ‘{obj}’ 개수를 0~{n + 1}에서 검사합니다.",
        )
    if c.values["event"] == "landing":
        target = "own" if c.values["owner"] in ("자기", "your own") else "other"
        return Event(
            "land",
            {"last": flag(), "target": category("own", "other", "ordinary")},
            f"last and target == '{target}'",
            {"last": True, "target": target},
            f"‘{obj}’의 도착 관찰을 입력합니다. target은 ‘{subject}’의 소유자 또는 일반 위치를 구분합니다. 이동 경로의 합법성은 입력에 없습니다.",
        )
    return Event(
        "discard",
        {
            "forced": flag(),
            "cause": category("specified", "other", labels={"specified": subject}),
            "card": category("specified", "other", labels={"specified": obj}),
        },
        "forced and cause == 'specified' and card == 'specified'",
        {"forced": True, "cause": "specified", "card": "specified"},
        f"버림을 유발한 원인 ‘{subject}’, 대상 ‘{obj}’, 강제 여부를 따로 지정합니다. 사건 발생 전의 손패·발동 절차는 입력에 없습니다.",
    )


def consequence(
    c: Clause, e: Event, board: Board
) -> tuple[list[dict[str, Any]], str, str]:
    """Return guarded transition effects plus independent assertions for both branches."""
    kind = c.values["effect"]
    if kind == "extra_turn":
        board.state.update(extra_available=flag(), spent=flag())
        return (
            [write("extra_available", True, e.predicate)],
            "(extra_available or spent) and not (extra_available and spent)",
            "not extra_available and not spent",
        )
    if kind == "eliminate":
        board.state["eliminated"] = flag()
        return [write("eliminated", True, e.predicate)], "eliminated", "not eliminated"
    n = c.count("points")
    order = c.values.get("order") or (
        "after" if "after" in c.values else "before" if "before" in c.values else ""
    )
    board.reward_bounds = (-15, 15 + 3 * n)
    if not order:
        return [{"add_reward": n, "if": e.predicate}], f"reward == {n}", "reward == 0"
    if len(e.params) > 2:
        raise Review(
            c,
            "이 조건과 점수 배수를 함께 표현하려면 한 행동에 네 개를 초과하는 입력이 필요합니다.",
        )
    e.params.update(subtotal=number(-5, 5), factor=number(0, 3))
    e.sample.update(subtotal=2, factor=2)
    e.scope += " 기본점수 −5~5와 배수 0~3을 검사합니다."
    # The DSL permits bounded addition. Specialize each input factor into repeated sums.
    effects: list[dict[str, Any]] = []
    matched = []
    missed = []
    for factor in range(4):
        total = " + ".join(["subtotal"] * factor) or "0"
        observed = " + ".join(["obs_subtotal"] * factor) or "0"
        extra = n if order == "after" else n * factor
        effects.append({"add_reward": total, "if": f"factor == {factor}"})
        effects.append(
            {"add_reward": extra, "if": f"factor == {factor} and ({e.predicate})"}
        )
        matched.append(f"(obs_factor == {factor} and reward == {observed} + {extra})")
        missed.append(f"(obs_factor == {factor} and reward == {observed})")
    return effects, " or ".join(matched), " or ".join(missed)


def conditional_contract(c: Clause) -> Board:
    e = event(c)
    board = Board(["p1"])
    board.state["resolved"] = flag()
    effects, on_match, on_miss = consequence(c, e, board)
    if e.ident == "discard":
        board.state["discarded"] = flag()
        effects.append(write("discarded", True))
    effects.append(write("resolved", True))
    for key, domain in e.params.items():
        board.state["obs_" + key] = copy.deepcopy(domain)
        effects.append(write("obs_" + key, key))
    board.action(c, e.ident, "p1", "not resolved", effects)
    board.actions[0]["params"] = e.params
    if e.ident == "discard":
        for param, noun in (("cause", "subject"), ("card", "object")):
            board.mappings.append(
                (*c.noun_spans[noun], f"actions[0].params.{param}.labels.specified")
            )
    observed = re.sub(
        r"\b[a-z_]+\b",
        lambda m: "obs_" + m[0] if m[0] in e.params else m[0],
        e.predicate,
    )
    board.check(
        c,
        f"not resolved or ((not ({observed}) or ({on_match})) and (({observed}) or ({on_miss})))",
    )
    board.example_moves = [Move("p1", e.ident, tuple(e.sample.items()))]
    if c.values["effect"] == "extra_turn":
        board.action(
            c,
            "use_extra_turn",
            "p1",
            "resolved and extra_available",
            [write("extra_available", False), write("spent", True)],
        )
        board.example_moves.append(Move("p1", "use_extra_turn"))
        board.terminal = "resolved and not extra_available"
    else:
        board.terminal = "resolved"
    board.map(c, "terminal")
    board.description = (
        "한 사건이 이 조건에서 일으키는 효과를 검증하는 국소 모델입니다. "
        + e.scope
        + " 종료는 이 관찰의 완료를 뜻합니다."
    )
    return board

"""Bind resource action roles to declarations before compiling the finite position.

Locations, counted objects and verbs are parsed independently. A phrase that is not
consumed, or a reference that has multiple antecedents, cannot introduce an action.
"""

from __future__ import annotations

import re
from dataclasses import replace

from .board_language import AMOUNTS, NUMBER, Clarification, Clause, Review
from .board_model import noun

EN_NAME = r"[a-z][a-z'-]{0,29}"
KO_NAME = r"[가-힣]{1,30}"
# Unquoted multiword names take an attributive modifier. Quotation explicitly
# marks an arbitrary compound as a name instead of swallowing a trailing rule.
ATTR_EN = r"(?:red|blue|green|black|white|yellow|orange|purple|silver|gold|amber|wooden|oak|iron|stone|small|large|shared|central)"
ATTR_KO = (
    r"(?:빨간|파란|초록|검은|하얀|노란|주황|보라|은색|금색|나무|작은|큰|공용|중앙)"
)
EN = rf'(?:{ATTR_EN} {EN_NAME}|{EN_NAME}|"[a-z][a-z -]{{0,58}}")'
KO = rf'(?:{ATTR_KO} {KO_NAME}|{KO_NAME}|"[가-힣][가-힣 ]{{0,58}}")'
PLACE_EN, ITEM_EN = rf"(?P<place>{EN})", rf"(?P<item>{EN})"
PLACE_KO, ITEM_KO = rf"(?P<place>{KO})", rf"(?P<item>{KO})"
COUNT = rf"(?P<n>{NUMBER})"
SETUP = [
    rf"(?:at setup|during setup|to set up|initially|at the start),? (?:put|place|set) {COUNT} {ITEM_EN} (?:in|into|on) (?:the |a |an )?{PLACE_EN}",
    rf"(?:the |a |an )?{PLACE_EN} (?:initially |originally )?(?:contains|holds|starts with) {COUNT} {ITEM_EN}",
    rf"(?:준비할 때|준비 단계에서|처음에는|시작할 때),? {PLACE_KO}에 {ITEM_KO}(?:을|를)? {COUNT}\s*(?:개|장|알)(?:을|를)? (?:놓는다|넣는다|둔다)",
    rf"{PLACE_KO}에(?:는)? {ITEM_KO}(?:이|가)? {COUNT}\s*(?:개|장|알)(?:가|이) (?:있다|놓여 있다|들어 있다)",
]
SELECTIONS = [
    r'for rule (?P<idx>[1-9][0-9]*), its source is "(?P<place>[^"]+)" and its resource is "(?P<item>[^"]+)"',
    r'(?P<idx>[1-9][0-9]*)번 문장의 출발지는 "(?P<place>[^"]+)"이고 자원은 "(?P<item>[^"]+)"이다',
]
SETUP_PATTERNS = tuple(re.compile(p) for p in SETUP)
SELECTION_PATTERNS = tuple(re.compile(p) for p in SELECTIONS)


def surface(c: Clause) -> str:
    return " ".join(c.text.lower().split())


def recognize(c: Clause, patterns: tuple[re.Pattern[str], ...], kind: str) -> Clause:
    for pattern in patterns:
        if match := pattern.fullmatch(surface(c)):
            return replace(
                c,
                kind=kind,
                values={k: v.strip('"') for k, v in match.groupdict().items()},
            )
    return c


def alternatives(names: set[str]) -> str:
    return (
        "(?:"
        + "|".join(re.escape(s) for s in sorted(names, key=lambda s: (-len(s), s)))
        + ")"
    )


def choice_sentence(number: int, place: str, item: str, english: bool) -> str:
    if english:
        return (
            f'For rule {number}, its source is "{place}" and its resource is "{item}".'
        )
    return f'{number}번 문장의 출발지는 "{place}"이고 자원은 "{item}"이다.'


def resolve_action(
    c: Clause,
    number: int,
    declarations: list[Clause],
    selection: Clause | None,
) -> Clause | None:
    english = c.text.isascii()
    places = {d.values["place"] for d in declarations}
    items = {noun(d.values["item"]) for d in declarations}
    forms = items | {d.values["item"] for d in declarations}
    # Accept a plural on an action when its declaration used a singular.
    if english:
        forms.update(x + "s" for x in items)
    loc = rf'(?:"{alternatives(places)}"|{alternatives(places)})'
    obj = rf'(?:"{alternatives(forms)}"|{alternatives(forms)})'
    text = surface(c)
    if english:
        text = re.sub(r"^(?:on (?:your|their) turn|each turn|per turn),? ", "", text)
        determiner = r"(?:the |a |an )?"
        roles = {
            "origin": rf"(?:from|out of) {determiner}(?P<v>{loc})",
            "target": rf"(?:to|into|onto) {determiner}(?P<v>{loc})",
            "verb": r"(?:you (?:can |may )?)?(?P<v>take|remove|withdraw|transfer|move|shift)",
            "amounts": rf"(?:either )?(?P<v>{AMOUNTS})",
            "item": rf"(?:of (?:the )?)?(?P<v>{obj}|them|it)",
        }
    else:
        text = re.sub(
            r"^(?:자기 차례에|자신의 차례에|한 번에|매 차례|차례마다),? ", "", text
        )
        roles = {
            "origin": rf"(?P<v>{loc})(?:에서|로부터|으로부터)",
            "target": rf"(?P<v>{loc})(?:으로|로|에)",
            "verb": r"(?P<v>꺼낸다|가져간다|제거한다|옮긴다|보낸다|이동시킨다)",
            "amounts": rf"(?P<v>{AMOUNTS})(?:씩)?(?:를|을)?",
            "item": rf"(?P<v>{obj}|그중|이들 중|그것)(?:를|을)?",
        }
    values: dict[str, str] = {}
    remaining = text
    while remaining:
        for role, pattern in roles.items():
            if role in values:
                continue
            if match := re.match(rf"(?:{pattern})(?=$|[, ])", remaining):
                values[role] = match["v"].strip('"')
                remaining = remaining[match.end() :]
                if remaining:
                    delimiter = re.match(r",? +", remaining)
                    if not delimiter:
                        return None
                    remaining = remaining[delimiter.end() :]
                break
        else:
            return None
    if not {"verb", "amounts", "item"} <= values.keys():
        return None
    transfer = values["verb"] in {
        "move",
        "transfer",
        "shift",
        "옮긴다",
        "보낸다",
        "이동시킨다",
    }
    if transfer != ("target" in values):
        return None
    named = values["item"] not in {"them", "it", "그중", "이들 중", "그것"}
    pairs = {
        (d.values["place"], noun(d.values["item"]))
        for d in declarations
        if named or d.end <= c.start
    }
    options = sorted(
        (place, item)
        for place, item in pairs
        if ("origin" not in values or values["origin"] == place)
        and (not named or noun(values["item"]) == item)
        and (
            not transfer
            or (values["target"], item) in pairs
            and values["target"] != place
        )
    )
    if selection:
        pair = selection.values["place"], selection.values["item"]
        if len(options) < 2 or pair not in options:
            raise Review(
                selection, "이 확인 문장은 원래 행동의 선택지와 일치하지 않습니다."
            )
        options = [pair]
    if len(options) > 1:
        question = (
            f"Which source and resource does rule {number} refer to?"
            if english
            else f"{number}번 문장에서 어떤 장소의 어떤 자원을 사용하나요?"
        )
        raise Clarification(
            c,
            question,
            question,
            tuple(choice_sentence(number, p, i, english) for p, i in options),
        )
    if not options:
        return None
    place, item = options[0]
    if transfer:
        quantity = re.fullmatch(rf"({NUMBER})(?:\s*(?:개|장|알))?", values["amounts"])
        if not quantity:
            return None
        args = {
            "item": item,
            "origin": place,
            "target": values["target"],
            "n": quantity[1],
        }
    else:
        args = {"item": item, "place": place, "amounts": values["amounts"]}
    return replace(
        c,
        kind="transfer" if transfer else "take",
        values=args,
        clarification_spans=((selection.start, selection.end),) if selection else (),
    )


def triggered_reward(
    c: Clause, number: int, declarations: list[Clause], answer: Clause | None
) -> Clause | None:
    """Resolve the trigger against the same object/quantity roles used by an action."""
    text = surface(c)
    points_en = (
        rf"(?:you )?(?:gain|earn|score|receive) (?P<points>{NUMBER}) (?:bonus )?points?"
    )
    points_ko = rf"(?P<points>{NUMBER})\s*점(?:을)? (?:얻는다|받는다|획득한다)"
    if c.text.isascii():
        forward = rf"(?:whenever|when|if|every time) (?P<event>.+?), {points_en}"
        backward = rf"{points_en} (?:whenever|when|if|every time) (?P<event>.+)"
        match = re.fullmatch(forward, text) or re.fullmatch(backward, text)
        action_text = match["event"] if match else ""
    else:
        match = re.fullmatch(
            rf"(?P<event>.+?) (?P<verb>꺼낼|가져갈|제거할) 때마다,? {points_ko}", text
        )
        action_text = ""
        if match:
            verb = {"꺼낼": "꺼낸다", "가져갈": "가져간다", "제거할": "제거한다"}[
                match["verb"]
            ]
            action_text = f"{match['event']} {verb}"
    if not match:
        return None
    action = resolve_action(replace(c, text=action_text), number, declarations, answer)
    if not action or action.kind != "take":
        return None
    return replace(
        action,
        text=c.text,
        kind="take_reward",
        values={**action.values, "points": match["points"]},
    )


def empty_threshold(c: Clause, declarations: list[Clause]) -> Clause | None:
    places = {d.values["place"] for d in declarations}
    loc = alternatives(places)
    end = r"(?:the game ends|end the game)"
    condition = rf"(?:the )?(?P<place>{loc}) (?:is|becomes) empty"
    for pattern in (
        rf"{end} (?:when|once|if) {condition}",
        rf"(?:when|once|if) {condition},? {end}",
        rf"(?P<place>{loc})(?:이|가) 비면 게임이 끝난다",
    ):
        if match := re.fullmatch(pattern, surface(c)):
            resources = {
                noun(d.values["item"])
                for d in declarations
                if d.values["place"] == match["place"]
            }
            if len(resources) != 1:
                raise Review(
                    c,
                    "이 장소에 여러 자원이 있습니다. 빈 장소의 각 자원 조건을 확인하세요.",
                )
            return replace(
                c,
                kind="threshold_end",
                values={
                    "place": match["place"],
                    "item": resources.pop(),
                    "op": "exactly",
                    "n": "0",
                },
            )
    return None


def ground_document(clauses: list[Clause]) -> list[Clause]:
    """Resolve declarations, complete argument frames and optional designer selections."""
    declarations = []
    answers = {}
    for i, clause in enumerate(clauses):
        if clause.kind == "unparsed":
            clause = recognize(clause, SETUP_PATTERNS, "pile")
            if clause.kind == "unparsed":
                clause = recognize(clause, SELECTION_PATTERNS, "selection")
            clauses[i] = clause
        if clause.kind == "pile":
            declarations.append(clause)
        if clause.kind == "selection":
            key = int(clause.values["idx"])
            if key in answers:
                raise Review(clause, "같은 문장에 대한 확인이 중복됩니다.")
            answers[key] = clause
    output, unknown = [], []
    pending: list[Clarification] = []
    for number, c in enumerate(clauses, 1):
        if c.kind == "selection":
            continue
        answer = answers.pop(number, None)
        if answer and not declarations:
            raise Review(answer, "이 확인은 선언된 자원의 이동에만 적용할 수 있습니다.")
        if declarations and (c.kind in {"unparsed", "take", "transfer"} or answer):
            try:
                action = resolve_action(c, number, declarations, answer)
                if not action and c.kind == "unparsed":
                    action = triggered_reward(c, number, declarations, answer)
            except Clarification as question:
                pending.append(question)
                continue
            if action:
                c = action
            elif answer:
                raise Review(answer, "이 확인은 원래 행동에 적용되지 않습니다.")
            elif c.kind == "unparsed":
                c = empty_threshold(c, declarations) or c
        if c.kind == "unparsed":
            unknown.append(f"«{c.text}»")
        output.append(c)
    if answers:
        raise Review(
            next(iter(answers.values())), "선택한 원문 문장 번호를 확인하세요."
        )
    if unknown:
        raise ValueError("지원하지 않는 규칙 문장이 있습니다. " + " / ".join(unknown))
    if pending:
        raise pending[0]
    return output

"""Compile one bounded numeric register from independently sourced declarations and choices."""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass, replace

from .board_grounding import EN, KO, surface
from .board_language import (
    AMOUNTS,
    NUMBER,
    OPS,
    Clarification,
    Clause,
    Review,
    parse_count,
)
from .board_model import COMPARE, Board, integer, single, write


@dataclass(frozen=True)
class Domain:
    clause: Clause
    name: str
    lo: int
    hi: int


BOUNDS = (
    rf"(?:the )?(?P<name>{EN}) (?:ranges from|can range from) (?P<lo>{NUMBER}) to (?P<hi>{NUMBER})",
    rf"(?P<name>{KO})의 범위는 (?P<lo>{NUMBER})부터 (?P<hi>{NUMBER})까지(?:다|이다)",
)

EN_CHANGE = {
    "raise": 1,
    "increase": 1,
    "add": 1,
    "lower": -1,
    "decrease": -1,
    "subtract": -1,
}
KO_CHANGE = {
    "높인다": 1,
    "늘린다": 1,
    "올린다": 1,
    "더한다": 1,
    "낮춘다": -1,
    "줄인다": -1,
    "내린다": -1,
    "뺀다": -1,
}
BOUNDARIES = {
    "reject": ("Reject moves outside the range.", "범위를 벗어나는 행동은 할 수 없다."),
    "clamp": (
        "Stop at the nearest boundary on an overshoot.",
        "범위를 넘는 행동은 가까운 경계에서 멈춘다.",
    ),
}


def read_domain(c: Clause) -> Domain | None:
    for form in BOUNDS:
        if m := re.fullmatch(form, surface(c)):
            lo, hi = parse_count(m["lo"]), parse_count(m["hi"])
            if not lo <= hi <= 128:
                raise Review(c, "최소·최대가 오름차순인 0~128 범위를 명시하세요.")
            return Domain(c, m["name"].strip('"'), lo, hi)
    return None


def initial_anchor(c: Clause) -> Domain | None:
    # The interval here bounds the inference experiment. It never restricts a
    # modeled transition: any edge leaving it makes the result inconclusive.
    for form in (
        rf"(?:the )?(?P<name>{EN}) (?:starts at|begins at|is initially) (?P<n>{NUMBER})",
        rf"(?P<name>{KO})(?:은|는) (?P<n>{NUMBER})에서 시작한다",
    ):
        if m := re.fullmatch(form, surface(c)):
            name = m["name"].strip('"')
            if name not in {"it", "그 값"}:
                return Domain(c, name, -128, 128)
    return None


def classify(c: Clause, d: Domain) -> Clause | None:
    text = surface(c)
    name = re.escape(d.name)
    subject = rf'(?:(?:the )?(?:"{name}"|{name})|it)'
    ko = rf'(?:"{name}"|{name}|그 값)'
    for kind, forms in {
        "initial": (
            rf"{subject} (?:starts at|begins at|is initially) (?P<n>{NUMBER})",
            rf"{ko}(?:은|는) (?P<n>{NUMBER})에서 시작한다",
        ),
        "change": (
            rf"(?:on your turn,? |each turn,? )?(?:you (?:may |can )?)?(?P<verb>raise|increase|lower|decrease) {subject} by (?P<amounts>{AMOUNTS})",
            rf"(?P<verb>add) (?P<amounts>{AMOUNTS}) to {subject}",
            rf"(?P<verb>subtract) (?P<amounts>{AMOUNTS}) from {subject}",
            rf"(?:자기 차례에 )?{ko}(?:을|를) (?P<amounts>{AMOUNTS})만큼 (?P<verb>높인다|늘린다|올린다|낮춘다|줄인다|내린다)",
            rf"{ko}에(?:서)? (?P<amounts>{AMOUNTS})(?:을|를) (?P<verb>더한다|뺀다)",
        ),
        "terminal": (
            rf"(?:the game ends|end the game) (?:if|when|once) {subject} (?:is|reaches) (?:(?P<op>at least|at most|more than|less than|exactly) )?(?P<n>{NUMBER})",
            rf"{ko}(?:이|가) (?:(?P<exact>정확히) )?(?P<n>{NUMBER})(?: (?P<op>이상|이하|미만|초과))?(?:이?면|에 도달하면) 게임이 끝난다",
        ),
    }.items():
        for form in forms:
            if match := re.fullmatch(form, text):
                values = {k: v for k, v in match.groupdict().items() if v is not None}
                if "exact" in values and "op" in values:
                    raise Review(c, "종료 판정에 사용할 비교 조건을 하나로 정하세요.")
                return replace(c, kind=kind, values=values)
    for kind, forms in BOUNDARIES.items():
        if (
            text in {s[:-1].lower() for s in forms}
            or kind == "reject"
            and c.kind == "reject_bounds"
        ):
            return replace(c, kind=kind)
    return None


def explore_values(
    initial: int, lo: int, hi: int, deltas: dict[int, Clause], end: Clause | None
) -> set[int] | None:
    """Return complete pre-terminal closure or None at the first escaping edge."""
    compare = COMPARE[OPS[end.values.get("op", "exactly")]] if end else operator.eq
    todo = [initial]
    seen = {initial}
    while todo:
        x = todo.pop()
        if end and compare(x, end.count()):
            continue
        for delta in deltas:
            y = x + delta
            if not lo <= y <= hi:
                return None
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return seen


def counter_position(clauses: list[Clause]) -> Board | None:
    """Build the rules only if each clause contributes to this numeric position."""
    domains = [d for c in clauses if (d := read_domain(c))]
    explicit = bool(domains)
    if not explicit:
        domains = [d for c in clauses if (d := initial_anchor(c))]
        if not domains:
            return None
    if len(domains) != 1:
        raise Review(
            domains[1].clause,
            "여러 수치 변수의 결합 국면은 이 변환기가 해석할 수 없습니다.",
        )
    d = domains[0]
    rules = []
    for c in clauses:
        if explicit and c is d.clause:
            continue
        rule = classify(c, d)
        if rule is None:
            if not explicit:
                return None
            raise Review(c, "이 문장의 행동·조건을 수치 변수에 연결할 수 없습니다.")
        rules.append(rule)
    initial = single(rules, {"initial"}, "초기값을 한 번만 지정하세요.", required=False)
    end = single(rules, {"terminal"}, "종료 조건을 하나로 지정하세요.", required=False)
    policy = single(
        rules,
        {"clamp", "reject"},
        "경계 처리 방식을 하나로 지정하세요.",
        required=False,
    )
    deltas: dict[int, Clause] = {}
    for c in rules:
        if c.kind == "change":
            sign = {**EN_CHANGE, **KO_CHANGE}[c.values["verb"]]
            for amount in c.amounts():
                if sign * amount in deltas:
                    raise Review(
                        c, "같은 변화량을 서로 다른 행동으로 구별할 정보가 필요합니다."
                    )
                deltas[sign * amount] = c
    if not deltas:
        raise Review(d.clause, "누가 어떤 행동으로 값을 얼마나 바꾸는지 명시하세요.")
    english = d.clause.text.isascii()
    if initial is None:
        subject = d.name if " " not in d.name else f'"{d.name}"'
        questions = (
            tuple(
                f"{subject} starts at {n}."
                if english
                else f"{subject}는 {n}에서 시작한다."
                for n in range(d.lo, d.hi + 1)
            )
            if d.hi - d.lo < 16
            else ()
        )
        question = (
            f"What is the initial value of {d.name} ({d.lo}–{d.hi})?"
            if english
            else f"{d.name}의 초기값은 {d.lo}~{d.hi} 중 얼마인가요?"
        )
        raise Clarification(d.clause, question, question, questions)
    start = initial.count()
    if not d.lo <= start <= d.hi:
        raise Review(initial, "초기값이 명시된 범위를 벗어납니다.")
    closure = explore_values(start, d.lo, d.hi, deltas, end)
    if not explicit:
        if policy or closure is None:
            question = (
                f"What numeric range should {d.name} use, and what happens outside it?"
                if english
                else f"{d.name}의 허용 범위와 범위를 넘는 행동의 처리 방식은 무엇인가요?"
            )
            raise Clarification(d.clause, question, question, ())
        d = replace(d, lo=min(closure), hi=max(closure))
    if policy is None and closure is None:
        question = (
            "Is a move outside the range rejected, or does it stop at the boundary?"
            if english
            else "범위를 넘는 수는 거부하나요, 가장 가까운 경계에 멈추나요?"
        )
        idx = 0 if english else 1
        raise Clarification(
            d.clause,
            question,
            question,
            tuple(forms[idx] for forms in BOUNDARIES.values()),
        )
    board = Board(["p1"])
    board.state["level"] = {**integer(start, d.hi), "min": d.lo}
    board.map(initial, "state.level.initial")
    if explicit:
        board.map(d.clause, "state.level.min")
        board.map(d.clause, "state.level.max")
        board.check(d.clause, f"level >= {d.lo} and level <= {d.hi}")
    else:
        for rule in rules:
            board.map(rule, "state.level.min")
            board.map(rule, "state.level.max")
        board.description = f"시작값과 모든 행동·종료 조건을 실행해 도달 가능한 수치 범위 {d.lo}~{d.hi}를 구했습니다."
    if end:
        board.terminal = f"level {OPS[end.values.get('op', 'exactly')]} {end.count()}"
        board.map(end, "terminal")
    for delta, c in deltas.items():
        op = "+" if delta > 0 else "-"
        after = f"level {op} {abs(delta)}"
        bound = d.hi if delta > 0 else d.lo
        within = f"{after} {'<=' if delta > 0 else '>='} {bound}"
        ident = f"{'raise' if delta > 0 else 'lower'}_{abs(delta)}"
        variants: list[tuple[str, str, int | str]] = [(ident, within, after)]
        if policy and policy.kind == "clamp":
            variants.append((ident + "_stop", f"not ({within})", bound))
        for action, guard, target in variants:
            if policy:
                board.map(policy, f"actions[{len(board.actions)}].guard")
            board.action(c, action, "p1", guard, [write("level", target)])
    return board

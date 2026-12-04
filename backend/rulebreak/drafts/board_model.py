"""Compile checked prose clauses into a finite model with traceable source spans."""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from typing import Any

from rulebreak.engine import Move

from .board_language import OPS, Clarification, Clause, Review

TRACK = {"start", "goal", "advance", "exact", "clamp", "finish", "finish_wins"}
PILE = {
    "pile",
    "take",
    "transfer",
    "guard_stock",
    "take_reward",
    "last",
    "last_wins",
    "threshold_end",
    "invariant",
}
HOLDINGS = {
    "holding",
    "holding_bounds",
    "reject_bounds",
    "gain",
    "spend",
    "holding_wins",
}
COMPARE = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
}


def noun(word: str) -> str:
    # In English the ending clause can use 'stone' where the initial count uses 'stones'.
    if word.isascii() and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def integer(initial: int, maximum: int, *, shared: bool = True) -> dict[str, Any]:
    return {
        "type": "int",
        "min": 0,
        "max": maximum,
        "initial": initial,
        "scope": "shared" if shared else "actor",
    }


def enum(initial: str, values: list[str]) -> dict[str, Any]:
    return {
        "type": "enum",
        "values": list(values),
        "initial": initial,
        "scope": "shared",
    }


def write(
    name: str, value: int | str | bool, condition: str | None = None
) -> dict[str, Any]:
    result: dict[str, Any] = {"set": name, "value": value}
    if condition:
        result["if"] = condition
    return result


def single(
    clauses: list[Clause], kinds: set[str], reason: str, *, required: bool = True
) -> Clause | None:
    matches = [c for c in clauses if c.kind in kinds]
    if len(matches) > 1:
        raise Review(matches[1], "같은 역할의 조건이 여러 개입니다. " + reason)
    if not matches and required:
        raise ValueError(reason)
    return matches[0] if matches else None


@dataclass
class Board:
    actors: list[str]
    state: dict[str, dict[str, Any]] = field(default_factory=dict)
    actions: list[dict[str, Any]] = field(default_factory=list)
    invariants: list[str] = field(default_factory=list)
    mappings: list[tuple[int, int, str]] = field(default_factory=list)
    terminal: str | bool = False
    example_moves: list[Move] = field(default_factory=list)
    description: str = ""
    reward_bounds: tuple[int, int] = (0, 0)

    def map(self, clause: Clause, path: str) -> None:
        self.mappings.append((clause.start, clause.end, path))
        self.mappings.extend((a, b, path) for a, b in clause.clarification_spans)

    def check(self, clause: Clause, condition: str) -> None:
        self.map(clause, f"invariants[{len(self.invariants)}]")
        self.invariants.append(condition)

    def action(
        self,
        clause: Clause,
        ident: str,
        actor: str,
        guard: str,
        effects: list[dict[str, Any]],
    ) -> None:
        if len(self.actors) > 1:
            ident += "_" + actor
            guard = f"turn == '{actor}' and ({guard})"
            next_actor = self.actors[(self.actors.index(actor) + 1) % len(self.actors)]
            effects.append(write("turn", f"'{next_actor}'"))
        if any(a["id"] == ident for a in self.actions):
            raise Review(
                clause, "같은 상태 변경이 중복됩니다. 행동을 한 번만 선언하세요."
            )
        if len(self.actions) == 32:
            raise Review(clause, "행위자를 포함해 최대 32개 행동을 선언할 수 있습니다.")
        self.map(clause, f"actions[{len(self.actions)}]")
        self.actions.append(
            {"id": ident, "actors": [actor], "guard": guard, "effects": effects}
        )

    def model(self) -> dict[str, Any]:
        zero = {"min": 0, "max": 0, "initial": 0}
        return {
            "schema_version": 1,
            "id": "board-position",
            "actors": self.actors,
            "state": self.state,
            "actions": self.actions,
            "terminal": self.terminal,
            "invariants": self.invariants,
            "reward": {
                "min": self.reward_bounds[0],
                "max": self.reward_bounds[1],
                "initial": 0,
            },
            "contribution": {"recorded": zero.copy()},
            "normal_actions": [a["id"] for a in self.actions],
        }


def build_track(board: Board, clauses: list[Clause]) -> None:
    start = single(clauses, {"start"}, "말의 시작 칸을 지정하세요.")
    goal = single(clauses, {"goal"}, "도착점의 칸 번호를 지정하세요.")
    movement = single(
        clauses, {"advance"}, "한 차례에 전진할 수 있는 칸 수를 지정하세요."
    )
    ending = single(
        clauses, {"finish", "finish_wins"}, "도착 시 종료 또는 승리 여부를 지정하세요."
    )
    assert start and goal and movement and ending
    if start.count() >= goal.count():
        raise Review(goal, "전진 국면에서는 도착점이 시작 칸보다 앞이어야 합니다.")
    amounts = movement.amounts()
    boundary = single(
        clauses,
        {"exact", "clamp"},
        "도착점을 넘는 이동을 거부할지 멈출지 명시하세요.",
        required=False,
    )
    if boundary is None and max(amounts) > 1:
        if movement.text.isascii():
            raise Clarification(
                movement,
                "The overshoot rule is missing.",
                "What happens when a move would pass the finish?",
                (
                    "A move past the finish is illegal.",
                    "Stop at the finish on an overshoot.",
                ),
            )
        raise Clarification(
            movement,
            "도착점을 넘는 이동의 처리 규칙이 필요합니다.",
            "말이 도착점을 넘는 수를 선택하면 어떻게 되나요?",
            ("도착점을 넘는 이동은 할 수 없다.", "도착점을 넘어가면 도착점에 멈춘다."),
        )
    board.state["position"] = integer(start.count(), goal.count(), shared=False)
    board.state["finished"] = {"type": "bool", "scope": "shared", "initial": False}
    board.map(start, "state.position.initial")
    board.map(goal, "state.position.max")
    board.check(goal, f"position >= {start.count()} and position <= {goal.count()}")
    if ending.kind == "finish_wins":
        board.state["winner"] = enum("none", ["none", *board.actors])
        board.map(ending, "state.winner")
    board.terminal = "finished"
    board.map(ending, "terminal")
    clamp = boundary is not None and boundary.kind == "clamp"
    for amount in amounts:
        target = f"position + {amount}"
        hit = f"{target} >= {goal.count()}"
        variants: list[tuple[str, str, str | int]] = [
            (f"advance_{amount}", f"{target} <= {goal.count()}", target)
        ]
        if clamp:
            variants.append(
                (f"advance_{amount}_stop", f"{target} > {goal.count()}", goal.count())
            )
        for ident, guard, destination in variants:
            for actor in board.actors:
                effects = [write("position", destination), write("finished", True, hit)]
                if "winner" in board.state:
                    effects.append(write("winner", f"'{actor}'", hit))
                if boundary:
                    board.map(boundary, f"actions[{len(board.actions)}].guard")
                board.action(movement, ident, actor, guard, effects)


@dataclass(frozen=True)
class Pile:
    ident: str
    place: str
    item: str
    initial: int
    declaration: Clause


def build_piles(board: Board, clauses: list[Clause]) -> None:
    piles: dict[tuple[str, str], Pile] = {}
    for c in clauses:
        if c.kind == "pile":
            place, item = c.values["place"], noun(c.values["item"])
            if (place, item) in piles:
                raise Review(c, "이 장소와 자원의 초기 수량이 중복됩니다.")
            piles[place, item] = Pile(
                f"pile_{len(piles) + 1}", place, item, c.count(), c
            )
    if not piles:
        raise ValueError("장소, 자원 이름, 초기 수량을 명시하세요.")
    totals: dict[str, int] = {}
    for p in piles.values():
        totals[p.item] = totals.get(p.item, 0) + p.initial
    for p in piles.values():
        board.state[p.ident] = integer(p.initial, totals[p.item])
        board.map(p.declaration, "state." + p.ident)

    def at(c: Clause, location: str | None = None) -> Pile:
        item = noun(c.values["item"])
        matches = [
            p
            for p in piles.values()
            if p.item == item and (location is None or p.place == location)
        ]
        if len(matches) != 1:
            raise Review(
                c,
                "자원·장소가 초기 선언과 일치하는지 확인하세요. 여러 더미이면 출발지를 지정하세요.",
            )
        return matches[0]

    withdrawals = {
        c.start: at(c, c.values.get("place")) for c in clauses if c.kind == "take"
    }
    ending = single(
        clauses,
        {"last", "last_wins", "threshold_end"},
        "종료 조건을 하나로 명시하세요.",
        required=False,
    )
    if ending:
        p = at(ending, ending.values.get("place"))
        if ending.kind == "threshold_end":
            board.terminal = f"{p.ident} {OPS[ending.values['op']]} {ending.count()}"
        else:
            if not any(
                c.kind == "take" and noun(c.values["item"]) == p.item for c in clauses
            ):
                raise Review(ending, "마지막 자원을 가져가는 행동을 지정하세요.")
            if not p.initial:
                raise Review(
                    ending, "빈 초기 더미에서 마지막 자원 획득을 판정할 수 없습니다."
                )
            board.terminal = f"{p.ident} == 0"
            if ending.kind == "last_wins":
                board.state["winner"] = enum("none", ["none", *board.actors])
                board.map(ending, "state.winner")
        board.map(ending, "terminal")
    # Only withdrawals consume a finite item supply. Their cumulative rewards
    # have a derived finite upper bound even if transfers can repeat forever.
    awarded: dict[tuple[str, int], Clause] = {}
    declared_moves = {
        (withdrawals[c.start].ident, n)
        for c in clauses
        if c.kind == "take"
        for n in c.amounts()
    }
    upper = 0
    for event in clauses:
        if event.kind != "take_reward":
            continue
        origin = at(event, event.values["place"])
        for amount in event.amounts():
            key = origin.ident, amount
            if key not in declared_moves:
                raise Review(
                    event,
                    "보상을 지급하는 수량·출발지와 일치하는 행동을 먼저 선언하세요.",
                )
            if key in awarded:
                raise Review(
                    event, "한 행동에 여러 보상이 겹칩니다. 합산 여부를 명시하세요."
                )
            awarded[key] = event
            upper += (totals[origin.item] // amount) * event.count("points")
    board.reward_bounds = (0, upper)
    removed: dict[str, str] = {}
    for c in clauses:
        if c.kind == "take":
            p = withdrawals[c.start]
            counter = removed.setdefault(p.item, "removed_" + p.ident)
            board.state[counter] = integer(0, totals[p.item])
            for amount in c.amounts():
                for actor in board.actors:
                    effects = [
                        write(p.ident, f"{p.ident} - {amount}"),
                        write(counter, f"{counter} + {amount}"),
                    ]
                    if (
                        ending
                        and ending.kind == "last_wins"
                        and noun(ending.values["item"]) == p.item
                    ):
                        effects.append(
                            write("winner", f"'{actor}'", f"{p.ident} == {amount}")
                        )
                    if award := awarded.get((p.ident, amount)):
                        board.map(
                            award,
                            f"actions[{len(board.actions)}].effects[{len(effects)}].add_reward",
                        )
                        effects.append({"add_reward": award.count("points")})
                    board.action(
                        c,
                        f"take_{amount}"
                        if len(piles) == 1
                        else f"take_{p.ident}_{amount}",
                        actor,
                        f"{p.ident} >= {amount}",
                        effects,
                    )
        elif c.kind == "transfer":
            origin, target = at(c, c.values["origin"]), at(c, c.values["target"])
            if origin == target or not c.count():
                raise Review(c, "서로 다른 장소와 양의 이동 수량을 지정하세요.")
            amount = c.count()
            for actor in board.actors:
                board.action(
                    c,
                    f"move_{origin.ident[5:]}_{target.ident[5:]}_{amount}",
                    actor,
                    f"{origin.ident} >= {amount}",
                    [
                        write(origin.ident, f"{origin.ident} - {amount}"),
                        write(target.ident, f"{target.ident} + {amount}"),
                    ],
                )
        elif c.kind == "invariant":
            p = at(c, c.values["place"])
            board.check(c, f"{p.ident} {OPS[c.values['op']]} {c.count()}")
    if not board.actions:
        raise ValueError(
            "초기 수량에 대해 가능한 이동 또는 가져가기 행동을 지정하세요."
        )
    for c in clauses:
        if c.kind == "guard_stock":
            sources = {
                p.ident
                for p in withdrawals.values()
                if p.item == noun(c.values["item"])
            }
            if not sources:
                raise Review(c, "수량 제한을 적용할 가져가기 행동이 없습니다.")
            for i, a in enumerate(board.actions):
                if a["id"].startswith("take_") and a["effects"][0]["set"] in sources:
                    board.map(c, f"actions[{i}].guard")
    for item, total in totals.items():
        locations = [p for p in piles.values() if p.item == item]
        terms = [p.ident for p in locations]
        if item in removed:
            terms.append(removed[item])
        board.check(locations[0].declaration, " + ".join(terms) + f" == {total}")


def declared_resources(clauses: list[Clause], kind: str) -> dict[str, Clause]:
    declarations: dict[str, Clause] = {}
    for c in clauses:
        if c.kind == kind:
            item = noun(c.values["item"])
            if item in declarations:
                raise Review(c, "같은 자원에 대한 선언이 중복됩니다.")
            declarations[item] = c
    return declarations


def build_holdings(board: Board, clauses: list[Clause]) -> None:
    """Compile bounded personal inventory. Only the moving player's balance changes."""
    initial = declared_resources(clauses, "holding")
    bounds = declared_resources(clauses, "holding_bounds")
    reject = single(
        clauses,
        {"reject_bounds"},
        "보유 범위를 벗어나는 행동의 처리 방식을 명시하세요.",
    )
    assert reject
    names: dict[str, str] = {}
    for item, c in initial.items():
        if item not in bounds:
            raise Review(c, "자원의 최소·최대 보유 범위를 지정하세요.")
        limit = bounds[item]
        low, high = limit.count("low"), limit.count("high")
        if not low <= c.count() <= high:
            raise Review(limit, "보유 범위의 순서와 시작 수량을 확인하세요.")
        ident = f"holding_{len(names) + 1}"
        names[item] = ident
        board.state[ident] = {**integer(c.count(), high, shared=False), "min": low}
        board.map(c, f"state.{ident}.initial")
        board.check(limit, f"{ident} >= {low} and {ident} <= {high}")
    for c in clauses:
        if "item" in c.values and noun(c.values["item"]) not in names:
            raise Review(c, "이 자원의 참가자별 시작 수량을 먼저 지정하세요.")
    winning = single(
        clauses, {"holding_wins"}, "승리 조건을 하나로 지정하세요.", required=False
    )
    if winning:
        item = noun(winning.values["item"])
        if COMPARE[OPS[winning.values["op"]]](initial[item].count(), winning.count()):
            raise Review(
                winning, "초기부터 승리 조건을 만족하는 경우의 승자를 명시하세요."
            )
        board.state["winner"] = enum("none", ["none", *board.actors])
        board.terminal = "winner != 'none'"
        board.map(winning, "terminal")
    for c in clauses:
        if c.kind not in {"gain", "spend"}:
            continue
        item = noun(c.values["item"])
        ident, amount = names[item], c.count()
        if not amount:
            raise Review(c, "증감할 수량은 양수여야 합니다.")
        gain = c.kind == "gain"
        after = f"{ident} {'+' if gain else '-'} {amount}"
        limit = bounds[item]
        guard = (
            f"{after} <= {limit.count('high')}"
            if gain
            else f"{after} >= {limit.count('low')}"
        )
        for actor in board.actors:
            effects = [write(ident, after)]
            if winning and noun(winning.values["item"]) == item:
                condition = f"{after} {OPS[winning.values['op']]} {winning.count()}"
                effects.append(write("winner", f"'{actor}'", condition))
                board.map(winning, f"actions[{len(board.actions)}].effects[1]")
            board.map(reject, f"actions[{len(board.actions)}].guard")
            board.action(
                c,
                f"{c.kind}_{ident.removeprefix('holding_')}_{amount}",
                actor,
                guard,
                effects,
            )
    if not board.actions:
        raise ValueError("참가자가 자원을 획득하거나 소비하는 행동을 지정하세요.")


def build_position(clauses: list[Clause]) -> Board:
    player_rule = single(
        clauses,
        {"players", "player_count"},
        "참가자 수를 한 번만 지정하세요.",
        required=False,
    )
    order = single(
        clauses,
        {"players", "turn_order"},
        "차례 순서를 한 번만 지정하세요.",
        required=False,
    )
    count = player_rule.count() if player_rule else 1
    first = order.count("first") if order else 1
    if not 1 <= count <= 4:
        raise ValueError("차례대로 행동하는 플레이어는 1~4명을 지원합니다.")
    board = Board([f"p{i + 1}" for i in range(count)])
    if player_rule:
        if count > 1 and not order:
            raise Review(
                player_rule, "여러 참가자의 차례 순서와 첫 참가자를 명시하세요."
            )
        board.map(player_rule, "actors")
    if order:
        if not player_rule or not 1 <= first <= count:
            raise Review(order, "첫 차례 번호는 선언한 참가자 범위 안이어야 합니다.")
        board.map(order, "state.turn.initial" if count > 1 else "actors")
    if count > 1:
        board.state["turn"] = enum(board.actors[first - 1], board.actors)
    kinds = {c.kind for c in clauses} - {"players", "player_count", "turn_order"}
    if kinds and kinds <= TRACK:
        build_track(board, clauses)
    elif kinds and kinds <= PILE:
        build_piles(board, clauses)
    elif kinds and kinds <= HOLDINGS:
        if player_rule is None:
            raise ValueError("참가자별 자원에는 참가자 수와 차례 순서를 명시하세요.")
        build_holdings(board, clauses)
    else:
        raise ValueError(
            "트랙 이동과 자원 수량을 연결하는 조건은 지원하지 않습니다. 분석할 국면을 확인하세요."
        )
    return board

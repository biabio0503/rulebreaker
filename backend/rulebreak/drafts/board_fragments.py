"""Local contracts for a single turn, a selected pile, or two revealed ranks."""

from __future__ import annotations

from rulebreak.engine import Move

from .board_language import Clause, Review
from .board_model import Board, integer, write


def context(
    board: Board,
    clause: Clause,
    low: int,
    high: int,
    fields: tuple[str, str],
    sample: tuple[int, int],
) -> None:
    """Let the user supply both boundary inputs. Context setup is explicit in every replay."""
    board.state["ready"] = {"type": "bool", "initial": False, "scope": "shared"}
    params = {
        v: {"type": "int", "min": low, "max": high, "initial": low} for v in ("a", "b")
    }
    board.state.update({f: integer(low, high) for f in fields})
    effects = [write(fields[0], "a"), write(fields[1], "b"), write("ready", True)]
    board.actions.append(
        {
            "id": "set_context",
            "actors": ["p1"],
            "guard": "not ready",
            "params": params,
            "effects": effects,
        }
    )
    board.map(clause, "actions[0].params")
    board.example_moves = [
        Move("p1", "set_context", (("a", sample[0]), ("b", sample[1])))
    ]


def local_contract(c: Clause) -> Board:
    board = Board(["p1"])
    if c.kind == "quota":
        n = c.count()
        board.state["used"] = integer(0, n + 1)
        board.check(c, f"used <= {n}")
        board.action(c, "perform", "p1", f"used < {n}", [write("used", "used + 1")])
        board.example_moves = [Move("p1", "perform")] * min(n + 1, 8)
        board.description = f"한 차례의 행동 횟수만 검사합니다. 문장 속 행동은 최대 {n}번 허용됩니다. 행동의 외부 결과와 다음 차례의 조건은 입력에 없습니다."
    elif c.kind == "stock_gate":
        n, amount = c.count(), c.count("take")
        maximum = max(n, amount) + amount
        if not amount or maximum > 32:
            raise Review(
                c,
                "더미의 검사 범위는 두 색에 각각 0~32개입니다. 수량과 조건을 확인하세요.",
            )
        context(board, c, 0, maximum, ("stock_a", "stock_b"), (n, max(0, n - 1)))
        board.state["taken"] = {"type": "bool", "scope": "shared", "initial": False}
        board.state["previous_stock"] = integer(0, maximum)
        for side in ("a", "b"):
            stock = "stock_" + side
            hand = "collected_" + side
            board.state[hand] = integer(0, maximum)
            guard = f"ready and {stock} >= {n} and {stock} >= {amount}"
            board.action(
                c,
                "take_" + side,
                "p1",
                guard,
                [
                    write(stock, f"{stock} - {amount}"),
                    write(hand, f"{hand} + {amount}"),
                    write("previous_stock", stock),
                    write("taken", True),
                ],
            )
        board.check(c, f"not taken or previous_stock >= {n}")
        board.example_moves.extend([Move("p1", "take_b"), Move("p1", "take_a")])
        board.description = f"같은 범주의 자원을 가져가기 전의 필요조건을 검사합니다. 두 범주를 골라 각 더미의 시작 수량을 0~{maximum}개로 지정합니다. 이 범위는 경계 검사용이며 실제 구성물 수와 다른 행동 조건은 입력에 없습니다."
    else:
        context(board, c, 1, 3, ("rank_a", "rank_b"), (3, 1))
        for side in ("a", "b"):
            board.state["placed_" + side] = {
                "type": "bool",
                "initial": False,
                "scope": "shared",
            }
        for side, other in (("a", "b"), ("b", "a")):
            guard = f"ready and not placed_{side} and (placed_{other} or rank_{side} <= rank_{other})"
            board.action(
                c, "place_" + side, "p1", guard, [write("placed_" + side, True)]
            )
            board.check(
                c, f"not placed_{side} or placed_{other} or rank_{side} <= rank_{other}"
            )
        board.terminal = "placed_a and placed_b"
        board.example_moves.extend(
            [Move("p1", "place_a"), Move("p1", "place_b"), Move("p1", "place_a")]
        )
        board.description = "공개된 두 항목의 숫자를 1~3에서 지정하여 작음·같음·큼을 모두 검사합니다. 작은 값이 우선이며 동점에서는 양쪽 순서가 허용됩니다. 전체 덱이나 게임 종료를 정의하지 않은 한 번의 배치 국면입니다."
    return board

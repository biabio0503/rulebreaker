"""Compare every endgame move to independent whole-board implementations."""

from collections import deque
from itertools import product
from pathlib import Path

from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine

GAME_DIR = Path(__file__).resolve().parents[2] / "benchmarks" / "games"
CONNECT_MOVES = "532315310141250566206042303423261154"
OTHELLO_MOVES = (
    "d3 c3 c4 c5 b3 c2 b5 d2 f5 d6 c7 a5 b4 c6 b6 g5 f4 a7 h6 b7 b1 g4 d1 a4 b2 e7 "
    "b8 d8 h4 c1 d7 e2 f1 h5 f7 c8 a6 g3 a3 e6 h2 g2 h3 f8 e1 g1 e8 f6 f3 a2 f2 a8 h1 "
    "e3 g7 h7 g6"
)


def engine(slug):
    return Engine(compile_model((GAME_DIR / slug / "model.yaml").read_text()))


def connect_lines():
    lines = []
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        for x, y in product(range(7), range(6)):
            cells = [(x + dx * i, y + dy * i) for i in range(4)]
            if all(0 <= cx < 7 and 0 <= cy < 6 for cx, cy in cells):
                lines.append([cy * 7 + cx for cx, cy in cells])
    return lines


def winner(board, lines):
    colors = {
        board[line[0]]
        for line in lines
        if board[line[0]] and len({board[i] for i in line}) == 1
    }
    assert len(colors) <= 1
    return colors.pop() if colors else 0


def test_all_connect_four_endgame_drops():
    model = engine("connect-four")
    lines = connect_lines()
    opening = [0] * 42
    side = 1
    for x in map(int, CONNECT_MOVES):
        slot = next(i for i in range(x, 42, 7) if not opening[i])
        opening[slot] = side
        side = 3 - side
        assert winner(opening, lines) == 0
    queue = deque([(model.initial, tuple(opening), side)])
    seen = set()
    decisions = 0
    while queue:
        state, board, side = queue.popleft()
        if (state, board, side) in seen:
            continue
        seen.add((state, board, side))
        fields = model.snapshot(state, "table")["state"]
        won = winner(board, lines)
        assert (fields["turn"], fields["winner"], fields["open_slots"]) == (
            side,
            won,
            board.count(0),
        )
        available = set()
        for x in range(7):
            for y in range(6):
                i = 7 * y + x
                if not board[i]:
                    if not won:
                        available.add(i)
                    break
        accepted = []
        for move in model.moves:
            color, target = move.action.split("_")
            x, y = ord(target[0]) - 97, int(target[1]) - 1
            i = 7 * y + x
            result = model.step(state, move)
            decisions += 1
            if result.allowed:
                accepted.append(i)
                assert (color == "red") == (side == 1)
                assert fields[target] == 0
                updated = list(board)
                updated[i] = side
                assert model.snapshot(result.after, "table")["state"][target] == side
                queue.append((result.after, tuple(updated), 3 - side))
            else:
                assert result.after == state
        assert sorted(accepted) == sorted(available)
    assert (len(seen), decisions) == (62, 744)


def capture_indices(board, square, side):
    """Ten-square stride and an immutable sentinel ring terminate each ray."""
    if board[square]:
        return set()
    captured = set()
    for offset in (-11, -10, -9, -1, 1, 9, 10, 11):
        end = square + offset
        while board[end] == 3 - side:
            end += offset
        if end != square + offset and board[end] == side:
            captured.update(range(square + offset, end, offset))
    return captured


def othello_index(square):
    return 10 * int(square[1]) + ord(square[0]) - 96


def capture(board, square, side):
    changed = capture_indices(board, square, side)
    assert changed
    result = list(board)
    for idx in changed | {square}:
        result[idx] = side
    return tuple(result)


def test_all_othello_endgame_placements_and_required_passes():
    model = engine("othello")
    coordinate_map = {
        chr(96 + x) + str(y): 10 * y + x for x, y in product(range(1, 9), repeat=2)
    }
    opening = [9] * 100
    for cell in coordinate_map.values():
        opening[cell] = 0
    opening[44] = opening[55] = 2
    opening[45] = opening[54] = 1
    board = tuple(opening)
    side = 1
    for square in OTHELLO_MOVES.split():
        board = capture(board, othello_index(square), side)
        side = 3 - side
    queue = deque([(model.initial, board, side)])
    seen = set()
    decisions = 0
    while queue:
        state, board, side = queue.popleft()
        if (state, board, side) in seen:
            continue
        seen.add((state, board, side))
        fields = model.snapshot(state, "table")["state"]
        legal = [i for i in coordinate_map.values() if capture_indices(board, i, side)]
        opponent_can_move = any(
            capture_indices(board, i, 3 - side) for i in coordinate_map.values()
        )
        ended = not legal and not opponent_can_move
        black, white = board.count(1), board.count(2)
        majority = 1 if black > white else 2 if white > black else 0
        assert fields["side"] == side and fields["ended"] == ended
        assert (fields["black"], fields["white"], fields["empty"]) == (
            black,
            white,
            board.count(0),
        )
        assert fields["winner"] == (majority if ended else 0)
        for name, i in coordinate_map.items():
            if name in fields:
                assert fields[name] == board[i]
        accepted = []
        for move in model.moves:
            result = model.step(state, move)
            decisions += 1
            if not result.allowed:
                assert result.after == state
                continue
            color, square, _ = move.action.split("_")
            assert (color == "black") == (side == 1)
            if square == "pass":
                accepted.append(0)
                next_board = board
            else:
                i = othello_index(square)
                accepted.append(i)
                next_board = capture(board, i, side)
            queue.append((result.after, next_board, 3 - side))
        assert sorted(accepted) == sorted(legal or ([0] if opponent_can_move else []))
    assert (len(seen), decisions) == (15, 240)

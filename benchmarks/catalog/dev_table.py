"""Source-derived late-game, penalty and property slices for the development partition."""

from __future__ import annotations

from itertools import product


def integer(initial, maximum, minimum=0):
    return {"type": "int", "initial": initial, "min": minimum, "max": maximum}


def effect(key, value, guard=None):
    item = {"set": key, "value": value}
    if guard is not None:
        item["if"] = guard
    return item


def act(name, guard, *effects):
    return {"id": name, "guard": guard, "effects": list(effects)}


def game_model(slug, state, actions, terminal, invariants):
    return {
        "schema_version": 1,
        "id": slug,
        "actors": ["table"],
        "state": state,
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"rounds": {"min": 0, "max": 0, "initial": 0}},
        "actions": actions,
        "normal_actions": [a["id"] for a in actions],
        "terminal": terminal,
        "invariants": invariants,
    }


def mutant(
    title,
    edits,
    category,
    level,
    condition,
    abnormal,
    witness,
    check,
    fix,
    family,
    severity="high",
):
    return {
        "title": title,
        "edits": edits,
        "category": category,
        "level": level,
        "severity": severity,
        "condition": condition,
        "abnormal": abnormal,
        "witness": witness.split(),
        "check": check,
        "fix": fix,
        "family": family,
    }


def control(title, edits, witness, check, condition):
    return {
        "title": title,
        "edits": edits,
        "witness": witness.split(),
        "check": check,
        "condition": condition,
    }


def initials(**fields):
    return [[f"state.{name}.initial", value] for name, value in fields.items()]


def square(x, y):
    return f"{chr(97 + x)}{y + 1}"


def connect_four():
    # Reconstruct an actual legal 36-ply position and specialize lines against its
    # occupied cells. All six empty cells, every legal drop and every ending remain.
    prefix = "532315310141250566206042303423261154"
    grid = [[0] * 6 for _ in range(7)]
    axes = [(0, 1), (1, 0), (1, 1), (1, -1)]

    def lines(x, y):
        for dx, dy in axes:
            for offset in range(-3, 1):
                cells = [
                    (x + (offset + k) * dx, y + (offset + k) * dy) for k in range(4)
                ]
                if all(0 <= c < 7 and 0 <= r < 6 for c, r in cells):
                    yield cells

    for n, col in enumerate(map(int, prefix)):
        row = grid[col].index(0)
        grid[col][row] = piece = 1 + n % 2
        assert not any(
            all(grid[c][r] == piece for c, r in row4) for row4 in lines(col, row)
        )

    state = {
        "turn": integer(1, 2),
        "open_slots": integer(6, 6),
        "winner": integer(0, 2),
    }
    actions, invariants = [], []
    for x, y in product(range(7), range(6)):
        if grid[x][y]:
            continue
        cell = square(x, y)
        state[cell] = integer(0, 2)
        support = square(x, y - 1) if y and not grid[x][y - 1] else None
        if support:
            invariants.append(f"{cell} == 0 or {support} != 0")
        for p, color in ((1, "red"), (2, "gold")):
            terms = []
            for row4 in lines(x, y):
                others = [(c, r) for c, r in row4 if (c, r) != (x, y)]
                if any(grid[c][r] not in (p, 0) for c, r in others):
                    continue
                terms.append(
                    " and ".join(
                        f"{square(c, r)} == {p}" for c, r in others if grid[c][r] == 0
                    )
                    or "true"
                )
            winning = " or ".join(f"({term})" for term in terms) or False
            guard = f"turn == {p} and {cell} == 0"
            if support:
                guard += f" and {support} != 0"
            actions.append(
                act(
                    f"{color}_{cell}",
                    guard,
                    effect(cell, p),
                    effect("turn", 3 - p),
                    effect("open_slots", "open_slots - 1"),
                    effect("winner", p, winning),
                )
            )
    invariants.extend(["turn >= 1", "open_slots != 6 or winner == 0"])
    model = game_model(
        "connect-four", state, actions, "winner != 0 or open_slots == 0", invariants
    )
    m = mutant
    mutants = [
        m(
            "A drop can be repeated without consuming a slot",
            [["actions.red_a6.effects", []]],
            "A",
            1,
            "The top opening of A is available.",
            "No state changes after a legal drop.",
            "red_a6",
            "allowed and cycle",
            "Commit the placement, inventory, and next turn together.",
            "gravity-drop-noop",
        ),
        m(
            "Uncounted placement",
            [["actions.red_f6.effects.2.value", "open_slots"]],
            "B",
            1,
            "Red uses F's last opening.",
            "The free slot counter does not fall.",
            "red_f6",
            "f6 == 1 and open_slots == 6",
            "Consume exactly one free slot per placed disc.",
            "physical-slot-accounting",
        ),
        m(
            "Red claims a line that does not exist",
            [["actions.red_a6.effects.3.if", True]],
            "C",
            1,
            "A6 is open but forms no red line.",
            "Red is named winner.",
            "red_a6",
            "winner == 1",
            "Check the three other cells on a single line through A6.",
            "spurious-four-line",
        ),
        m(
            "Gold moves before Red",
            [["actions.gold_a6.guard", "a6 == 0"]],
            "D",
            1,
            "Red was chosen first and 36 pieces have landed.",
            "Gold can play the 37th disc.",
            "gold_a6",
            "allowed and a6 == 2",
            "Require the designated side to move.",
            "drop-color-ownership",
        ),
        m(
            "Turn marker loses both players",
            [["actions.red_g5.effects.1.value", 0]],
            "E",
            2,
            "G5 makes no line and free slots remain.",
            "No color is enabled.",
            "red_g5",
            "deadlock and winner == 0",
            "Set the other player's color after dropping.",
            "orphaned-side-to-move",
        ),
        m(
            "Draw declared one slot early",
            [["terminal", "winner != 0 or open_slots <= 1"]],
            "F",
            4,
            "A nonwinning sequence fills 41 squares.",
            "One unoccupied square remains at a declared end.",
            "red_a6 gold_e5 red_e6 gold_f6 red_g5",
            "terminal and winner == 0 and open_slots == 1",
            "Test for zero free slots.",
            "last-slot-draw",
        ),
        m(
            "Diagonal overlooked after a blocking move",
            [["actions.gold_g5.effects.3.if", False]],
            "G",
            3,
            "Red fills A, opening a diagonal win for Gold on G5.",
            "The fourth gold disc fails to end play.",
            "red_a6 gold_g5",
            "allowed and g5 == 2 and winner == 0",
            "Include the rising diagonal in line checks.",
            "rising-diagonal-end",
        ),
        m(
            "Vertical win ignored above a red detour",
            [["actions.gold_a6.effects.3.if", "g5 == 0 and f6 == 0"]],
            "G",
            3,
            "Red drops at F and Gold completes column A.",
            "Gold's A-column line remains playable.",
            "red_f6 gold_a6",
            "a6 == 2 and winner == 0",
            "Use column occupancy independently of the previous move's file.",
            "vertical-line-interference",
        ),
        m(
            "Top disc floats above an empty square",
            [["actions.gold_e6.guard", "turn == 2 and e6 == 0"]],
            "D",
            2,
            "Red has moved away from E and E5 remains empty.",
            "A disc occupies E6 without support.",
            "red_a6 gold_e6",
            "e6 == 2 and e5 == 0",
            "Require a filled support square for E6.",
            "unsupported-stack-placement",
        ),
        m(
            "Occupied support accepts only a red disc",
            [["actions.red_e6.guard", "turn == 1 and e6 == 0 and e5 == 1"]],
            "G",
            4,
            "After Red A6 and Gold E5, Red can legally stack on Gold.",
            "The supported E6 drop is rejected.",
            "red_a6 gold_e5 red_e6",
            "not allowed and e5 == 2 and e6 == 0",
            "Both colors provide physical support.",
            "opponent-support-filter",
        ),
    ]
    controls = [
        control(
            "Both players can stack in one file",
            [],
            "red_a6 gold_e5 red_e6",
            "allowed and e6 == 1 and e5 == 2",
            "Gold supplies legal support.",
        ),
        control(
            "Victory on a horizontal line",
            [["terminal", "open_slots == 0 or winner > 0"]],
            "red_e5",
            "terminal and winner == 1",
            "Red completes the line along rank five.",
        ),
        control(
            "A blocked file is unavailable",
            initials(a6=1, open_slots=5, turn=2),
            "gold_a6",
            "not allowed and a6 == 1",
            "Checkpoint after Red A6.",
        ),
        control(
            "Gold wins on a diagonal",
            initials(f6=1, open_slots=5, turn=2),
            "gold_g5",
            "terminal and winner == 2",
            "Checkpoint after Red F6.",
        ),
        control(
            "Last free slot produces a draw",
            initials(a6=1, e5=2, e6=1, f6=2, g5=1, open_slots=1, turn=2),
            "gold_g6",
            "terminal and winner == 0 and open_slots == 0",
            "Checkpoint after drops A,E,E,F,G.",
        ),
    ]
    return {
        "slug": "connect-four",
        "name": "Connect Four",
        "split": "dev",
        "source": "https://www.hasbro.com/common/documents/dad2614d1c4311ddbd0b0800200c9a66/DE3C8F8050569047F5AA9FBB9F16909B.pdf",
        "edition": "Hasbro Classic Grid, GAME 1 — Classic Connect 4, sheet DE3C8F8050569047F5AA9FBB9F16909B",
        "sections": "Setup, Game 1 / How to win and Game play (p. 1).",
        "mapping": {
            "Alternating colors and gravity": "red_* and gold_* fill the lowest open square; columns A–G run left to right, ranks rise from 1.",
            "Winning line": "Each action tests every full-board four-cell line through the new disc. winner=1 red, 2 gold; a full board without a line is a draw.",
            "Reachable entry": "Starting empty with Red first, drop at these zero-based columns in order: "
            + prefix
            + ". Every earlier board is checked for a line.",
        },
        "limits": [
            "Endgame slice after 36 plies, with all continuations. No variation of the opening, no PopOut variant or between-game reset. The table actor executes color-labelled moves."
        ],
        "model": model,
        "mutants": mutants,
        "controls": controls,
    }


def othello():
    prefix_text = (
        "d3 c3 c4 c5 b3 c2 b5 d2 f5 d6 c7 a5 b4 c6 b6 g5 f4 a7 h6 b7 b1 g4 d1 a4 b2 e7 b8 d8 h4 c1 "
        "d7 e2 f1 h5 f7 c8 a6 g3 a3 e6 h2 g2 h3 f8 e1 g1 e8 f6 f3 a2 f2 a8 h1 e3 g7 h7 g6"
    )
    prefix = prefix_text.split()
    initial = [0] * 64
    initial[27] = initial[36] = 2
    initial[28] = initial[35] = 1
    coords = {square(x, y): y * 8 + x for x, y in product(range(8), repeat=2)}

    def captures(board, loc, side):
        if board[loc]:
            return []
        result = []
        for dx, dy in product((-1, 0, 1), repeat=2):
            if dx == dy == 0:
                continue
            x, y = loc % 8 + dx, loc // 8 + dy
            ray = []
            while 0 <= x < 8 and 0 <= y < 8 and board[8 * y + x] == 3 - side:
                ray.append(8 * y + x)
                x, y = x + dx, y + dy
            if ray and 0 <= x < 8 and 0 <= y < 8 and board[8 * y + x] == side:
                result.extend(ray)
        return result

    def played(board, loc, flips, side):
        changed = list(board)
        for i in [loc, *flips]:
            changed[i] = side
        return tuple(changed)

    board = tuple(initial)
    turn = 1
    for sq in prefix:
        flips = captures(board, coords[sq], turn)
        assert flips
        board = played(board, coords[sq], flips, turn)
        turn = 3 - turn

    def options(layout, side):
        return [
            (sq, flips)
            for sq, i in coords.items()
            if (flips := captures(layout, i, side))
        ]

    positions = {(board, turn): 0}
    queue = [(board, turn)]
    edges = []
    while queue:
        layout, side = queue.pop(0)
        moves = options(layout, side)
        if not moves and options(layout, 3 - side):
            moves = [("pass", [])]
        for sq, flips in moves:
            target = played(layout, coords[sq], flips, side) if sq != "pass" else layout
            key = (target, 3 - side)
            if key not in positions:
                positions[key] = len(positions)
                queue.append(key)
            end = not (options(target, 1) or options(target, 2))
            edges.append(
                (
                    positions[(layout, side)],
                    sq,
                    side,
                    flips,
                    positions[key],
                    target,
                    end,
                )
            )
    changed_cells = sorted(
        {
            i
            for _, sq, _, flips, _, _, _ in edges
            for i in ([coords[sq], *flips] if sq != "pass" else [])
        }
    )
    state = {
        "layout": integer(0, len(positions) - 1),
        "side": integer(turn, 2, 1),
        "black": integer(board.count(1), 64),
        "white": integer(board.count(2), 64),
        "empty": integer(board.count(0), 64),
        "winner": integer(0, 2),
        "ended": {"type": "bool", "initial": False},
    }
    for i in changed_cells:
        state[square(i % 8, i // 8)] = integer(board[i], 2)
    paths = {}
    actions = []
    transitions = {}
    initial_by_path = {"": {}}
    for origin, sq, side, flips, target, layout, ended in edges:
        name = f"{'black' if side == 1 else 'white'}_{sq}_{origin}"
        transitions[(origin, sq)] = (name, target)
        delta = len(flips)
        effects = [
            effect("layout", target),
            effect("side", 3 - side),
            effect("ended", ended),
            effect(
                "winner",
                (
                    1
                    if layout.count(1) > layout.count(2)
                    else 2
                    if layout.count(2) > layout.count(1)
                    else 0
                )
                if ended
                else 0,
            ),
        ]
        if sq != "pass":
            other = "white" if side == 1 else "black"
            own = "black" if side == 1 else "white"
            effects.extend(
                [
                    effect("empty", "empty - 1"),
                    effect(own, f"{own} + {delta + 1}"),
                    effect(other, f"{other} - {delta}"),
                    effect(sq, side),
                    *(effect(square(i % 8, i // 8), side) for i in flips),
                ]
            )
        actions.append(act(name, f"layout == {origin} and side == {side}", *effects))
    for seq in [
        "pass",
        "pass a1",
        "pass g8",
        "pass h8",
        "pass a1 pass",
        "pass g8 h8",
        "pass a1 pass h8",
        "pass a1 pass h8 pass",
        "pass a1 pass h8 pass g8",
    ]:
        ids = []
        pos = 0
        for sq in seq.split():
            name, pos = transitions[(pos, sq)]
            ids.append(name)
        paths[seq] = " ".join(ids)
        lastboard, lastside = next(
            key for key, value in positions.items() if value == pos
        )
        initial_by_path[seq] = {
            **{square(i % 8, i // 8): lastboard[i] for i in changed_cells},
            "side": lastside,
            "layout": pos,
            "empty": lastboard.count(0),
            "white": lastboard.count(2),
            "black": lastboard.count(1),
        }

    def change(seq, field, value):
        return [[f"actions.{paths[seq].split()[-1]}.{field}", value]]

    model = game_model(
        "othello",
        state,
        actions,
        "ended",
        [
            "black + white + empty == 64",
            "winner == 0 or ended",
            "winner != 1 or black > white",
            "winner != 2 or white > black",
            "not ended or winner != 0 or black == white",
        ],
    )
    m = mutant
    pass0 = paths["pass"]
    g8 = paths["pass g8"].split()[-1]
    white_h8 = paths["pass g8 h8"].split()[-1]
    full_end = paths["pass a1 pass h8 pass g8"]
    short_end = paths["pass g8 h8"]
    dark_after, light_after = (
        initial_by_path["pass g8 h8"]["black"],
        initial_by_path["pass g8 h8"]["white"],
    )
    true_winner = 1 if dark_after > light_after else 2
    mutants = [
        m(
            "Compulsory pass repeats forever",
            change("pass", "effects", []),
            "A",
            1,
            "White initially has no move.",
            "Pass leaves the turn unchanged.",
            pass0,
            "allowed and cycle",
            "Transfer play to Black.",
            "othello-compulsory-pass-loop",
        ),
        m(
            "Placement creates one surplus disc",
            change("pass a1", "effects.5.value", "black + 6"),
            "B",
            2,
            "Black places A1 and brackets four whites.",
            "The occupied count exceeds the board capacity.",
            paths["pass a1"],
            "black + white + empty > 64",
            "Count the new disc and the four conversions exactly once.",
            "othello-disc-transfer",
        ),
        m(
            "Color with fewer discs wins",
            change("pass g8 h8", "effects.3.value", 3 - true_winner),
            "C",
            3,
            "Both players are blocked with one empty cell.",
            "The minority color is declared winner.",
            short_end,
            f"ended and winner == {3 - true_winner}",
            "Compare actual final disc counts.",
            "othello-majority-result",
        ),
        m(
            "White may place without a bracket",
            change(
                "pass g8 h8",
                "guard",
                "layout == 0 or side == 2 and layout == "
                + str(initial_by_path["pass g8"]["layout"]),
            ),
            "D",
            2,
            "White has no opening at the selected entry.",
            "White places H8 before the compulsory pass.",
            white_h8,
            "allowed and h8 == 2",
            "Require a legal origin position and color.",
            "othello-bracket-authority",
        ),
        m(
            "First legal Black placement loses its continuation",
            change("pass a1", "effects.0.value", 0),
            "E",
            3,
            "Black places A1 after a pass.",
            "The transition returns to the entry node despite a newly occupied A1.",
            paths["pass a1"],
            "a1 == 1 and layout == 0",
            "Advance to the board after capture.",
            "othello-capture-successor",
        ),
        m(
            "End depends on physical board capacity",
            [["terminal", "empty == 0"]],
            "F",
            4,
            "Both colors are blocked with a vacant A1.",
            "Neither side can act yet the model is nonterminal.",
            short_end,
            "not terminal and deadlock and empty == 1",
            "End when both sides lack a bracket.",
            "othello-early-board-end",
        ),
        m(
            "One ray of a multi-direction capture is skipped",
            change("pass g8", "effects.9.if", False),
            "G",
            3,
            "After White passes, Black G8 brackets F7 and G7.",
            "One bracketed disc stays white while the score counts both.",
            paths["pass g8"],
            "g7 == 2 and g8 == 1",
            "Flip every bracketed ray on G8.",
            "othello-multiray-accounting",
        ),
        m(
            "Single pass ends the game while Black can play",
            change("pass a1 pass", "effects.2.value", True),
            "G",
            4,
            "Black A1 leaves White without a bracket, but Black still has H8 and G8.",
            "White's second compulsory pass ends the game.",
            paths["pass a1 pass"],
            "terminal and empty == 2",
            "Check available moves for both colors after a pass.",
            "othello-two-sided-availability",
        ),
        m(
            "An empty corner is flipped without being placed",
            change("pass a1", "effects.8.set", "g8"),
            "D",
            2,
            "Black's A1 should flip the first white disc B2.",
            "Remote G8 changes color without placement.",
            paths["pass a1"],
            "g8 == 1 and b2 == 2",
            "Limit flips to the directly bracketed ray.",
            "othello-remote-flip",
        ),
        m(
            "Forced-pass sequence leaves a tied outcome on a decisive board",
            change("pass a1 pass h8 pass g8", "effects.3.value", 0),
            "G",
            5,
            "Black gets a final G8 move after two additional passes.",
            "Board ends with unequal counts and no winning color.",
            full_end,
            "ended and winner == 0 and black != white",
            "Evaluate majority even when the last two placements belong to the same side.",
            "othello-consecutive-turn-scoring",
        ),
    ]
    controls = [
        control(
            "White must pass",
            [],
            pass0,
            "allowed and side == 1 and empty == 3",
            "No white line brackets a black disc.",
        ),
        control(
            "Capture in two directions",
            initials(**initial_by_path["pass"]),
            g8,
            "allowed and f7 == 1 and g7 == 1",
            "Entry after a legal pass.",
        ),
        control(
            "Board ends with one empty cell",
            initials(**initial_by_path["pass g8"]),
            white_h8,
            "terminal and empty == 1",
            "Entry after White pass, Black G8.",
        ),
        control(
            "Black plays again",
            initials(**initial_by_path["pass a1"]),
            paths["pass a1 pass h8"].split(maxsplit=2)[2],
            "allowed and h8 == 1",
            "Black placed A1. White must pass again.",
        ),
        control(
            "Completed board decides by majority",
            [["terminal", "ended == true"]],
            full_end,
            "terminal and empty == 0 and winner != 0",
            "The same side can place several times across forced passes.",
        ),
    ]
    return {
        "slug": "othello",
        "name": "Othello",
        "split": "dev",
        "source": "https://www.worldothello.org/about/about-othello/othello-rules/official-rules/english",
        "edition": "World Othello Federation, English official rules, unnumbered web edition (consulted 2026-12-04)",
        "sections": "Setup and rules 1–8.",
        "mapping": {
            "Entry": "From the standard four discs with Black to move (D4/E5 white), play "
            + " ".join(prefix)
            + ".",
            "Outflank / flip": "The generator enumerates up to eight rays on the complete 8×8 board. Each grounded action records its source position, flips, both counts, and occupancy.",
            "Pass / conclusion": "A single forced pass changes side. No placement for either color ends immediately. Winner compares facing discs.",
        },
        "limits": [
            "Exact continuations for three vacant squares in a reachable late position. Layout IDs distinguish complete positions and side. Transition lookup specializes this board; it is not a full-opening engine or a tournament clock."
        ],
        "model": model,
        "mutants": mutants,
        "controls": controls,
    }


def uno():
    state = {
        name: integer(value, maximum)
        for name, value, maximum in (
            ("phase", 0, 6),
            ("color", 1, 2),
            ("a_cards", 2, 108),
            ("b_cards", 1, 108),
            ("c_cards", 1, 108),
            ("stock", 86, 108),
            ("a_value", 52, 500),
            ("b_value", 20, 500),
            ("c_value", 1, 500),
            ("bob_points", 449, 1000),
            ("cara_points", 468, 1000),
            ("round_winner", 0, 3),
            ("game_winner", 0, 3),
        )
    }
    # Phase 0 Alice plays, 1 Bob's response, 2 Cara plays, 3 Bob plays,
    # 4/5 settlement for Bob/Cara, 6 round closure. Actions include timely UNO calls.
    actions = [
        act(
            "wild_blue",
            "phase == 0 and color != 2",
            effect("phase", 1),
            effect("color", 2),
            effect("a_cards", 1),
            effect("a_value", 2),
        ),
        act(
            "blue_two",
            "phase == 0",
            effect("phase", 3),
            effect("color", 2),
            effect("a_cards", 1),
            effect("a_value", 50),
        ),
    ]
    for name, n, points in (("accept_four", 4, 10), ("challenge", 6, 21)):
        actions.append(
            act(
                name,
                f"phase == 1 and stock >= {n}",
                effect("phase", 2),
                effect("b_cards", f"b_cards + {n}"),
                effect("stock", f"stock - {n}"),
                effect("b_value", f"b_value + {points}"),
            )
        )
    actions.extend(
        [
            act(
                "blue_one",
                "phase == 2 and color == 2",
                effect("phase", 5),
                effect("c_cards", 0),
                effect("c_value", 0),
                effect("round_winner", 3),
            ),
            act(
                "blue_skip",
                "phase == 3 and color == 2",
                effect("phase", 4),
                effect("b_cards", 0),
                effect("b_value", 0),
                effect("round_winner", 2),
            ),
            act(
                "score_bob",
                "phase == 4",
                effect("phase", 6),
                effect("bob_points", "bob_points + a_value + c_value"),
                effect("game_winner", 2, "bob_points + a_value + c_value >= 500"),
            ),
            act(
                "score_cara",
                "phase == 5",
                effect("phase", 6),
                effect("cara_points", "cara_points + a_value + b_value"),
                effect("game_winner", 3, "cara_points + a_value + b_value >= 500"),
            ),
        ]
    )
    model = game_model(
        "uno",
        state,
        actions,
        "phase == 6",
        [
            "round_winner != 2 or b_cards == 0",
            "round_winner != 3 or c_cards == 0",
            "game_winner != 2 or bob_points >= 500",
            "game_winner != 3 or cara_points >= 500",
            "phase != 2 or b_cards >= 5",
            "phase != 6 or round_winner != 0",
        ],
    )
    m = mutant
    mutants = [
        m(
            "Unresolvable accepted penalty",
            [["actions.accept_four.effects", []]],
            "A",
            2,
            "Bob accepts a Draw Four.",
            "Bob may accept the same penalty repeatedly.",
            "wild_blue accept_four",
            "allowed and cycle",
            "Advance to the next eligible player after the draw.",
            "uno-penalty-acknowledgement",
        ),
        m(
            "Penalty duplicates stock cards",
            [["actions.accept_four.effects.2.value", "stock"]],
            "B",
            2,
            "Bob draws four cards.",
            "Four cards enter his hand while stock stays unchanged.",
            "wild_blue accept_four",
            "b_cards == 5 and stock == 86",
            "Debit the draw pile by the packet dealt.",
            "uno-packet-conservation",
        ),
        m(
            "Round winner crowned before scoring",
            [
                [
                    "actions.blue_skip.effects",
                    [*actions[5]["effects"], effect("game_winner", 2)],
                ]
            ],
            "C",
            2,
            "Bob discards his last card with 449 game points.",
            "Bob is champion before points are counted.",
            "blue_two blue_skip",
            "game_winner == 2 and bob_points == 449",
            "Assign the game winner during settlement after checking the total.",
            "uno-round-versus-match",
        ),
        m(
            "Cara may discard during the response window",
            [["actions.blue_one.guard", "phase <= 2 and color == 2"]],
            "D",
            2,
            "Bob has not yet accepted or challenged.",
            "Cara ends the round before Bob responds.",
            "wild_blue blue_one",
            "round_winner == 3 and b_cards == 1",
            "Keep the next turn closed until the penalty is resolved.",
            "uno-response-window",
        ),
        m(
            "Settlement disappears after Bob goes out",
            [["actions.blue_skip.effects.0.value", 0]],
            "E",
            3,
            "Bob empties his hand after Alice's blue two.",
            "The state sends play back to Alice instead of scoring.",
            "blue_two blue_skip",
            "round_winner == 2 and phase == 0",
            "Route last-card play to the winner's scoring step.",
            "uno-settlement-routing",
        ),
        m(
            "A player with exactly 500 must play another round",
            [
                [
                    "actions.score_bob.effects.2.if",
                    "bob_points + a_value + c_value > 500",
                ]
            ],
            "F",
            4,
            "Bob wins the round with opponents holding 51 points.",
            "Bob's total is 500 and no champion is declared.",
            "blue_two blue_skip score_bob",
            "terminal and bob_points == 500 and game_winner == 0",
            "Treat the 500 threshold as inclusive.",
            "uno-score-target",
        ),
        m(
            "Challenged penalty cards disappear from round scoring",
            [["actions.challenge.effects.3.value", "b_value + 10"]],
            "G",
            5,
            "Alice legally chooses blue; Bob challenges, loses and draws six; Cara goes out.",
            "The last two drawn cards are excluded from the round tally.",
            "wild_blue challenge blue_one score_cara",
            "terminal and b_cards == 7 and cara_points == 500",
            "Include the full six-card packet's pips in the opponent's retained value.",
            "uno-challenge-round-tally",
        ),
        m(
            "A skipped player gets to empty his hand",
            [["actions.accept_four.effects.0.value", 3]],
            "G",
            3,
            "Alice changes color and Bob accepts the four-card penalty.",
            "Bob takes the next turn and is treated as if his multi-card hand were empty.",
            "wild_blue accept_four blue_skip",
            "allowed and round_winner == 2 and prev_b_cards == 5",
            "Advance beyond the penalized player and check last-card eligibility.",
            "uno-draw-and-skip",
        ),
        m(
            "Challenge charges the wrong hand after color selection",
            [
                ["actions.challenge.effects.1.set", "a_cards"],
                ["actions.challenge.effects.1.value", "a_cards + 6"],
            ],
            "G",
            4,
            "Alice held no red card but chose blue while keeping a blue two; Bob challenges.",
            "Alice draws the cards owed by the unsuccessful challenger.",
            "wild_blue challenge",
            "a_cards == 7 and b_cards == 1",
            "Resolve against the prior discard color and debit the challenger on a legal Wild Draw Four.",
            "uno-hidden-hand-challenge",
        ),
        m(
            "Skipped draw is charged as four instead of six",
            [["actions.challenge.effects.1.value", "b_cards + 4"]],
            "F",
            3,
            "Bob unsuccessfully challenges a legal Draw Four.",
            "The six-card packet removes six cards from stock but only four reach Bob.",
            "wild_blue challenge",
            "b_cards == 5 and stock == 80",
            "Add the two-card unsuccessful-challenge surcharge.",
            "uno-challenge-surcharge",
        ),
    ]
    controls = [
        control(
            "Matching number does not forbid Wild Draw Four",
            [],
            "wild_blue accept_four blue_one score_cara",
            "terminal and cara_points == 500 and game_winner == 3",
            "Blue two matches the printed number but not the prior color.",
        ),
        control(
            "An unsuccessful challenge draws six",
            initials(phase=1, color=2, a_cards=1, a_value=2),
            "challenge",
            "b_cards == 7 and b_value == 41 and stock == 80",
            "Entry after Alice's Wild and color choice.",
        ),
        control(
            "Choosing blue does not retroactively invalidate a Wild",
            [["actions.challenge.guard", "stock >= 6 and phase == 1"]],
            "wild_blue challenge blue_one score_cara",
            "terminal and cara_points == 511",
            "The challenger sees the relevant hand. The penalty values persist to scoring.",
        ),
        control(
            "Round can end below the match threshold",
            initials(bob_points=0, cara_points=0),
            "blue_two blue_skip score_bob",
            "terminal and round_winner == 2 and bob_points == 51 and game_winner == 0",
            "First-round scores start at zero.",
        ),
        control(
            "Previously matching color excludes the legal Wild action",
            initials(color=2),
            "wild_blue",
            "not allowed and a_cards == 2",
            "Alternate last discard Blue 2; Alice also holds Blue 2. The legal-play slice excludes bluffing.",
        ),
    ]
    return {
        "slug": "uno",
        "name": "UNO",
        "split": "dev",
        "source": "https://service.mattel.com/instruction_sheets/W2085.pdf",
        "edition": "Mattel W2085-0629, English sheet ©2012, 108-card edition",
        "sections": "Let's play, Functions of action cards, Going out and Scoring, English panel.",
        "mapping": {
            "Reachable deal": "Three seats B,C,A in order with A dealing. Begin with red 9; first 17 discards are red 0,1,1,3,3,4,4,5,5,6,6,7,7,8,8,9,2. Assign each to its seat's initial seven. Remaining hands: A Wild Draw Four and blue 2; B blue Skip; C blue 1. Draw pile starts with green 1 through 6. This fixes one legal shuffle.",
            "Card choice and concealed information": "color 1=red, 2=blue. Alice may play a matching number or a legal Wild Draw Four with a declared blue continuation. She calls UNO when reaching one card.",
            "Round and game": "Bob's choice after a legal Wild decides whether he draws four or six and loses his turn. Retained card values contribute once to the round winner's total. The game threshold is 500.",
        },
        "limits": [
            "Selected legal continuations with fixed hands, shuffle and color selection. Opponent draw choices, bluffing, missed UNO calls, stock recycling and later rounds are outside the slice. The model exposes the hidden hands to its referee and does not verify player observation equivalence.",
            "Bob and Cara's prior cumulative scores are checkpoint parameters; their earlier scoring history is not part of the slice.",
        ],
        "model": model,
        "mutants": mutants,
        "controls": controls,
    }


def monopoly():
    # Red set. Reading an integer as five levels would turn a hotel into five
    # physical houses. Keep physical tokens separate and include other sets' supply.
    streets = ["kentucky", "indiana", "illinois"]
    state = {
        "bank_houses": integer(3, 32),
        "bank_hotels": integer(12, 12),
        "other_houses": integer(20, 32),
        "cash": integer(600, 5000),
        "closed": {"type": "bool", "initial": False},
    }
    for s in streets:
        state[s] = integer(3, 4)
        state[f"hotel_{s}"] = {"type": "bool", "initial": False}
    actions = []
    for s in streets:
        others = [t for t in streets if t != s]
        even_buy = " and ".join(f"({s} <= {t} or hotel_{t})" for t in others)
        even_sell = " and ".join(f"({s} >= {t} and not hotel_{t})" for t in others)
        developed = " and ".join(f"({t} == 4 or hotel_{t})" for t in others)
        actions.extend(
            [
                act(
                    f"build_{s}",
                    f"not hotel_{s} and {s} < 4 and cash >= 150 and bank_houses > 0 and {even_buy}",
                    effect(s, f"{s} + 1"),
                    effect("cash", "cash - 150"),
                    effect("bank_houses", "bank_houses - 1"),
                ),
                act(
                    f"sell_{s}",
                    f"not hotel_{s} and {s} > 0 and {even_sell}",
                    effect(s, f"{s} - 1"),
                    effect("cash", "cash + 75"),
                    effect("bank_houses", "bank_houses + 1"),
                ),
                act(
                    f"upgrade_{s}",
                    f"not hotel_{s} and {s} == 4 and {developed} and cash >= 150 and bank_hotels > 0",
                    effect(s, 0),
                    effect(f"hotel_{s}", True),
                    effect("cash", "cash - 150"),
                    effect("bank_houses", "bank_houses + 4"),
                    effect("bank_hotels", "bank_hotels - 1"),
                ),
                act(
                    f"downgrade_{s}",
                    f"hotel_{s} and bank_houses >= 4",
                    effect(s, 4),
                    effect(f"hotel_{s}", False),
                    effect("cash", "cash + 75"),
                    effect("bank_houses", "bank_houses - 4"),
                    effect("bank_hotels", "bank_hotels + 1"),
                ),
            ]
        )
    actions.append(act("resume", True, effect("closed", True)))
    invariants = ["bank_houses + other_houses + kentucky + indiana + illinois == 32"]
    for s in streets:
        invariants.append(f"not hotel_{s} or {s} == 0")
        for t in streets:
            if s != t:
                invariants.append(
                    f"hotel_{t} or (not hotel_{s} and {s} <= {t} + 1) or (hotel_{s} and {t} == 4)"
                )
    model = game_model("monopoly", state, actions, "closed", invariants)
    full = "build_kentucky build_indiana build_illinois"
    hot = full + " upgrade_illinois"
    m = mutant
    mutants = [
        m(
            "House speculation has a zero-cost cycle",
            [["actions.sell_kentucky.effects.1.value", "cash + 150"]],
            "A",
            3,
            "A house is bought and sold back.",
            "Both inventory and cash return exactly to their initial values.",
            "build_kentucky sell_kentucky",
            "allowed and cycle and cash == 600",
            "Pay half the printed house cost on sale.",
            "monopoly-house-roundtrip",
        ),
        m(
            "Free house construction",
            [["actions.build_indiana.effects.1.value", "cash"]],
            "B",
            1,
            "The owner builds on Indiana.",
            "A fourth house appears while cash stays at 600.",
            "build_indiana",
            "indiana == 4 and cash == 600",
            "Debit the deed's 150 construction cost.",
            "monopoly-free-building",
        ),
        m(
            "Sale creates cash but leaves the house",
            [["actions.sell_kentucky.effects.0.value", "kentucky"]],
            "B",
            1,
            "A physical house is sold back to the bank.",
            "The same house can be sold again.",
            "sell_kentucky",
            "kentucky == 3 and cash == 675",
            "Remove the token when paying its resale price.",
            "monopoly-repeated-sale",
        ),
        m(
            "An uneven sale is authorized",
            [["actions.sell_indiana.guard", "not hotel_indiana and indiana > 0"]],
            "D",
            3,
            "Kentucky was built up to four first.",
            "Indiana may be cut to two while Kentucky has four.",
            "build_kentucky sell_indiana",
            "kentucky == 4 and indiana == 2",
            "Sell evenly across the set.",
            "monopoly-uneven-liquidation",
        ),
        m(
            "A house sale consumes more bank inventory",
            [["actions.sell_illinois.effects.2.value", "bank_houses - 1"]],
            "E",
            2,
            "Selling Illinois should return its token to the bank.",
            "Bank and street both lose one house.",
            "sell_illinois",
            "illinois == 2 and bank_houses == 2",
            "Move the sold token back to the bank.",
            "monopoly-token-direction",
        ),
        m(
            "Last 150 cannot buy a hotel",
            [
                [
                    "actions.upgrade_illinois.guard",
                    actions[10]["guard"].replace("cash >= 150", "cash > 150"),
                ]
            ],
            "F",
            4,
            "The set has four houses on each street and exactly 150 cash.",
            "The final affordable upgrade is rejected.",
            hot,
            "not allowed and cash == 150 and illinois == 4",
            "Include exact payment in the affordability check.",
            "monopoly-exact-upgrade-price",
        ),
        m(
            "Hotel upgrade destroys the returned houses",
            [["actions.upgrade_illinois.effects.3.value", "bank_houses"]],
            "G",
            4,
            "All three streets reach four houses, exhausting the bank's stock. A hotel replaces four houses.",
            "Hotel appears but no houses return to the bank.",
            hot,
            "hotel_illinois and bank_houses == 0",
            "Return the spent four houses even when the construction stock was empty.",
            "monopoly-hotel-supply-exchange",
        ),
        m(
            "Sale of a hotel omits the four replacement houses",
            [["actions.downgrade_illinois.effects.0.value", 0]],
            "G",
            5,
            "The owner sells a newly built hotel and the bank supplies its four houses.",
            "Bank supply falls with no buildings restored to Illinois.",
            hot + " downgrade_illinois",
            "not hotel_illinois and illinois == 0 and bank_houses == 0",
            "Convert the sold hotel to four physical houses on the same street.",
            "monopoly-hotel-liquidation",
        ),
        m(
            "Upgrade is allowed before the third street is ready",
            [
                [
                    "actions.upgrade_kentucky.guard",
                    "kentucky == 4 and indiana == 4 and cash >= 150 and bank_hotels > 0",
                ]
            ],
            "G",
            4,
            "Two of the three streets have four houses.",
            "A hotel coexists with a street developed to only three.",
            "build_kentucky build_indiana upgrade_kentucky",
            "hotel_kentucky and illinois == 3",
            "Require the entire color set at four houses or already upgraded.",
            "monopoly-incomplete-set-upgrade",
        ),
        m(
            "Hotel sale creates a second hotel token",
            [["actions.downgrade_illinois.effects.1.value", True]],
            "G",
            5,
            "Three streets are brought to four and the owner upgrades then liquidates one hotel.",
            "Sold hotel remains on the street together with the four exchanged houses.",
            hot + " downgrade_illinois",
            "hotel_illinois and illinois == 4",
            "Remove the hotel when returning it to bank inventory.",
            "monopoly-hotel-token-ownership",
        ),
    ]
    controls = [
        control(
            "Empty bank still permits a hotel upgrade",
            [],
            hot,
            "hotel_illinois and bank_houses == 4 and cash == 0",
            "A hotel requires a hotel token; a bank house is unnecessary.",
        ),
        control(
            "Selling returns only half cost",
            initials(kentucky=4, cash=450, bank_houses=2),
            "sell_kentucky",
            "cash == 525 and kentucky == 3 and bank_houses == 3",
            "Checkpoint after Kentucky was built.",
        ),
        control(
            "Next street must catch up",
            initials(kentucky=4, cash=450, bank_houses=2),
            "build_kentucky",
            "not allowed and cash == 450",
            "Kentucky already has the maximum four houses.",
        ),
        control(
            "Hotel sale restores four houses",
            initials(
                kentucky=4,
                indiana=4,
                illinois=0,
                hotel_illinois=True,
                cash=0,
                bank_hotels=11,
                bank_houses=4,
            ),
            "downgrade_illinois",
            "illinois == 4 and not hotel_illinois and cash == 75 and bank_houses == 0",
            "Entry after completing and upgrading the red set.",
        ),
        control(
            "Owner can stop buying and resume board play",
            [["actions.resume.guard", "cash >= 0"]],
            "sell_indiana resume",
            "terminal and cash == 675 and indiana == 2",
            "Property management is optional and its end is the slice boundary.",
        ),
    ]
    return {
        "slug": "monopoly",
        "name": "Monopoly",
        "split": "dev",
        "source": "https://www.hasbro.com/common/documents/dad288661c4311ddbd0b0800200c9a66/97DF546B6BF64A70A2A759D3FA5BD804.pdf",
        "edition": "Hasbro US C1009, 101C100900, ©1935/2016, printed file 2017-02-15",
        "sections": "Buildings, Selling Buildings, property deeds for Kentucky / Indiana / Illinois, bank contents.",
        "mapping": {
            "Reachable entry": "Owner collected the red set and evenly bought three houses on each; other owners built twenty houses, e.g. five on each of four complete sets distributed evenly within each. Original stock 32 houses/12 hotels. Cash 600 can be arranged through legal trades.",
            "Construction / liquidation": "build_* and sell_* respect even development; each red street costs 150 to develop and returns 75 per sold house.",
            "Hotel exchange": "upgrade_* uses four existing houses per upgraded street, one hotel and 150. downgrade_* returns the hotel and replaces it with four bank houses.",
        },
        "limits": [
            "One owner's optional property-management window in a multi-player game. resume returns to board play and is terminal for this window. Dice, rents, mortgages, auctions for scarce stock, trades and bankruptcy victory are outside the slice. No rival is bidding for these tokens."
        ],
        "model": model,
        "mutants": mutants,
        "controls": controls,
    }


GAMES = [connect_four(), othello(), uno(), monopoly()]

for _game, _sentences in zip(
    GAMES,
    [
        [
            "On your turn, drop one disc of your color into an open column.",
            "자기 차례에는 빈칸이 남은 열에 자기 색 원반 하나를 떨어뜨립니다.",
        ],
        [
            "If neither player can make a capturing placement, end the game.",
            "두 선수 모두 상대 돌을 뒤집는 착수를 할 수 없으면 경기가 끝납니다.",
        ],
        [
            "A player who unsuccessfully challenges a Wild Draw Four draws six cards.",
            "와일드 드로 포에 이의를 제기했다가 실패한 플레이어는 여섯 장을 뽑습니다.",
        ],
        [
            "A house sold back to the bank pays half its purchase price.",
            "집을 은행에 되팔면 그 집 구입가의 절반을 받습니다.",
        ],
    ],
    strict=True,
):
    _game["prose_inputs"] = _sentences

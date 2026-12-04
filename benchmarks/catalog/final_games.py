"""Publisher-based holdout material. Never imported by the analysis worker."""

from collections import Counter, deque
from itertools import chain


def integer(value, maximum):
    return {"type": "int", "min": 0, "max": maximum, "initial": value}


def flag(value=False):
    return {"type": "bool", "initial": value}


def assign(field, value):
    return {"set": field, "value": value}


def mutation(
    title,
    family,
    edits,
    category,
    level,
    condition,
    abnormal,
    steps,
    check,
    fix,
    severity="high",
):
    return {
        "title": title,
        "family": family,
        "edits": edits,
        "category": category,
        "level": level,
        "condition": condition,
        "abnormal": abnormal,
        "witness": steps.split(),
        "check": check,
        "fix": fix,
        "severity": severity,
    }


def control(title, edits, steps, check, condition):
    return {
        "title": title,
        "edits": edits,
        "witness": steps.split(),
        "check": check,
        "condition": condition,
    }


def model(slug, state, actions, terminal, invariants):
    return {
        "schema_version": 1,
        "id": slug,
        "actors": ["table"],
        "state": state,
        "reward": {"min": 0, "max": 800, "initial": 0},
        "contribution": {"plays": {"min": 0, "max": 100, "initial": 0}},
        "actions": actions,
        "normal_actions": [a["id"] for a in actions],
        "terminal": terminal,
        "invariants": invariants,
    }


def field_edit(m, action, field, value, key="value"):
    effects = next(a for a in m["actions"] if a["id"] == action)["effects"]
    index = next(i for i, effect in enumerate(effects) if effect.get("set") == field)
    return [f"actions.{action}.effects.{index}.{key}", value]


# Solo Deluxe rules permit optimizing one's own score. Ten boxes are already filled.
# Aces=3, Twos=4, Threes=9, Fours=12, Fives=5; other five already filled boxes
# include Yahtzee=50. The stored score is incremental from this checkpoint.
def make_yahtzee():
    state = {
        "rolls": integer(0, 4),
        "six_points": integer(0, 30),
        "pips": integer(0, 30),
        "five_kind": flag(),
        "straight": flag(),
        "prior_fifty": flag(True),
        "six_used": flag(),
        "chance_used": flag(),
        "straight_used": flag(),
        "upper_base": integer(33, 75),
        "entries": integer(0, 5),
    }
    actions = []
    # Each is a realizable roll of all five dice. Probabilities are not assigned.
    for name, faces in (
        ("throw_sixes", (6, 6, 6, 6, 6)),
        ("throw_run", (2, 3, 4, 5, 6)),
        ("throw_pair", (1, 1, 1, 6, 6)),
    ):
        values = {
            "rolls": "rolls + 1",
            "six_points": faces.count(6) * 6,
            "pips": sum(faces),
            "five_kind": len(set(faces)) == 1,
            "straight": len(set(faces)) == 5 and max(faces) - min(faces) == 4,
        }
        actions.append(
            {
                "id": name,
                "guard": "rolls < 3",
                "effects": [assign(k, v) for k, v in values.items()],
            }
        )
    for name, used, scoring in (
        (
            "enter_six",
            "six_used",
            [
                {"add_reward": "six_points"},
                {"if": "upper_base + six_points >= 63", "add_reward": 35},
            ],
        ),
        ("enter_chance", "chance_used", [{"add_reward": "pips"}]),
        (
            "enter_straight",
            "straight_used",
            [{"if": "straight or (five_kind and six_used)", "add_reward": 40}],
        ),
    ):
        guard = f"rolls > 0 and not {used}"
        if used != "six_used":
            guard += " and (not five_kind or six_used)"
        actions.append(
            {
                "id": name,
                "guard": guard,
                "effects": [
                    assign(used, True),
                    assign("rolls", 0),
                    assign("entries", "entries + 1"),
                    {"if": "five_kind and prior_fifty", "add_reward": 100},
                    *scoring,
                ],
            }
        )
    terminal = "six_used and chance_used and straight_used"
    m = model(
        "scorecard",
        state,
        actions,
        terminal,
        [
            "rolls <= 3",
            "entries <= 3",
            "entries != 0 or (not six_used and not chance_used and not straight_used)",
            "entries != 3 or (six_used and chance_used and straight_used)",
        ],
    )
    mutants = [
        mutation(
            "Rerolls stop consuming the throw allowance",
            "reroll-counter-stall",
            [field_edit(m, "throw_pair", "rolls", 1)],
            "A",
            3,
            "Repeat the same reroll outcome in one turn.",
            "The reroll can return to the identical position forever.",
            "throw_pair throw_pair",
            "allowed and cycle",
            "Increment the roll count on every reroll.",
        ),
        mutation(
            "Chance pays the score of an upper category",
            "chance-pip-aggregation",
            [["actions.enter_chance.effects.4.add_reward", "six_points"]],
            "B",
            1,
            "Bank a 2,3,4,5,6 roll as Chance.",
            "The five dice are recorded as six points.",
            "throw_run enter_chance",
            "allowed and reward == 6",
            "Use the pip total for Chance.",
            "medium",
        ),
        mutation(
            "One open lower box is ignored in the end test",
            "scorecard-completion",
            [["terminal", "six_used and chance_used"]],
            "C",
            3,
            "Complete Sixes and Chance while Large Straight remains empty.",
            "The scorecard closes after twelve categories.",
            "throw_sixes enter_six throw_pair enter_chance",
            "terminal and not straight_used",
            "Require every category.",
        ),
        mutation(
            "One lower box can accept successive entries",
            "scorecard-slot-reuse",
            [
                [
                    "actions.enter_chance.guard",
                    "rolls > 0 and (not five_kind or six_used)",
                ]
            ],
            "D",
            3,
            "Score Chance twice on two turns.",
            "Two rounds increase the same category.",
            "throw_pair enter_chance throw_run enter_chance",
            "allowed and chance_used and entries == 2 and not six_used and not straight_used",
            "Require an unfilled Chance box.",
        ),
        mutation(
            "Filling a straight erases a scoring turn",
            "scorecard-turn-bookkeeping",
            [field_edit(m, "enter_straight", "entries", "entries")],
            "E",
            2,
            "Fill Large Straight from the natural run.",
            "A box is filled but the posted turn count is zero.",
            "throw_run enter_straight",
            "straight_used and entries == 0",
            "Increment the round register on each entry.",
            "medium",
        ),
        mutation(
            "Three prior throws still permit another roll",
            "fourth-throw-at-limit",
            [["actions.throw_run.guard", "rolls <= 3"]],
            "F",
            4,
            "Keep all five dice available for a fourth throw.",
            "The roll counter reaches four.",
            "throw_run throw_run throw_run throw_run",
            "allowed and rolls == 4",
            "Require fewer than three throws.",
        ),
        mutation(
            "Exact upper threshold loses the upper bonus",
            "upper-subtotal-equality",
            [["actions.enter_six.effects.5.if", "upper_base + six_points > 63"]],
            "F",
            4,
            "The subtotal of 33 receives 30 Sixes points.",
            "The 35-point award is absent at exactly 63.",
            "throw_sixes enter_six",
            "reward == 130 and six_used",
            "Use an inclusive threshold.",
            "medium",
        ),
        mutation(
            "A repeated Yahtzee bypasses the mandatory upper box",
            "forced-joker-placement",
            [["actions.enter_straight.guard", "rolls > 0 and not straight_used"]],
            "G",
            3,
            "The Yahtzee category already holds 50 and Sixes is open.",
            "A five-of-sixes fills Large Straight first.",
            "throw_pair throw_sixes enter_straight",
            "allowed and five_kind and straight_used and not six_used",
            "Route a repeated Yahtzee to its matching open upper box.",
        ),
        mutation(
            "Joker recognition disappears when the roll has no natural run",
            "joker-wild-scoring",
            [["actions.enter_straight.effects.4.if", "straight"]],
            "G",
            5,
            "Fill Sixes, roll another five-of-sixes, then use the lower straight box.",
            "The valid Joker earns its bonus but loses the 40 straight points.",
            "throw_sixes enter_six throw_sixes enter_straight",
            "allowed and entries == 2 and reward == 265",
            "Pay the straight value for an eligible Joker.",
        ),
        mutation(
            "Bonus eligibility expires after the matching upper box is filled",
            "repeated-bonus-eligibility",
            [
                [
                    "actions.enter_chance.effects.3.if",
                    "five_kind and prior_fifty and not six_used",
                ]
            ],
            "G",
            5,
            "Use five-of-sixes for Sixes and another for Chance.",
            "The second five-of-kind loses its 100-point bonus.",
            "throw_sixes enter_six throw_sixes enter_chance",
            "allowed and entries == 2 and reward == 195",
            "Use the original Yahtzee category score for bonus eligibility.",
        ),
    ]
    controls = [
        control(
            "Published final three boxes",
            [],
            "throw_sixes enter_six throw_sixes enter_straight",
            "reward == 305 and entries == 2",
            "A matching upper box is filled before using the Joker.",
        ),
        control(
            "Yahtzee previously scored zero",
            [["state.prior_fifty.initial", False]],
            "throw_sixes enter_six throw_sixes enter_straight",
            "reward == 105 and entries == 2",
            "A zero still permits Joker category scoring without the extra 100.",
        ),
        control(
            "Deliberate zero in a straight",
            [["state.upper_base.initial", 34]],
            "throw_pair enter_straight",
            "straight_used and reward == 0 and entries == 1",
            "An unmatched roll may score zero in an open box. Upper subtotal 34 is attainable (4+4+9+12+5).",
        ),
        control(
            "Voluntarily stop after first roll",
            [["state.upper_base.initial", 30]],
            "throw_run enter_chance",
            "chance_used and entries == 1 and reward == 20",
            "One roll is sufficient; upper subtotal 30 can be 0+4+9+12+5.",
        ),
        control(
            "Repeated roll within turn",
            [["state.upper_base.initial", 36]],
            "throw_pair throw_pair throw_run enter_straight",
            "reward == 40 and entries == 1",
            "The same outcome can recur; three rolls remain legal. Subtotal 36 can be 3+4+12+12+5.",
        ),
    ]
    return {
        "slug": "yahtzee",
        "prose_inputs": [
            "한 차례에 주사위를 최대 세 번 던질 수 있다.",
            "On a turn you may roll the dice up to three times.",
        ],
        "name": "Yahtzee",
        "split": "final",
        "source": "https://www.hasbro.com/common/instruct/Yahtzee_Deluxe_Edition_2004.pdf",
        "edition": "Hasbro / Parker Brothers, USA, Deluxe Edition (2004)",
        "sections": "Rolling the Dice; Upper Section; Chance; Yahtzee Bonus; Joker Rules; Ending a Game; Solo Play.",
        "mapping": {
            "Solo endgame checkpoint": "Ten of thirteen boxes filled; six_used, chance_used, straight_used track the remaining three. Earlier scores are fixed offsets.",
            "Roll and bank": "throw_* branches choose feasible five-dice results; enter_* uses the last roll and closes that turn.",
            "Scoring": "reward records incremental category values and earned bonuses. upper_base=33; prior_fifty records eligibility for repeated Yahtzees.",
        },
        "limits": [
            "Three roll outcomes and the last three solo turns only. No weighted distributions, selective holds, complete scorecard, or multiplayer comparisons.",
            "The earned upper bonus is booked on filling the last upper box, equivalent to end tally for this slice. No model for other Yahtzee editions.",
        ],
        "model": m,
        "mutants": mutants,
        "controls": controls,
    }


PITS = tuple(chain(range(6), range(7, 13)))
LABELS = (
    "s0",
    "s1",
    "s2",
    "s3",
    "s4",
    "s5",
    "south_home",
    "n0",
    "n1",
    "n2",
    "n3",
    "n4",
    "n5",
    "north_home",
)
OPENING = [
    3,
    10,
    0,
    9,
    12,
    3,
    11,
    2,
    10,
    4,
    11,
    0,
    12,
    1,
    9,
    2,
    7,
    5,
    9,
    0,
    10,
    0,
    7,
    3,
    9,
    4,
    7,
    5,
    12,
    1,
    8,
    12,
    10,
]


def board_picks(board, side):
    if not any(board[:6]) or not any(board[7:13]):
        return []
    return [i for i in range(side * 7, side * 7 + 6) if board[i]]


def sow(board, side, pit):
    """Literal physical reference using one stone per iteration and both home cups."""
    assert pit in board_picks(board, side)
    new = list(board)
    hand = new[pit]
    new[pit] = 0
    pos = pit
    home = 6 + 7 * side
    while hand:
        pos = (pos + 1) % 14
        if pos == (home + 7) % 14:
            continue
        new[pos] += 1
        hand -= 1
    capture = side * 7 <= pos < side * 7 + 6 and new[pos] == 1
    if capture:
        opposite = 12 - pos
        new[home] += 1 + new[opposite]
        new[pos] = new[opposite] = 0
    return (
        tuple(new),
        side if pos == home else 1 - side,
        (side, pit, board[pit], capture),
    )


def action_name(key):
    _, pit, count, capture = key
    return f"{LABELS[pit]}_{count}_" + ("take" if capture else "sow")


def sow_action(key):
    side, pit, count, capture = key
    home = 6 + 7 * side
    ring = [(pit + i) % 14 for i in range(1, 15) if (pit + i) % 14 != (home + 7) % 14]
    drops = Counter(ring[:count])
    end = ring[count - 1]
    guard = f"turn == {side} and {LABELS[pit]} == {count}"
    if side * 7 <= end < side * 7 + 6:
        guard += f" and {LABELS[end]} " + ("== 0" if capture else "> 0")
    writes = {pit: 0}
    for slot, n in drops.items():
        writes[slot] = f"{LABELS[slot]} + {n}"
    if capture:
        opp = 12 - end
        writes[home] = f"{LABELS[home]} + {LABELS[opp]} + {drops[home] + 1}"
        writes[opp] = writes[end] = 0
    return {
        "id": action_name(key),
        "guard": guard,
        "effects": [
            assign(LABELS[slot], value) for slot, value in sorted(writes.items())
        ]
        + [assign("turn", side if end == home else 1 - side)],
    }


def make_mancala():
    opening_board = tuple(0 if i in (6, 13) else 4 for i in range(14))
    start, turn = opening_board, 0
    for pit in OPENING:
        start, turn, _ = sow(start, turn, pit)
    assert start == (1, 0, 1, 1, 1, 0, 18, 0, 0, 1, 0, 3, 0, 22) and turn == 0
    queue = deque([(start, turn)])
    reached = {(start, turn)}
    keys = set()
    while queue:
        board, side = queue.popleft()
        for pit in board_picks(board, side):
            child, new_side, key = sow(board, side, pit)
            keys.add(key)
            if (child, new_side) not in reached:
                reached.add((child, new_side))
                queue.append((child, new_side))
    assert len(reached) == 87 and len(keys) == 15
    state = {name: integer(start[i], 48) for i, name in enumerate(LABELS)}
    state["turn"] = integer(0, 1)
    empty_south = "(" + " + ".join(LABELS[:6]) + " == 0)"
    empty_north = "(" + " + ".join(LABELS[7:13]) + " == 0)"
    terminal = f"{empty_south} or {empty_north}"
    m = model(
        "sowing",
        state,
        [sow_action(k) for k in sorted(keys)],
        terminal,
        [" + ".join(LABELS) + " == 48"],
    )
    # Couple removal and credit so the wrong-pit transfer remains conservative.
    source_effects = next(a["effects"] for a in m["actions"] if a["id"] == "s2_1_take")
    wrong_capture = [dict(e) for e in source_effects]
    for e in wrong_capture:
        if e["set"] == "south_home":
            e["value"] = "south_home + n3 + 1"
        elif e["set"] == "n2":
            e["set"] = "n3"
    mutants = [
        mutation(
            "Ordinary sow can pass without touching a stone",
            "sowing-null-move",
            [["actions.s2_1_sow.effects", []]],
            "A",
            2,
            "Choose the occupied third southern pit.",
            "Neither turn nor board advances, so the same choice remains legal.",
            "s2_1_sow s2_1_sow",
            "allowed and cycle and turn == 0",
            "Lift the entire source pit, distribute, and yield the turn.",
        ),
        mutation(
            "Captured stones stay on the opponent's row",
            "capture-source-not-cleared",
            [field_edit(m, "s0_1_take", "n4", "n4")],
            "B",
            1,
            "The last seed drops in empty s1 opposite three northern seeds.",
            "South banks four while the northern pile is still playable.",
            "s0_1_take",
            "south_home == 22 and n4 == 3",
            "Clear the opposite pit atomically with the transfer.",
        ),
        mutation(
            "Half the supply prematurely closes the game",
            "half-supply-end",
            [["terminal", f"({terminal}) or north_home >= 24"]],
            "C",
            4,
            "North banks exactly 24 while both players have playable pits.",
            "Remaining southern sowing choices disappear.",
            "s3_1_sow n2_1_take",
            "terminal and n4 > 0 and s4 > 0",
            "Apply this edition's empty-side condition.",
        ),
        mutation(
            "Northern player moves during the southern turn",
            "wrong-side-pick",
            [["actions.n4_3_sow.guard", "n4 == 3"]],
            "D",
            1,
            "The fifth northern pit is occupied before South has played.",
            "North takes the opening move from the checkpoint.",
            "n4_3_sow",
            "allowed and prev_turn == 0 and n4 == 0",
            "Enforce the active side when picking.",
        ),
        mutation(
            "Sowing continues after the other row empties",
            "empty-row-continuation",
            [["terminal", f"{empty_south} and {empty_north}"]],
            "E",
            3,
            "South captures three stones and North then empties its row.",
            "South distributes stones even though the game has ended.",
            "s0_1_take n2_1_take s3_1_sow",
            "allowed and s4 == 2 and n2 == 0 and n4 == 0",
            "End when either row empties.",
        ),
        mutation(
            "An empty opposite pit suppresses the legal single capture",
            "empty-opposite-capture",
            [
                [
                    "actions.s4_1_take.guard",
                    "turn == 0 and s4 == 1 and s5 == 0 and n0 > 0",
                ]
            ],
            "F",
            4,
            "Last seed goes into empty s5 with n0 empty.",
            "A legal one-stone capture is unavailable.",
            "s4_1_take",
            "not allowed and s4 == 1",
            "Keep the edition's empty-opposite capture.",
        ),
        mutation(
            "One sow leaves a stone in its source pit",
            "two-seed-pickup",
            [field_edit(m, "s0_2_sow", "s0", 1)],
            "B",
            3,
            "North sows across the end of the board, leaving two in s0; South sows both.",
            "The destination pits and source together gain an extra seed.",
            "s3_1_sow n4_3_sow s0_2_sow",
            "allowed and s0 == 1 and s2 == 2",
            "Empty the entire selected pit.",
        ),
        mutation(
            "A crossing move earns another northern turn",
            "passing-home-extra-go",
            [field_edit(m, "n4_3_sow", "turn", 1)],
            "G",
            4,
            "North passes through its store and deposits its last seed on the southern side; then it immediately sows again.",
            "The intermediate store deposit incorrectly enables another northern move.",
            "s3_1_sow n4_3_sow n5_1_sow",
            "allowed and turn == 1 and north_home == 24",
            "Determine the next player from the last destination.",
        ),
        mutation(
            "Capture takes stones from the adjacent northern pit",
            "opposite-pit-orientation",
            [["actions.s2_1_take.effects", wrong_capture]],
            "G",
            5,
            "South empties s3, North distributes, and South's last stone now lands in s3 opposite n2.",
            "The orientation error captures from n3 and leaves the actual opposing stone in place.",
            "s3_1_sow n4_3_sow s2_1_take",
            "allowed and n2 == 1 and south_home == 19",
            "Mirror the landing pit across the rows before transferring the stones.",
        ),
        mutation(
            "An extra southern move disappears mid-sequence",
            "home-landing-chain",
            [field_edit(m, "s4_2_sow", "turn", 1)],
            "G",
            5,
            "Build two seeds in s4, survive a northern capture and land the last seed in the southern store.",
            "North can intervene between two consecutive southern home landings.",
            "s3_1_sow n2_1_take s4_2_sow n4_3_sow",
            "allowed and n4 == 0 and s5 == 1",
            "Retain the active side after landing the final seed in its store.",
        ),
    ]

    def checkpoint(path):
        board, side = start, turn
        for p in path:
            board, side, _ = sow(board, side, p)
        changes = [
            [f"state.{name}.initial", board[i]]
            for i, name in enumerate(LABELS)
            if board[i] != start[i]
        ]
        if side != turn:
            changes.append(["state.turn.initial", side])
        return changes

    controls = [
        control(
            "Starting position's legal capture",
            [],
            "s0_1_take",
            "south_home == 22 and n4 == 0 and turn == 1",
            "Bank the landing seed and all three opposite stones.",
        ),
        control(
            "Legal consecutive home landings",
            checkpoint([3, 9]),
            "s4_2_sow s5_1_sow",
            "turn == 0 and south_home == 20",
            "Two separate deposits end in the moving side's store.",
        ),
        control(
            "No opposite stones at capture",
            checkpoint([4, 9]),
            "s3_1_take",
            "south_home == 20 and s4 == 0",
            "The 2006 printed rule also puts the capturing seed in the store.",
        ),
        control(
            "Cross the store en route",
            checkpoint([2]),
            "n4_3_sow",
            "s0 == 2 and north_home == 23 and turn == 0",
            "Drop one in own store and continue around the ring.",
        ),
        control(
            "Legitimate finish with pits still occupied",
            checkpoint([0]),
            "n2_1_take",
            "terminal and s3 == 1 and s4 == 1 and north_home == 24",
            "The game ends on an empty row; this rule sheet awards the larger home-cup total.",
        ),
    ]
    return {
        "slug": "mancala",
        "prose_inputs": [
            "마지막 돌이 자기 홈에 들어가면 한 번 더 차례를 갖는다.",
            "Take another turn when the last stone lands in your own home cup.",
        ],
        "name": "Mancala Mania",
        "split": "final",
        "source": "https://www.hasbro.com/common/instruct/BE3C134F-D56F-E112-4024DF451E0337E2.pdf",
        "edition": "Cranium Grab & Go Mancala Mania, USeng01 (2006), traditional game",
        "sections": "Mancala, Get Ready / How to Play / How to Win, sheet 1. Stone Sprint and purple-stone twist excluded.",
        "mapping": {
            "Four stones per ordinary pit, two empty homes": "Verified opening prefix (counterclockwise array indices 0..13 in sowing order; homes 6 and 13): "
            + str(OPENING),
            "Pick, sow, capture, extra turn": "One atomic action per reachable side, pit, seed count and capture branch. The table actor dispatches according to turn (0 South or 1 North).",
            "End and result": "Either row empty is terminal; compare south_home and north_home. No sweep step in this sheet.",
        },
        "limits": [
            "Full continuation of a specific legally reached endgame, 87 distinct board/side positions; other opening branches and variant games are outside the slice.",
            "Print gives the most-stones criterion only; an equal home-cup count has no uniquely specified winner here.",
        ],
        "model": m,
        "mutants": mutants,
        "controls": controls,
    }


GAMES = [make_yahtzee(), make_mancala()]


def verify_pit_continuations(ref):
    """Compare every domain transition including disabled choices with physical sowing."""
    row = ref.initial["table"]
    start = tuple(row[k] for k in LABELS), row["turn"]
    seen = {start}
    queue = deque([start])
    edges = 0
    while queue:
        board, side = queue.popleft()
        current = {
            "table": {**row, **dict(zip(LABELS, board, strict=True)), "turn": side}
        }
        allowed = {}
        for action in ref.actions:
            after, accepted = ref.step(current, action)
            if accepted:
                allowed[action] = after["table"]
        expected = set()
        for pit in board_picks(board, side):
            child, new_side, key = sow(board, side, pit)
            name = action_name(key)
            assert tuple(allowed[name][k] for k in LABELS) == child
            assert allowed[name]["turn"] == new_side
            expected.add(name)
            edges += 1
            if (child, new_side) not in seen:
                queue.append((child, new_side))
                seen.add((child, new_side))
        assert allowed.keys() == expected
    return len(seen), edges


if __name__ == "__main__":
    from oracle import Reference

    print(
        "Mancala positions, legal edges:",
        verify_pit_continuations(Reference(GAMES[1]["model"])),
    )

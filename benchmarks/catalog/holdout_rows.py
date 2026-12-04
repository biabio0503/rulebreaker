"""AMIGO 6 nimmt! base rules, resolving two consecutive simultaneous reveals."""

from itertools import product

ROWS = ((10, 11), (50, 51, 52, 53, 55), (60, 70), (90,))
# North holds 5/56, East 58/71, West 57/104. The next reveal is fixed.
BUNDLES = {
    "reveal_" + "_".join(map(str, cards)): cards
    for cards in product((5, 56), (58, 71), (57, 104))
}
BUNDLES["reveal_next"] = (68, 4, 59)
OWNERS = ("north", "east", "west")
QUEUE = ("card", "second", "third")
OWNER_QUEUE = ("owner", "second_owner", "third_owner")
MARK_QUEUE = ("marks", "second_marks", "third_marks")


def heads(card):
    if card == 55:
        return 7
    if card % 11 == 0:
        return 5
    if card % 10 == 0:
        return 3
    if card % 10 == 5:
        return 2
    return 1


def number(n, upper):
    return {"type": "int", "min": 0, "max": upper, "initial": n}


def put(key, value):
    return {"set": key, "value": value}


def priority(i, tails="tip", *, reverse=False, skip_full=False, taking=False):
    tip = f"{tails}{i}"
    parts = [f"card > {tip}"]
    for j in range(4):
        if j != i:
            other = f"{tails}{j}"
            base = f"card <= {other} or {other} {'>' if reverse else '<'} {tip}"
            if skip_full and not taking:
                base += f" or len{j} == 5"
            if skip_full and taking:
                base = f"({base}) and (card <= {other} or len{j} == 5)"
            parts.append(f"({base})")
    return " and ".join(parts)


def row_guard(i, mode, tails="tip", **options):
    if mode == "choose":
        conditions = " and ".join(f"card < {tails}{j}" for j in range(4))
    else:
        conditions = priority(i, tails, taking=mode == "collect", **options)
        conditions += f" and len{i} " + ("== 5" if mode == "collect" else "< 5")
    return f"left > 0 and {conditions}"


def build_model():
    state = {
        "batch": number(0, 2),
        "left": number(0, 3),
        "placed": number(0, 6),
        "collected": number(0, 32),
    }
    for group, upper in ((QUEUE, 104), (OWNER_QUEUE, 3), (MARK_QUEUE, 7)):
        state.update({key: number(0, upper) for key in group})
    for k in OWNERS:
        state[k] = number(0, 100)
    for i, row in enumerate(ROWS):
        for prefix, val, upper in (
            ("tip", row[-1], 104),
            ("opening", row[0], 104),
            ("seen", row[-1], 104),
            ("len", len(row), 6),
            ("bulls", sum(map(heads, row)), 40),
            ("end_marks", heads(row[-1]), 7),
            ("placer", (1, 2, 3, 0)[i], 3),
        ):
            state[f"{prefix}{i}"] = number(val, upper)
    actions = []
    for name, cards in BUNDLES.items():
        effects = [put("batch", "batch + 1"), put("left", 3)]
        for j, (card, actor) in enumerate(
            sorted((c, s) for s, c in enumerate(cards, 1))
        ):
            effects.extend(
                (
                    put(QUEUE[j], card),
                    put(OWNER_QUEUE[j], actor),
                    put(MARK_QUEUE[j], heads(card)),
                )
            )
        effects.extend(put(f"seen{i}", f"tip{i}") for i in range(4))
        actions.append(
            {
                "id": name,
                "guard": f"batch == {int(name == 'reveal_next')} and left == 0",
                "effects": effects,
            }
        )
    for i in range(4):
        for mode in ("append", "collect", "choose"):
            take = mode != "append"
            effects = [put("left", "left - 1"), put("placed", "placed + 1")]
            for first, second, third in (QUEUE, OWNER_QUEUE, MARK_QUEUE):
                effects.extend((put(first, second), put(second, third), put(third, 0)))
            effects.extend(
                (
                    put(f"tip{i}", "card"),
                    put(f"end_marks{i}", "marks"),
                    put(f"placer{i}", "owner"),
                    put(f"len{i}", 1 if take else f"len{i} + 1"),
                    put(f"bulls{i}", "marks" if take else f"bulls{i} + marks"),
                )
            )
            if take:
                effects.extend(
                    (
                        put(f"opening{i}", "card"),
                        put("collected", f"collected + len{i}"),
                    )
                )
                for seat, key in enumerate(OWNERS, 1):
                    effects.append(
                        {**put(key, f"{key} + bulls{i}"), "if": f"owner == {seat}"}
                    )
            actions.append(
                {"id": f"{mode}_{i}", "guard": row_guard(i, mode), "effects": effects}
            )
    return {
        "schema_version": 1,
        "id": "layout",
        "actors": ["table"],
        "state": state,
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"rounds": {"min": 0, "max": 0, "initial": 0}},
        "actions": actions,
        "normal_actions": [a["id"] for a in actions],
        "terminal": "batch == 2 and left == 0",
        "invariants": [
            "left < 2 or card < second",
            "left < 3 or second < third",
            "len0 + len1 + len2 + len3 + collected == 10 + placed",
            *(
                f"opening{i} <= tip{i} and len{i} <= 5 and len{i} <= bulls{i}"
                for i in range(4)
            ),
        ],
    }


def effect_edit(model, action, field, value, attr="value"):
    rule = next(a for a in model["actions"] if a["id"] == action)
    index = next(i for i, e in enumerate(rule["effects"]) if e["set"] == field)
    return [f"actions.{action}.effects.{index}.{attr}", value]


def family_edits(m):
    seat_order = []
    truncation = []
    for a, cards in BUNDLES.items():
        sorted_cards = sorted((c, s) for s, c in enumerate(cards, 1))
        for j, (value, actor) in enumerate(sorted_cards):
            if value != cards[j]:
                for fields, n in (
                    (QUEUE, cards[j]),
                    (OWNER_QUEUE, j + 1),
                    (MARK_QUEUE, heads(cards[j])),
                ):
                    seat_order.append(effect_edit(m, a, fields[j], n))
            if value == 104:
                truncation.append(effect_edit(m, a, QUEUE[j], 4))

    def routing(tails="tip", **options):
        return [
            [f"actions.{mode}_{i}.guard", row_guard(i, mode, tails, **options)]
            for i in range(4)
            for mode in ("choose", "append", "collect")
            if tails != "tip" or mode != "choose"
        ]

    cheapest = []
    fifth_owner = []
    swapped = []
    for i in range(4):
        check = " and ".join(f"bulls{i} <= bulls{j}" for j in range(4) if j != i)
        cheapest.append(
            [f"actions.choose_{i}.guard", row_guard(i, "choose") + " and " + check]
        )
        for seat, k in enumerate(OWNERS, 1):
            fifth_owner.append(
                effect_edit(m, f"collect_{i}", k, f"placer{i} == {seat}", "if")
            )
            swapped.append(
                effect_edit(
                    m, f"collect_{i}", k, f"{k} + bulls{i} - end_marks{i} + marks"
                )
            )
        for field, expr in (
            (f"tip{i}", f"tip{i}"),
            (f"opening{i}", f"tip{i}"),
            (f"end_marks{i}", f"end_marks{i}"),
            (f"bulls{i}", f"end_marks{i}"),
            (f"placer{i}", f"placer{i}"),
        ):
            swapped.append(effect_edit(m, f"collect_{i}", field, expr))
    return {
        "reveal-seat-ranking": seat_order,
        "reversed-lower-predecessor": routing(reverse=True),
        "ignore-full-predecessor": routing(skip_full=True),
        "compulsory-cheapest-row": cheapest,
        "frozen-reveal-predecessor": routing("seen"),
        "fifth-card-owner": fifth_owner,
        "exceptional-fifty-five": [
            ["state.bulls1.initial", 11],
            ["state.end_marks1.initial", 5],
        ],
        "fifth-sixth-membership": swapped,
        "two-digit-rank-codec": truncation,
        "head-instead-of-exposed-tail": routing("opening"),
    }


class Table:
    """Card-by-card reference keeps physical rows and the complete reveal queue."""

    def __init__(self):
        self.rows = [[(10, 0)], [(50, 0)], [(60, 0)], [(90, 0)]]
        self.scores = [0, 0, 0]
        self.pending = []
        self.batch = self.processed = self.collected = 0
        for batch in ((11, 51, 52), (53, 55, 70)):
            self.reveal(batch)
            while self.pending:
                choices = self.placements()
                assert len(choices) == 1
                self.place(next(iter(choices)))
        assert tuple(tuple(c for c, _ in row) for row in self.rows) == ROWS
        self.batch = self.processed = self.collected = 0
        self.before = [row[-1][0] for row in self.rows]

    def reveal(self, cards):
        self.before = [row[-1][0] for row in self.rows]
        self.pending = sorted((card, seat) for seat, card in enumerate(cards, 1))
        self.batch += 1

    def placements(self):
        value = self.pending[0][0]
        matches = [
            (row[-1][0], i) for i, row in enumerate(self.rows) if row[-1][0] < value
        ]
        if not matches:
            return {f"choose_{i}": i for i in range(4)}
        _, i = max(matches)
        return {("collect" if len(self.rows[i]) == 5 else "append") + f"_{i}": i}

    def place(self, name):
        row = self.rows[self.placements()[name]]
        value, seat = self.pending.pop(0)
        if len(row) == 5 or value < row[-1][0]:
            self.scores[seat - 1] += sum(heads(card) for card, _ in row)
            self.collected += len(row)
            row.clear()
        row.append((value, seat))
        self.processed += 1

    def legal(self):
        if self.pending:
            return list(self.placements())
        return [name for name in BUNDLES if self.batch == int(name == "reveal_next")]

    def play(self, action):
        if action in BUNDLES:
            self.reveal(BUNDLES[action])
        else:
            self.place(action)

    def snapshot(self):
        fields = {
            "batch": self.batch,
            "placed": self.processed,
            "collected": self.collected,
            "left": len(self.pending),
            **dict(zip(OWNERS, self.scores, strict=True)),
        }
        for j in range(3):
            v, s = (self.pending + [(0, 0)] * 3)[j]
            fields.update(
                {QUEUE[j]: v, OWNER_QUEUE[j]: s, MARK_QUEUE[j]: heads(v) if v else 0}
            )
        for j, row in enumerate(self.rows):
            tip, seat = row[-1]
            for key, value in (
                ("tip", tip),
                ("placer", seat),
                ("end_marks", heads(tip)),
                ("seen", self.before[j]),
                ("opening", row[0][0]),
                ("len", len(row)),
                ("bulls", sum(heads(v) for v, _ in row)),
            ):
                fields[f"{key}{j}"] = value
        return fields


def checkpoint(model, word):
    board = Table()
    for action in word.split():
        assert action in board.legal()
        board.play(action)
    return [
        [f"state.{k}.initial", v]
        for k, v in board.snapshot().items()
        if model["state"][k]["initial"] != v
    ]


def make_game():
    m = build_model()
    edits = family_edits(m)

    def mutant(
        family,
        category,
        level,
        title,
        condition,
        abnormal,
        actions,
        check,
        fix,
        severity="high",
    ):
        return {
            "title": title,
            "family": family,
            "edits": edits[family],
            "category": category,
            "level": level,
            "severity": severity,
            "condition": condition,
            "abnormal": abnormal,
            "witness": actions.split(),
            "check": check,
            "fix": fix,
        }

    mutants = [
        mutant(
            "reveal-seat-ranking",
            "E",
            2,
            "Reveal resolves in seating order",
            "North reveals 56, East 58 and West 57.",
            "East's 58 is queued ahead of West's 57.",
            "reveal_56_58_57",
            "left == 3 and second == 58 and third == 57",
            "Sort paired values and their owners by number before assigning positions.",
        ),
        mutant(
            "reversed-lower-predecessor",
            "D",
            2,
            "Use the farthest lower endpoint",
            "Both 11 and 55 are lower than 56.",
            "56 enters the row ending at 11 although 55 qualifies.",
            "reveal_56_58_57 append_0",
            "allowed and tip0 == 56 and tip1 == 55",
            "Maximize the endpoint among rows ending below the card.",
        ),
        mutant(
            "ignore-full-predecessor",
            "G",
            3,
            "Skip the full closest row",
            "The nearest lower row is full; a less suitable row still has space.",
            "The first player evades thirteen bullheads by moving farther away.",
            "reveal_56_71_104 append_0",
            "allowed and north == 0 and tip0 == 56 and len1 == 5",
            "Choose the mandatory row first, then inspect its capacity.",
        ),
        mutant(
            "compulsory-cheapest-row",
            "D",
            3,
            "Turn a tactical suggestion into a mandatory choice",
            "The revealed 5 fits no row. Its owner wants to clear the row ending in 55.",
            "The player cannot choose the costly row even though doing so changes the opponents' placements.",
            "reveal_5_58_57 choose_1",
            "not allowed and card == 5 and left == 3",
            "Allow any of the four rows when there is no lower endpoint.",
            "medium",
        ),
        mutant(
            "frozen-reveal-predecessor",
            "G",
            5,
            "Preassign every row at simultaneous reveal",
            "A 5 replaces the row ending in 55 before 57 is placed. The live endpoints include 11 and 5.",
            "57 enters the replaced row because the old 55 was used for routing.",
            "reveal_5_58_57 choose_1 append_1",
            "allowed and tip1 == 57 and tip0 == 11",
            "Use row endpoints after each lower-ranked card has resolved.",
        ),
        mutant(
            "fifth-card-owner",
            "G",
            4,
            "Charge the player who filled slot five",
            "East had placed 55 in slot five on the preceding trick. North now plays 56.",
            "The old last placer pays all thirteen heads for North's overflow.",
            "reveal_56_58_57 collect_1",
            "allowed and east == 13 and north == 0 and tip1 == 56",
            "Assign the collected row to the owner of the newly revealed card.",
        ),
        mutant(
            "exceptional-fifty-five",
            "F",
            4,
            "Classify 55 as an ordinary double",
            "One of the five exposed cards is 55. A later player takes that row.",
            "A row containing 50, 51, 52, 53 and 55 is scored as eleven heads.",
            "reveal_56_58_57 collect_1",
            "north == 11 and collected == 5",
            "Treat 55 as a seven-head card before applying the ordinary double class.",
            "medium",
        ),
        mutant(
            "fifth-sixth-membership",
            "G",
            5,
            "The new card goes into the pile while the old tip remains",
            "The next player follows a six-card overflow in the same reveal batch.",
            "The following card attaches to a row seeded by old 55, while 56 went into the pile.",
            "reveal_56_58_57 collect_1 append_1",
            "allowed and opening1 == 55 and tip1 == 57 and north == 7",
            "The five old cards make up the penalty pile; start a row with the incoming card.",
        ),
        mutant(
            "two-digit-rank-codec",
            "F",
            4,
            "Three-digit card loses its hundreds digit",
            "West reveals card 104 next to two two-digit submissions.",
            "After the lower cards resolve, West must process a spurious 4 instead of 104.",
            "reveal_56_71_104 collect_1 append_2 choose_3",
            "allowed and opening3 == 4 and west == 3",
            "Carry the complete printed rank from the reveal through placement.",
        ),
        mutant(
            "head-instead-of-exposed-tail",
            "G",
            5,
            "Use the first card as the comparison endpoint",
            "A low 5 replaces row 0. Players extend the middle piles; the next reveal brings 4, 59 and 68.",
            "68 ends up immediately after 70 even though it is lower.",
            "reveal_5_58_57 choose_0 collect_1 append_1 reveal_next choose_3 append_1 append_2",
            "allowed and prev_tip2 == 70 and tip2 == 68",
            "Read the last card in every candidate row, including rows longer than one.",
        ),
    ]

    def control(title, changes, word, check, condition):
        return {
            "title": title,
            "edits": changes,
            "witness": word.split(),
            "check": check,
            "condition": condition,
        }

    controls = [
        control(
            "The sixth card starts a fresh row",
            [],
            "reveal_56_58_57 collect_1 append_1",
            "north == 13 and opening1 == 56 and tip1 == 57 and len1 == 2",
            "The 56 is the new first card and West's 57 follows the updated row.",
        ),
        control(
            "A low card can deliberately take the costly row",
            checkpoint(m, "reveal_5_58_57"),
            "choose_1 append_0",
            "north == 13 and east == 0 and tip0 == 57 and opening1 == 5",
            "All three cards are public. The current chooser may take the thirteen-head row.",
        ),
        control(
            "An exact three-digit card fits the highest predecessor",
            checkpoint(m, "reveal_56_71_104 collect_1 append_2"),
            "append_3",
            "tip3 == 104 and len3 == 2 and west == 0",
            "Both smaller submissions have resolved. Card 104 follows the row ending in 90.",
        ),
        control(
            "Four cards in a row after repeated legal placement",
            checkpoint(m, "reveal_56_58_57 collect_1 append_1 append_1"),
            "reveal_next choose_0 append_1",
            "len1 == 4 and tip1 == 59 and north == 13",
            "The first batch overflowed. Its replacement row grew to three. The next batch adds 59 without collecting.",
        ),
        control(
            "A free choice can sacrifice a short high-mark row",
            checkpoint(m, "reveal_5_71_104"),
            "choose_0",
            "opening0 == 5 and north == 8 and len0 == 1",
            "North takes both 10 and 11 from the non-full row, worth three and five marks respectively.",
        ),
    ]
    return {
        "slug": "six-nimmt",
        "name": "6 nimmt!",
        "split": "final",
        "source": "https://blog.amigo-spiele.de/content/ap/rule/04910-GB-AmigoRule.pdf",
        "edition": "AMIGO English base game, item 04910, version 2.10, copyright 1994/2011",
        "sections": "Setup; Playing Cards; Rules 1–4; Bullheads; End of a Round; End of the Game.",
        "mapping": {
            "Reachable starting rows": "Start four rows at 10,50,60,90. In seats North/East/West the first two reveals are [11,51,52] then [53,55,70]. Nobody took a row. The row arrays are stored in ROWS.",
            "Simultaneous commitments": "Each legal first reveal selects one of two different cards per seat atomically. The second reveal is fixed at [68,4,59]. The remaining cards needed to complete ten-card hands can all be chosen from unused numbers in the 104-card deck.",
            "Ordering and row choice": "The three queued numbers retain owners and printed bullheads. Each append or collection uses current row endpoints. A card below all four endpoints gives its owner the row choice.",
            "Penalty": "The open row stores its length and sum of printed bullheads. north/east/west maintain cumulative penalty. The prior owner of each row tip is observed but has no authority over the current placement.",
        },
        "limits": [
            "Two three-player reveal batches from a reachable round checkpoint; undealt numbers, hidden commitments, win comparisons across complete rounds, and the Pro variant are outside the model.",
            "The finite experiment terminates after both batches. In a full official round the remaining cards are still played. No probabilities or player belief/strategy model.",
        ],
        "prose_inputs": [
            "공개된 카드는 숫자가 작은 것부터 차례로 배치한다.",
            "Place the revealed cards in ascending numerical order.",
        ],
        "model": m,
        "mutants": mutants,
        "controls": controls,
    }


GAMES = [make_game()]


def verify_rows(ref):
    """Compare every accepted and denied move with physical placement in both batches."""
    from copy import deepcopy

    def walk(table, model_state):
        state = table.snapshot()
        assert state == {k: model_state["table"][k] for k in state}
        legal = table.legal()
        positions, edges = 1, 0
        for action in ref.actions:
            following, allowed = ref.step(model_state, action)
            assert allowed == (action in legal)
            if allowed:
                branch = deepcopy(table)
                branch.play(action)
                children, links = walk(branch, following)
                positions += children
                edges += 1 + links
        return positions, edges

    return walk(Table(), ref.initial)


if __name__ == "__main__":
    from oracle import Reference

    print(
        "domain path prefixes, accepted edges:",
        verify_rows(Reference(GAMES[0]["model"])),
    )

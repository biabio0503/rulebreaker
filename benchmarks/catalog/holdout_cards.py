"""Fresh final partition: a physically reconstructed last turn of Lost Cities."""

from collections import Counter


def number(value, lo=0, hi=100):
    return {"type": "int", "min": lo, "max": hi, "initial": value}


def put(field, value, condition=None):
    effect = {"set": field, "value": value}
    if condition is not None:
        effect["if"] = condition
    return effect


def action(name, guard, *effects):
    return {"id": name, "guard": guard, "effects": list(effects)}


def opening():
    """Construct and replay the 43 legal turns before the last stock card."""
    colors = "grbyw"
    cards = [c + v for c in colors for v in ["A", "B", "C", *map(str, range(2, 11))]]
    tableaux = [
        ["gA", "gB", "g2", "g3", "g4", "g6", "g7", "rA", "r3", "r5", "r7"],
        ["y6", "y8", "y10", "wA", "w6", "w8", "w10"],
    ]
    final_hands = [
        ["g5", "g8", "gC", "bA", "r10", "y2", "w2", "b8"],
        ["y3", "y4", "y5", "b5", "b6", "b7", "w3", "w4"],
    ]
    unplaced = set(cards) - set(
        final_hands[0] + final_hands[1] + tableaux[0] + tableaux[1] + ["g10"]
    )
    discards = sorted(unplaced - {"b2", "b4"}) + ["b2", "b4"]
    plan = []
    for i in range(43):
        seat = (i + 1) % 2
        turn = i // 2
        if turn < len(tableaux[seat]):
            plan.append((seat, "expedition", tableaux[seat][turn]))
        else:
            plan.append((seat, "discard", discards.pop(0)))
    assert not discards
    stream = [[c for s, _, c in plan if s == a] + final_hands[a] for a in (0, 1)]
    opening_hands = [row[:8] for row in stream]
    later = [row[8:] for row in stream]
    stock = [later[a].pop(0) for a, _, _ in plan] + ["g10"]
    assert Counter(opening_hands[0] + opening_hands[1] + stock) == Counter(cards)
    hands = [row.copy() for row in opening_hands]
    routes = [{c: [] for c in colors} for _ in range(2)]
    piles = {c: [] for c in colors}
    for draw, (seat, kind, card) in zip(stock[:-1], plan, strict=True):
        hands[seat].remove(card)
        if kind == "discard":
            piles[card[0]].append(card)
        else:
            column = routes[seat][card[0]]
            if column and column[-1][1:].isdigit():
                assert card[1:].isdigit() and int(card[1:]) > int(column[-1][1:])
            column.append(card)
        hands[seat].append(draw)
    assert (
        hands == final_hands
        and piles["b"][-2:] == ["b2", "b4"]
        and piles["g"][-1] == "g9"
    )
    assert len(routes[0]["g"]) == 7
    assert sum(int(c[1:]) for c in routes[0]["g"] if c[1:].isdigit()) == 22
    return {
        "seats": "Seat 1 opens; actions alternate, ending on its 22nd turn. Seat 0 acts next.",
        "card_key": "Color g/r/b/y/w and value 2–10; A/B/C distinguish the three wagers per color.",
        "opening_hands": opening_hands,
        "stock_top_first": stock,
        "turns": [f"{kind} {card}" for _, kind, card in plan],
        "final_hands": final_hands,
    }


def change(actor, effect, value, part="value"):
    return [[f"actions.{actor}.effects.{effect}.{part}", value]]


def defect(
    title,
    family,
    kind,
    level,
    edits,
    trace,
    check,
    condition,
    abnormal,
    fix,
    severity="high",
):
    return {
        "title": title,
        "family": family,
        "category": kind,
        "level": level,
        "severity": severity,
        "edits": edits,
        "witness": trace.split(),
        "check": check,
        "condition": condition,
        "abnormal": abnormal,
        "fix": fix,
    }


def normal(title, edits, trace, check, condition):
    return {
        "title": title,
        "edits": edits,
        "witness": trace.split(),
        "check": check,
        "condition": condition,
    }


def lost_cities():
    state = {
        "phase": number(0, 0, 6),
        "green_sum": number(22),
        "green_count": number(7, 0, 12),
        "green_wagers": number(2, 0, 3),
        "red_sum": number(15),
        "blue_count": number(0, 0, 1),
        "blue_wagers": number(0, 0, 1),
        "blue_sum": number(0),
        "green_top": number(9, 0, 10),
        "blue_top": number(4, 0, 10),
        "blue_under": number(2, 0, 10),
        "last_stock": number(10, 0, 10),
        "offered_green": {"type": "bool", "initial": False},
        "taken": number(0, 0, 10),
        "green_net": number(0, -20),
        "red_net": number(0, -20),
        "blue_net": number(0, -20),
        "green_stakes": number(0, -80, 160),
        "third_stake": number(0, -20),
        "red_stake": number(0, -20),
        "blue_stake": number(0, -60),
        "length_bonus": number(0, 0, 100),
        "round_points": number(0, -150, 250),
        "prior_difference": number(-30, -400, 400),
        "rival_points": number(12, -100),
        "ahead": {"type": "bool", "initial": False},
        "behind": {"type": "bool", "initial": False},
    }
    total = "green_net + green_stakes + third_stake + length_bonus + red_net + red_stake + blue_net + blue_stake"
    actions = [
        action(
            "green_eight",
            "phase == 0",
            put("green_sum", "green_sum + 8"),
            put("green_count", "green_count + 1"),
            put("phase", 1),
        ),
        action(
            "red_ten", "phase == 0", put("red_sum", "red_sum + 10"), put("phase", 1)
        ),
        action(
            "blue_wager",
            "phase == 0",
            put("blue_count", 1),
            put("blue_wagers", 1),
            put("phase", 1),
        ),
        action(
            "blue_eight",
            "phase == 0",
            put("blue_count", 1),
            put("blue_sum", 8),
            put("phase", 1),
        ),
        action(
            "green_wager",
            "phase == 0 and green_count == green_wagers",
            put("green_count", "green_count + 1"),
            put("green_wagers", "green_wagers + 1"),
            put("phase", 1),
        ),
        action(
            "offer_five",
            "phase == 0",
            put("green_top", 5),
            put("offered_green", True),
            put("phase", 1),
        ),
        action("take_stock", "phase == 1", put("taken", "last_stock"), put("phase", 3)),
        action(
            "take_green",
            "phase == 1 and not offered_green",
            put("taken", "green_top"),
            put("phase", 2),
        ),
        action("take_blue", "phase == 1", put("taken", "blue_top"), put("phase", 2)),
        action("rival_closes", "phase == 2", put("phase", 3)),
        action(
            "value_routes",
            "phase == 3",
            put("green_net", "green_sum - 20"),
            put("red_net", "red_sum - 20"),
            put("blue_net", "blue_sum - 20", "blue_count > 0"),
            put("length_bonus", 20, "green_count >= 8"),
            put("phase", 4),
        ),
        action(
            "weight_routes",
            "phase == 4",
            put("green_stakes", "green_net + green_net"),
            put("third_stake", "green_net", "green_wagers == 3"),
            put("red_stake", "red_net"),
            put("blue_stake", "blue_net", "blue_wagers == 1"),
            put("phase", 5),
        ),
        action(
            "record_match",
            "phase == 5",
            put("round_points", total),
            put("ahead", f"prior_difference + {total} > rival_points"),
            put("behind", f"prior_difference + {total} < rival_points"),
            put("phase", 6),
        ),
    ]
    model = {
        "schema_version": 1,
        "id": "position",
        "actors": ["table"],
        "state": state,
        "actions": actions,
        "normal_actions": [a["id"] for a in actions],
        "terminal": "phase == 6",
        "invariants": [
            "green_count >= green_wagers",
            "blue_count >= blue_wagers",
            "not ahead or not behind",
            "length_bonus == 0 or length_bonus == 20",
            "phase < 5 or blue_wagers == 0 or blue_stake <= 0",
        ],
        "contribution": {"plays": {"initial": 0, "min": 0, "max": 0}},
        "reward": {"initial": 0, "min": 0, "max": 0},
    }
    score = " value_routes weight_routes record_match"
    return {
        "slug": "lost-cities",
        "name": "Lost Cities",
        "split": "final",
        "edition": "Thames & Kosmos English manual 691821-02-280618 (2018), two players, five-color base side, third round",
        "source": "https://www.thamesandkosmos.co.uk/wp-content/uploads/2020/04/691821_LC_Card_Game.pdf",
        "sections": "pp. 2–4. Building and discarding, replacement draw, end of round, individual expedition profit, match total.",
        "mapping": {
            "Full-deck prefix": "A constructed 60-card deal and 43 legal plays put the focal seat on turn with eight cards and one green ten left in stock. Green has two wagers and 2,3,4,6,7 (sum 22); red has a wager and 3,5,7. Blue is unopened. The blue discard stack shows 4 above 2 and green shows 9.",
            "Remaining moves": "Play a held number in its matching expedition, open a blue wager, or offer the green five. Drawing the last stock card closes play immediately. A legal discard pickup instead leaves stock untouched; rival_closes discards an unrelated card and draws the last stock, locking both tableaux.",
            "Scoring ledger": "value_routes subtracts the expedition cost only for started columns. weight_routes adds each column's own signed wager increments without scaling the separately computed flat bonus for eight total cards. record_match compares the resulting round plus the previous two rounds' signed score difference against the rival's 12 current points.",
            "Prior rounds": "The previous difference of minus 30 can arise if the focal player scores one numbered 5 alone (minus the route cost) in each earlier round while the rival only discards.",
        },
        "limits": [
            "Single fully reconstructed late-game position with selected plays; other colors, legal discards, optional rival choices, probabilities, hidden-information strategies and the sixth expedition are outside the projection.",
            "The opening certificate concerns the base control. Alternate green top/stock reverses those two cards in the physical deal; tied prior rounds change only the match carry. Discard cards taken into hand are not played again before the scripted rival ends the game.",
        ],
        "setup_certificate": opening(),
        "model": model,
        "prose_inputs": [
            "An expedition with at least eight cards earns twenty extra points after applying its wager multiplier.",
            "탐험에 카드가 여덟 장 이상이면 내기 배수를 적용한 뒤 20점을 더한다.",
        ],
        "mutants": [
            defect(
                "Discard changes suit in transit",
                "expedition-discard-suit-routing",
                "E",
                1,
                change("offer_five", 0, "blue_top", "set"),
                "offer_five",
                "blue_top == 5 and green_top == 9",
                "A green five is discarded.",
                "It covers the blue stack while the green nine stays exposed.",
                "Route a discarded card by its printed color.",
                "medium",
            ),
            defect(
                "Discard provenance replaced by rank ordering",
                "immediate-self-recovery-of-discard",
                "D",
                3,
                [
                    [
                        "actions.take_green.guard",
                        "phase == 1 and (not offered_green or green_top <= 7)",
                    ]
                ],
                "offer_five take_green",
                "allowed and offered_green and taken == 5",
                "The player offers a green five, below its expedition’s posted seven.",
                "The replacement draw retrieves the very card just discarded.",
                "Remember the offered card until the draw ends.",
            ),
            defect(
                "Replacement drawn from below the exposed card",
                "covered-discard-access",
                "D",
                2,
                change("take_blue", 0, "blue_under"),
                "red_ten take_blue",
                "taken == 2 and blue_top == 4",
                "The blue four covers the blue two when a draw is due.",
                "The player takes the covered two without removing its cover.",
                "Expose only the top discard to the drawing player.",
                "medium",
            ),
            defect(
                "Last stock draw contributes to the expedition",
                "final-draw-unplayed-route-value",
                "E",
                3,
                [
                    [
                        "actions.take_stock.effects",
                        actions[6]["effects"]
                        + [put("green_sum", "green_sum + last_stock")],
                    ]
                ],
                "red_ten take_stock" + score,
                "green_sum == 32 and round_points == 46",
                "The focal player chooses a red ten and draws the final green ten.",
                "The green ten in hand is included in green's signed payout without a green placement.",
                "Close the round on drawing; score face-up columns.",
            ),
            defect(
                "Unopened blue column admits a retroactive green wager",
                "wager-eligibility-reads-other-column",
                "G",
                4,
                [["actions.green_wager.guard", "phase == 0 and blue_sum == 0"]],
                "green_wager take_stock" + score,
                "green_wagers == 3 and length_bonus == 20 and round_points == 18",
                "Green has numeric cards, blue has none, and the last green wager remains in hand.",
                "The unrelated empty column permits a wager behind green numbers and qualifies the route for its eight-card bonus.",
                "Apply wager placement to the matching color's number history.",
            ),
            defect(
                "A wager insures an otherwise empty expedition",
                "wager-only-signed-loss-inversion",
                "B",
                3,
                change("weight_routes", 3, "0 - blue_net"),
                "blue_wager take_stock" + score,
                "blue_net == -20 and blue_stake == 20 and round_points == -4",
                "The last turn commits a first blue wager with no blue numbers.",
                "Its additional stake offsets its initial liability instead of doubling the loss.",
                "Apply the signed net even on a route consisting solely of wagers.",
            ),
            defect(
                "One green wager follows the red return",
                "wager-migrates-between-expeditions",
                "G",
                4,
                change("weight_routes", 0, "green_net + red_net"),
                "red_ten take_stock" + score,
                "green_net == 2 and red_net == 5 and green_stakes == 7 and round_points == 19",
                "Playing a red ten improves a different expedition from the green double wager.",
                "The second green wager multiplies the profitable red return.",
                "Bind every wager to its own column before pooling totals.",
            ),
            defect(
                "Eight-card award enters the wager multiplier",
                "flat-expedition-bonus-capitalization",
                "G",
                4,
                change(
                    "weight_routes",
                    0,
                    "green_net + length_bonus + green_net + length_bonus",
                ),
                "green_eight take_stock" + score,
                "length_bonus == 20 and green_stakes == 60 and round_points == 80",
                "A green eight completes eight cards on a route with two wagers.",
                "The triple route multiplier turns its fixed bonus into sixty.",
                "Apply the flat bonus after all wager adjustments.",
            ),
            defect(
                "Wagers omitted from expedition length",
                "route-length-excludes-wager-cards",
                "F",
                4,
                change("value_routes", 3, "green_count - green_wagers >= 8", "if"),
                "green_eight take_stock" + score,
                "green_count == 8 and length_bonus == 0 and round_points == 20",
                "Six numbered cards plus two wagers complete an eight-card route.",
                "Subtracting wagers from the length erases the earned bonus.",
                "Count every physical card in the expedition.",
            ),
            defect(
                "Final expedition tally replaces the match ledger",
                "round-profit-overwrites-three-round-carry",
                "C",
                4,
                change("record_match", 1, f"{total} > rival_points")
                + change("record_match", 2, f"{total} < rival_points"),
                "green_eight take_blue rival_closes" + score,
                "round_points == 40 and ahead and not behind",
                "The active player wins the final round by 28 after trailing by 30 over the first two rounds.",
                "The focal player is declared ahead despite losing the match by two.",
                "Add the previous two rounds before ranking the players.",
            ),
        ],
        "controls": [
            normal(
                "Discard to draw another color",
                [],
                "offer_five take_blue rival_closes" + score,
                "taken == 4 and round_points == -4 and behind",
                "The immediate redraw exception concerns only the card just discarded; another suit's exposed card can be taken.",
            ),
            normal(
                "Flat award on eighth card",
                change("value_routes", 3, "green_count > 7", "if"),
                "green_eight take_stock" + score,
                "length_bonus == 20 and round_points == 40 and behind",
                "An equivalent integer boundary preserves the fixed bonus.",
            ),
            normal(
                "Tied earlier rounds",
                [["state.prior_difference.initial", 0]],
                "green_eight take_stock" + score,
                "round_points == 40 and ahead",
                "The same final hand wins when neither player carried a lead into it.",
            ),
            normal(
                "Alternate final green card",
                [["state.last_stock.initial", 9], ["state.green_top.initial", 10]],
                "blue_eight take_green rival_closes" + score,
                "taken == 10 and blue_net == -12 and round_points == -16",
                "Swapping the green discard and stock leaves a drawable ten; the unopened wager-free blue eight is worth minus twelve.",
            ),
            normal(
                "Wager-only loss is intentional",
                change("value_routes", 2, "blue_count != 0", "if"),
                "blue_wager take_blue rival_closes" + score,
                "blue_net == -20 and blue_stake == -20 and round_points == -44",
                "One wager without numbers doubles a loss; a player may take that risk.",
            ),
        ],
    }


GAMES = [lost_cities()]

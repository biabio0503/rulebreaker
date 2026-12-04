"""Four independently authored finite positions for production, shopping and hidden cards."""


def count(value, ceiling=30):
    return {"type": "int", "min": 0, "max": ceiling, "initial": value}


def flag(value=False):
    return {"type": "bool", "initial": value}


def put(name, value, when=None):
    result = {"set": name, "value": value}
    if when is not None:
        result["if"] = when
    return result


def act(name, guard, *effects):
    return {"id": name, "guard": guard, "effects": list(effects)}


def position(state, actions, terminal, invariants):
    return {
        "schema_version": 1,
        "id": "position",
        "actors": ["table"],
        "state": state,
        "actions": actions,
        "terminal": terminal,
        "invariants": invariants,
        "normal_actions": [a["id"] for a in actions],
        "contribution": {"plays": {"min": 0, "max": 0, "initial": 0}},
        "reward": {"min": 0, "max": 0, "initial": 0},
    }


def mut(
    title,
    edits,
    cat,
    level,
    condition,
    abnormal,
    path,
    check,
    fix,
    family,
    severity="high",
):
    return {
        "title": title,
        "edits": edits,
        "category": cat,
        "level": level,
        "condition": condition,
        "abnormal": abnormal,
        "witness": path.split(),
        "check": check,
        "fix": fix,
        "family": family,
        "severity": severity,
    }


def ctl(title, edits, path, check, condition):
    return {
        "title": title,
        "edits": edits,
        "witness": path.split(),
        "check": check,
        "condition": condition,
    }


def initial(**values):
    return [(f"state.{k}.initial", v) for k, v in values.items()]


def change(action, slot, value, attr="value"):
    return [(f"actions.{action}.effects.{slot}.{attr}", value)]


def guard(action, expr):
    return [(f"actions.{action}.guard", expr)]


def catan():
    state = {
        "phase": count(0, 6),
        "wood": count(11, 19),
        "brick": count(0, 19),
        "foe_wood": count(0, 19),
        "victim": count(1, 19),
        "supply_brick": count(18, 19),
        "supply_wood": count(8, 19),
        "forest": flag(),
        "discarded": count(0),
        "road": flag(),
        "road_pieces": count(13, 15),
    }
    # Two prior roads came from setup. The modeled road is the only available edge of interest.
    actions = [
        act(
            "forest_roll",
            "phase == 0",
            put("phase", 4),
            put("wood", "wood + 1", "not forest"),
            put("supply_wood", "supply_wood - 2", "not forest"),
            put("foe_wood", "foe_wood + 1", "not forest"),
        ),
        act("seven", "phase == 0", put("phase", 1)),
        act(
            "discard",
            "phase == 1",
            put("wood", "wood - 5"),
            put("supply_wood", "supply_wood + 5"),
            put("discarded", 5),
            put("phase", 2),
        ),
        act(
            "to_forest",
            "phase == 2 and not forest",
            put("forest", True),
            put("phase", 3),
        ),
        act(
            "to_desert", "phase == 2 and forest", put("forest", False), put("phase", 4)
        ),
        act(
            "take_card",
            "phase == 3 and victim > 0",
            put("brick", "brick + 1"),
            put("victim", "victim - 1"),
            put("phase", 4),
        ),
        act("empty_hand", "phase == 3 and victim == 0", put("phase", 4)),
        act(
            "exchange",
            "phase == 4 and wood >= 4 and supply_brick > 0",
            put("wood", "wood - 4"),
            put("brick", "brick + 1"),
            put("supply_wood", "supply_wood + 4"),
            put("supply_brick", "supply_brick - 1"),
        ),
        act(
            "lay_road",
            "phase == 4 and not road and wood >= 1 and brick >= 1",
            put("wood", "wood - 1"),
            put("brick", "brick - 1"),
            put("road", True),
            put("road_pieces", "road_pieces - 1"),
            put("supply_wood", "supply_wood + 1"),
            put("supply_brick", "supply_brick + 1"),
        ),
        act("pass_dice", "phase == 4", put("phase", 5)),
        act(
            "next_forest_roll",
            "phase == 5",
            put("phase", 6),
            put("wood", "wood + 1", "not forest"),
            put("supply_wood", "supply_wood - 2", "not forest"),
            put("foe_wood", "foe_wood + 1", "not forest"),
        ),
    ]
    model = position(
        state,
        actions,
        "phase == 6",
        [
            "wood + foe_wood + supply_wood == 19",
            "brick + victim + supply_brick == 19",
            "(road and road_pieces == 12) or (not road and road_pieces == 13)",
            "phase != 3 or forest",
        ],
    )
    seven = "seven discard to_forest take_card"
    return {
        "slug": "catan",
        "name": "CATAN",
        "split": "dev",
        "edition": "Base Game Rules & Almanac, English 2020, three players; combined trade/build option",
        "source": "https://www.catan.com/sites/default/files/2021-06/catan_base_rules_2020_200707.pdf",
        "sections": "pp. 4–5 and Almanac entries Combined Trade/Build Phase, Maritime Trade, Roads, Rolling a 7.",
        "mapping": {
            "Production and random outcomes": "forest_roll / seven represent selected possible dice totals. One settlement each for the active player and the victim border the producing forest; both collect when the hex is clear.",
            "Maritime trade and roads": "exchange trades four identical lumber for one brick. lay_road pays one of each and occupies the fixed connected edge.",
            "Seven and robber": "The active player has eleven lumber built up on earlier turns, one rival holds only one brick, and the third has no resources. Discard five; move from the desert to the forest, take the only card. The alternate desert is unoccupied.",
            "Turn boundary": "pass_dice advances to the next player's roll. A second forest roll settles the slice.",
        },
        "limits": [
            "The producing forest and robber destination are the same hex. The third player has no producing building for the selected number; only fixed holdings and the two selected outcomes are represented.",
            "The 11-card discard is specialized to this hand, not a generic division operator. Hex layout, other builds, dice probabilities, victory points, trades among players and later turns are outside the slice.",
        ],
        "model": model,
        "mutants": [
            mut(
                "Settlement collects city output",
                change("forest_roll", 1, "wood + 2"),
                "B",
                1,
                "One settlement borders the unblocked number.",
                "One extra lumber enters the focal hand.",
                "forest_roll",
                "wood == 13",
                "Award one per settlement.",
                "single-building-yield",
            ),
            mut(
                "Seven skips the robber sequence",
                change("seven", 0, 4),
                "E",
                2,
                "The active hand exceeds seven cards.",
                "Trade opens before discard and movement.",
                "seven",
                "phase == 4 and discarded == 0",
                "Start with the hand check.",
                "seven-resolution-order",
            ),
            mut(
                "Odd hand loses the larger half",
                change("discard", 0, "wood - 6")
                + change("discard", 1, "supply_wood + 6")
                + change("discard", 2, 6),
                "F",
                2,
                "A seven is rolled with eleven lumber.",
                "Six discarded instead of five.",
                "seven discard",
                "discarded == 6",
                "Round the discard count down.",
                "odd-hand-rounding",
                "medium",
            ),
            mut(
                "Robber returns to its own desert",
                guard("to_desert", "phase == 2"),
                "D",
                3,
                "After surrendering cards the robber is still in the desert.",
                "The mover avoids relocation.",
                "seven discard to_desert",
                "allowed and not forest",
                "Require a different destination.",
                "robber-relocation",
            ),
            mut(
                "Random transfer copies the victim card",
                change("take_card", 1, "victim"),
                "B",
                3,
                "A forest-side victim has exactly one brick.",
                "Both players possess the same brick.",
                seven,
                "brick == 1 and victim == 1",
                "Debit the chosen victim in the same event.",
                "single-card-robbery",
            ),
            mut(
                "Handing over dice repeats the current turn",
                change("pass_dice", 0, 4),
                "A",
                2,
                "The active player passes after production.",
                "Repeated handoffs never advance.",
                "forest_roll pass_dice",
                "cycle",
                "Move to the next roller.",
                "dice-handoff-fixed-point",
            ),
            mut(
                "Trade restores previously discarded lumber",
                change("exchange", 0, "wood - 4 + discarded"),
                "G",
                4,
                "After a seven the player trades from the remaining hand.",
                "The earlier discard subsidizes the later bank trade.",
                seven + " exchange",
                "wood > prev_wood",
                "Use only cards currently in hand.",
                "discard-bank-reuse",
            ),
            mut(
                "A bank trade frees an occupied edge",
                [
                    (
                        "actions.exchange.effects",
                        actions[7]["effects"] + [put("road", False)],
                    )
                ],
                "G",
                5,
                "A paid road is placed, then a maritime trade intervenes.",
                "The same edge consumes a second physical road.",
                seven + " lay_road exchange lay_road",
                "allowed and road_pieces == 11",
                "Preserve board occupancy across trading.",
                "trade-clears-road-occupancy",
            ),
            mut(
                "Relocation blocks only its owner's turn",
                change("next_forest_roll", 1, True, "if")
                + change("next_forest_roll", 2, True, "if")
                + change("next_forest_roll", 3, True, "if"),
                "G",
                4,
                "A robber moves onto the forest and the next player rolls its number.",
                "The blocked forest pays on the next turn.",
                seven + " pass_dice next_forest_roll",
                "forest and wood > prev_wood",
                "Read persistent robber placement on every roll.",
                "cross-turn-production-block",
            ),
            mut(
                "One-card robbery stalls",
                guard("take_card", "phase == 3 and victim > 1"),
                "E",
                4,
                "A moved robber meets exactly one brick.",
                "Neither the empty-hand exception nor the theft can progress.",
                "seven discard to_forest",
                "deadlock",
                "Include a one-card victim among legal transfers.",
                "one-card-robbery-stall",
            ),
        ],
        "controls": [
            ctl(
                "Ordinary seven and bank trade",
                [],
                seven + " exchange",
                "wood == 2 and brick == 2",
                "The active player can trade after robber resolution.",
            ),
            ctl(
                "Scarce victim",
                initial(victim=0, supply_brick=19),
                "seven discard to_forest empty_hand",
                "phase == 4 and brick == 0",
                "An empty victim yields no card.",
            ),
            ctl(
                "Robber starts on forest",
                initial(forest=True),
                "seven discard to_desert",
                "phase == 4 and not forest",
                "Moving to an empty desert is legal.",
            ),
            ctl(
                "Same timing in combined trade/build",
                guard("exchange", "wood >= 4 and supply_brick > 0 and phase == 4"),
                seven + " lay_road exchange",
                "road and wood == 1",
                "Further trade after construction is allowed.",
            ),
            ctl(
                "Equivalent forest guard",
                change("next_forest_roll", 1, "forest == false", "if"),
                seven + " pass_dice next_forest_roll",
                "terminal and wood == prev_wood",
                "The robber still blocks production on another player's roll.",
            ),
        ],
    }


def splendor():
    state = {
        "stage": count(0, 3),
        "white": count(0, 10),
        "pile": count(4, 4),
        "gold": count(0, 5),
        "bank_gold": count(2, 5),
        "holds": count(0, 5),
        "place": count(0, 2),
        "points": count(11, 25),
        "rival": count(12, 25),
        "winner": count(0, 2),
    }
    turn = "stage == 0"
    actions = [
        act(
            "take_pair",
            turn + " and pile >= 4",
            put("white", "white + 2"),
            put("pile", "pile - 2"),
            put("stage", 1),
        ),
        act(
            "reserve_face",
            turn + " and place == 0 and holds < 3",
            put("place", 1),
            put("holds", "holds + 1"),
            put("gold", "gold + 1", "bank_gold > 0"),
            put("bank_gold", "bank_gold - 1", "bank_gold > 0"),
            put("stage", 1),
        ),
        act(
            "reserve_deck",
            turn + " and holds < 3",
            put("holds", "holds + 1"),
            put("gold", "gold + 1", "bank_gold > 0"),
            put("bank_gold", "bank_gold - 1", "bank_gold > 0"),
            put("stage", 1),
        ),
    ]
    for name, held, bank in (
        ("pay_diamond", "white", "pile"),
        ("pay_joker", "gold", "bank_gold"),
    ):
        actions.append(
            act(
                name,
                turn + f" and place != 2 and {held} > 0",
                put("place", 2),
                put("holds", "holds - 1", "place == 1"),
                put(held, held + " - 1"),
                put(bank, bank + " + 1"),
                put("points", "points + 4"),
                put("stage", 1),
            )
        )
    actions += [
        act("next_turn", "stage == 1 and points < 15", put("stage", 0)),
        act("final_response", "stage == 1 and points >= 15", put("stage", 2)),
        act(
            "rival_purchase",
            "stage == 2",
            put("rival", "rival + 4"),
            put("winner", 2),
            put("stage", 3),
        ),
    ]
    model = position(
        state,
        actions,
        "stage == 3",
        [
            "white + pile == 4",
            "gold + bank_gold == 2",
            "holds <= 3",
            "place != 1 or holds >= 1",
            "points == 11 or place == 2",
            "winner != 1 or points >= rival",
            "winner != 2 or rival >= points",
        ],
    )
    return {
        "slug": "splendor",
        "name": "Splendor",
        "split": "dev",
        "source": "https://cdn.svc.asmodee.net/production-unboxnowcom/uploads/2022/02/Splendor-EN.pdf",
        "edition": "English original base game, ©2014 SPACE Cowboys, two players",
        "sections": "pp. 2–4, illustrated blue development, selecting tokens, reservation, purchases, nobles and endgame.",
        "mapping": {
            "Pre-turn position": "First seat has 11 prestige and discounts of three sapphire, three onyx, five diamond. The illustrated four-point blue development therefore costs one diamond or joker. Neither merchant qualifies for a new noble in this slice.",
            "Supply and reservation": "Four diamonds are in the bank, two gold remain and the opponent holds the other three. Reserve the focal face-up card or a blind non-focal card (never bought in this slice). A sold or reserved face-up card is replaced with an untracked card.",
            "Round completion": "After an ordinary focal turn the opponent buys an unrelated zero-point development with bonuses, holding the modeled assets constant. At 15 the opponent instead buys a previously affordable four-point card, reaching 16 from 12. Winner is specialized to this strict comparison.",
        },
        "limits": [
            "Finite late position with other colors collapsed into permanent discounts; deck order, initial setup, the other market slots, general tie-breakers and noble allocation are outside the slice. Choices are possible continuations, not a complete move generator. Private reservations are represented by counts and the focal card's location.",
            "Once the first seat can no longer take a represented action, real games may still have other purchases. Such abstraction-frontier dead ends are valid controls; results must report them as false positives if flagged.",
        ],
        "model": model,
        "mutants": [
            mut(
                "Two payouts withdraw one diamond",
                change("take_pair", 1, "pile - 1"),
                "B",
                1,
                "The bank holds four diamonds.",
                "The bank and hand count five diamonds together.",
                "take_pair",
                "white + pile == 5",
                "Debit the same two tokens as awarded.",
                "same-colour-withdrawal",
            ),
            mut(
                "Small pile pays another pair",
                guard("take_pair", turn + " and pile >= 2"),
                "F",
                3,
                "A first pair reduces the stock to two.",
                "Two more are taken from the depleted pile.",
                "take_pair next_turn take_pair",
                "allowed and prev_pile == 2",
                "Require four before the draw.",
                "double-take-stock-floor",
            ),
            mut(
                "Spent joker disappears",
                change("pay_joker", 3, "bank_gold"),
                "B",
                3,
                "A reservation supplied a joker used for purchase.",
                "The spent joker never returns to supply.",
                "reserve_face next_turn pay_joker",
                "gold + bank_gold == 1",
                "Return the wildcard to its own pile.",
                "spent-joker-return",
            ),
            mut(
                "Fourth reservation slips into hand",
                guard("reserve_deck", turn + " and holds <= 3"),
                "D",
                4,
                "Three unbought cards are already reserved.",
                "A fourth blind reservation is held.",
                "reserve_deck next_turn reserve_deck next_turn reserve_deck next_turn reserve_deck",
                "holds == 4",
                "Test the capacity before reserving.",
                "reserved-hand-cap",
            ),
            mut(
                "Gold shortage loses the reserved face card",
                change("reserve_face", 0, "bank_gold > 0", "if"),
                "E",
                4,
                "Two blind reservations exhaust both jokers.",
                "The merchant spends the reservation turn but the focal card stays public.",
                "reserve_deck next_turn reserve_deck next_turn reserve_face",
                "holds == 3 and place == 0",
                "Move the card even when no gold is available.",
                "no-joker-reservation",
            ),
            mut(
                "Trigger player immediately wins",
                [
                    (
                        "actions.final_response.effects",
                        [put("stage", 3), put("winner", 1)],
                    )
                ],
                "C",
                3,
                "The first seat reaches fifteen with the rival yet to respond.",
                "A final response is denied.",
                "take_pair next_turn pay_diamond final_response",
                "terminal and winner == 1",
                "Finish the open round before ranking prestige.",
                "incomplete-scoring-round",
            ),
            mut(
                "Joker reservation remains in hand after purchase",
                change("pay_joker", 0, "place != 1", "if"),
                "G",
                4,
                "A merchant reserves the focal card and pays its remaining cost using the awarded joker.",
                "The card scores four while still marked reserved.",
                "reserve_face next_turn pay_joker",
                "points == 15 and place == 1",
                "Remove a bought card from its current location.",
                "reserved-card-joker-lifecycle",
            ),
            mut(
                "Jokers refill a depleted color virtually",
                guard("take_pair", turn + " and pile + gold >= 4"),
                "G",
                5,
                "Two reservations yield two jokers after a diamond pair leaves only two in stock.",
                "Gold substitutes during stock eligibility, allowing another pair.",
                "take_pair next_turn reserve_deck next_turn reserve_deck next_turn take_pair",
                "allowed and prev_pile == 2 and gold == 2",
                "Confine joker substitution to purchase payment.",
                "purchase-wildcard-stock-contamination",
            ),
            mut(
                "Response scores against stale leaderboard",
                change("rival_purchase", 1, 1),
                "G",
                4,
                "The trigger player reaches fifteen, then the rival's purchase crosses it.",
                "First seat wins despite a 15 to 16 result.",
                "reserve_face next_turn pay_joker final_response rival_purchase",
                "winner == 1 and points < rival",
                "Rank the scores after the final purchase.",
                "last-seat-overtake",
            ),
            mut(
                "Private reservation is counted twice",
                change("pay_diamond", 1, "holds", "value"),
                "D",
                3,
                "The owner buys a reserved card using a diamond.",
                "The purchased reservation keeps occupying a hand slot.",
                "take_pair next_turn reserve_face next_turn pay_diamond",
                "place == 2 and holds == 1",
                "Free one hand slot on buying a held card.",
                "reservation-slot-lifecycle",
                "medium",
            ),
        ],
        "controls": [
            ctl(
                "Official final round",
                [],
                "reserve_face next_turn pay_joker final_response rival_purchase",
                "terminal and winner == 2 and points == 15 and rival == 16",
                "The later seat can overtake.",
            ),
            ctl(
                "No gold left",
                initial(bank_gold=0, gold=2),
                "reserve_face",
                "place == 1 and gold == 2",
                "The remaining two gold were previously acquired and spent reservations bought; reservation is still legal.",
            ),
            ctl(
                "Private card bought with a diamond",
                initial(pile=3, white=1),
                "reserve_face next_turn pay_diamond",
                "place == 2 and holds == 0",
                "The new joker may be kept when another payment works.",
            ),
            ctl(
                "Restock after purchase",
                initial(pile=2, white=2),
                "pay_diamond",
                "pile == 3 and white == 1",
                "A spent colored token does go back to its pile.",
            ),
            ctl(
                "Equivalent stock check",
                guard("take_pair", "stage == 0 and pile > 3"),
                "take_pair",
                "pile == 2 and white == 2",
                "The legal four-token boundary remains inclusive.",
            ),
        ],
    }


def love_letter():
    # Selected end-of-deck positions, each with one undrawn card.
    # Retained and drawn values follow the 2019 ten-character deck, not 2012 numbering.
    state = {
        "phase": count(0, 3),
        "hand": count(0, 9),
        "drawn": count(0, 9),
        "other": count(0, 9),
        "protected": flag(),
        "spy": flag(),
        "rival_spy": flag(),
        "alive": flag(True),
        "rival_alive": flag(True),
        "mine": count(0, 3),
        "theirs": count(0, 3),
    }

    def draw(name, held, top, rival, protection=False, spy=False):
        return act(
            "draw_" + name,
            "phase == 0",
            put("hand", held),
            put("drawn", top),
            put("other", rival),
            put("protected", protection),
            put("spy", spy),
            put("phase", 1),
        )

    actions = [
        draw("court", 8, 5, 9),
        draw("baron", 1, 3, 1),
        draw("spy", 2, 0, 2),
        draw("prince", 1, 5, 2, True),
        draw("royal", 9, 5, 2, True, True),
        draw("guard", 8, 1, 3),
        act(
            "countess",
            "phase == 1 and hand == 8",
            put("hand", "drawn"),
            put("phase", 2),
        ),
        act(
            "baron",
            "phase == 1 and drawn == 3",
            put("alive", "hand >= other"),
            put("rival_alive", "other >= hand"),
            put("phase", 2),
        ),
        act("spy_card", "phase == 1 and drawn == 0", put("spy", True), put("phase", 2)),
        act(
            "prince_self",
            "phase == 1 and drawn == 5 and hand != 8",
            put("alive", "hand != 9"),
            put("hand", 9, "hand != 9"),
            put("phase", 2),
        ),
        act(
            "guess_baron",
            "phase == 1 and drawn == 1 and not protected",
            put("rival_alive", "other != 3"),
            put("phase", 2),
        ),
        act(
            "guess_priest",
            "phase == 1 and drawn == 1 and not protected",
            put("rival_alive", "other != 2"),
            put("phase", 2),
        ),
        act(
            "prince_target",
            "phase == 1 and drawn == 5 and hand != 8 and not protected",
            put("rival_alive", "other != 9"),
            put("other", 9, "other != 9"),
            put("phase", 2),
        ),
    ]
    mine_win = "alive and (not rival_alive or hand >= other)"
    other_win = "rival_alive and (not alive or other >= hand)"
    actions += [
        act(
            "score",
            "phase == 2",
            put("mine", "mine + 1", mine_win),
            put("theirs", "theirs + 1", other_win),
            put("phase", 3),
        ),
        act(
            "favor",
            "phase == 3",
            put(
                "mine",
                "mine + 1",
                "alive and spy and (not rival_alive or not rival_spy)",
            ),
            put(
                "theirs",
                "theirs + 1",
                "rival_alive and rival_spy and (not alive or not spy)",
            ),
            put("phase", 0),
        ),
    ]
    # A tokenless branch is impossible at end of settlement; keep explicit resolved state.
    state["settled"] = flag()
    actions[-1]["effects"].append(put("settled", True))
    model = position(
        state,
        actions,
        "settled",
        [
            "alive or rival_alive",
            "alive or mine == 0",
            "rival_alive or theirs == 0",
            "not settled or mine + theirs >= 1",
            "not settled or mine + theirs <= 3",
            "not settled or not alive or not rival_alive or hand != other or (mine >= 1 and theirs >= 1)",
        ],
    )
    return {
        "slug": "love-letter",
        "name": "Love Letter",
        "split": "validation",
        "source": "https://images.zmangames.com/filer_public/5b/6c/5b6c17d7-7e0e-4b70-a311-9a6c32066010/ll-rulebook.pdf",
        "edition": "Z-Man Games 2019 English edition, two players, full 21-card deck with Spies",
        "sections": "pp. 5–13, end of round, Prince, Countess, Princess, Spy, Guard, Baron and Handmaid.",
        "mapping": {
            "Opening": "One card remains before the focal player's draw. The draw branches instantiate possible hidden hands, final draws, and a compatible public discard history. In protected branches the rival played Handmaid last turn. History is not identical across all branches. draw_royal also records an earlier Spy played by the focal survivor.",
            "Prince replacement": "If the deck is empty a surviving Prince target draws the set-aside card. In the prince/Guard hand branch it is the Princess; when she is already in hand the player is eliminated with no draw.",
            "Round award": "score pays every tied surviving high hand or the only survivor. favor then grants a separate token to the sole surviving Spy contributor before closing the round.",
        },
        "limits": [
            "Cards are omniscient scalar values; no player observations, bluff policy, random likelihood, or hidden-information strategy is verified. Only selected final draws and plays are in scope, and only one round is scored.",
            "draw_* specializes end-of-round hands. The included setup certificates reproduce each branch and both rival Spy histories from the physical 21-card deck. In draw_court and draw_royal the Princess is already in a hand; the unreachable Prince replacement value there is unused in the clean rules.",
        ],
        "model": model,
        "mutants": [
            mut(
                "Prince overrides mandatory Countess",
                guard("prince_self", "phase == 1 and drawn == 5"),
                "D",
                2,
                "The player holds Prince and Countess.",
                "Prince is played instead of the compulsory Countess.",
                "draw_court prince_self",
                "allowed and phase == 2",
                "Enforce Countess priority for either Prince target.",
                "compulsory-countess",
            ),
            mut(
                "Baron eliminates both tied guards",
                change("baron", 0, "hand > other") + change("baron", 1, "other > hand"),
                "F",
                3,
                "Equal hands meet in a Baron comparison.",
                "Both surviving players are eliminated.",
                "draw_baron baron",
                "not alive and not rival_alive",
                "Keep both players on equality.",
                "baron-comparison-tie",
            ),
            mut(
                "Wrong Guard guess eliminates a rival",
                change("guess_priest", 0, "other == 2"),
                "D",
                1,
                "A Guard guesses Priest against a Baron.",
                "A nonmatching card owner is eliminated.",
                "draw_guard guess_priest",
                "not rival_alive",
                "Eliminate only a matching hand.",
                "guard-guess-truth",
            ),
            mut(
                "Last-card score suppresses joint victory",
                change("score", 1, "rival_alive and (not alive or other > hand)", "if"),
                "C",
                3,
                "The players survive with hands of equal value.",
                "Only one player receives the round token.",
                "draw_baron baron score",
                "alive and rival_alive and hand == other and theirs == 0",
                "Award every tied survivor.",
                "joint-high-hand",
            ),
            mut(
                "Discarded Princess survives",
                change("prince_self", 0, True),
                "C",
                2,
                "A protected opponent forces Prince to target its player holding Princess.",
                "The Princess owner stays alive after discarding her.",
                "draw_royal prince_self",
                "alive",
                "Eliminate on every Princess discard.",
                "princess-discard-elimination",
            ),
            mut(
                "Handmaid loses shield against Prince",
                guard("prince_target", "phase == 1 and drawn == 5 and hand != 8"),
                "D",
                3,
                "The only opponent played Handmaid on their last turn.",
                "The Prince targets the shielded opponent.",
                "draw_prince prince_target",
                "allowed and protected",
                "Respect the target shield and require self-targeting here.",
                "handmaid-prince-target",
            ),
            mut(
                "Set-aside redraw loses the showdown",
                change("prince_self", 1, 1),
                "G",
                4,
                "A Prince faces a protected opponent after drawing the deck's last card; its owner discards Guard.",
                "The owner keeps rank one instead of drawing the set-aside Princess and loses the showdown.",
                "draw_prince prince_self score",
                "mine == 0 and theirs == 1 and alive",
                "Draw the actual set-aside card before comparison.",
                "empty-deck-prince-showdown",
            ),
            mut(
                "Tied Spy contribution fails to collect",
                change(
                    "favor",
                    0,
                    "alive and spy and hand != other and (not rival_alive or not rival_spy)",
                    "if",
                ),
                "G",
                4,
                "A Spy is played on the final draw and both remaining hands tie.",
                "The ordinary tie is scored, but the sole Spy player loses the separate token.",
                "draw_spy spy_card score favor",
                "settled and mine == 1 and theirs == 1 and spy",
                "Resolve the Spy payout independently of the high-hand tie.",
                "spy-tied-round-payout",
            ),
            mut(
                "Eliminated Spy contributor earns favor",
                change("favor", 0, "spy and (not rival_alive or not rival_spy)", "if"),
                "G",
                5,
                "A previous Spy player is forced by Handmaid to target their own Princess with Prince.",
                "After elimination the two channels pay favor to both the loser and survivor.",
                "draw_royal prince_self score favor",
                "settled and not alive and mine == 1",
                "Remove eliminated players from Spy bonus eligibility.",
                "spy-survival-prince-discard",
            ),
            mut(
                "Reopen the final hand after awards",
                [("terminal", False)],
                "A",
                4,
                "Tokens were distributed for the exhausted deck.",
                "The same resolved round accepts another draw without setup.",
                "draw_spy spy_card score favor draw_guard",
                "settled and allowed and phase == 1",
                "Close this round atomically and require a fresh setup.",
                "exhausted-round-reentry",
            ),
        ],
        "controls": [
            ctl(
                "Sole Spy ties",
                [],
                "draw_spy spy_card score favor",
                "mine == 2 and theirs == 1 and settled",
                "Two distinct token sources legally stack.",
            ),
            ctl(
                "Both survivors played Spy",
                initial(rival_spy=True),
                "draw_spy spy_card score favor",
                "mine == 1 and theirs == 1",
                "One Spy per player in this hidden completion; neither gets the extra token.",
            ),
            ctl(
                "A forced self-target",
                guard("prince_self", "drawn == 5 and hand != 8 and phase == 1"),
                "draw_prince prince_self score favor",
                "hand == 9 and mine == 1 and theirs == 0",
                "Self-targeting when all opponents are shielded is legal.",
            ),
            ctl(
                "Voluntary Countess",
                guard("countess", "hand == 8 and phase == 1"),
                "draw_guard countess score favor",
                "hand == 1 and theirs == 1",
                "The Countess may be played without holding King or Prince.",
            ),
            ctl(
                "Correct Guard guess",
                change("guess_baron", 0, "not (other == 3)"),
                "draw_guard guess_baron score favor",
                "not rival_alive and mine == 1",
                "The last opponent's elimination awards the round immediately.",
            ),
        ],
    }


def coup():
    state = {
        "phase": count(0, 7),
        "turns": count(0, 2),
        "coins": count(9, 20),
        "own": count(2, 2),
        "other": count(2, 2),
        "assassin": flag(True),
        "contessa": flag(),
        "proved": flag(),
    }
    actions = [
        act(
            "income",
            "phase == 0 and coins < 10",
            put("coins", "coins + 1"),
            put("phase", 6),
        ),
        act(
            "launch_coup",
            "phase == 0 and coins >= 7",
            put("coins", "coins - 7"),
            put("other", "other - 1"),
            put("phase", 6),
        ),
        act(
            "claim_assassin",
            "phase == 0 and coins >= 3 and coins < 10",
            put("phase", 1),
        ),
        act(
            "waive_challenge", "phase == 1", put("coins", "coins - 3"), put("phase", 3)
        ),
        act("challenge", "phase == 1", put("phase", 2)),
        act(
            "show_assassin",
            "phase == 2 and assassin",
            put("other", "other - 1"),
            put("coins", "coins - 3"),
            put("assassin", False),
            put("proved", True),
            put("phase", 3),
        ),
        act("withdraw_claim", "phase == 2", put("own", "own - 1"), put("phase", 6)),
        act("accept_hit", "phase == 3", put("other", "other - 1"), put("phase", 6)),
        act("block", "phase == 3", put("phase", 4)),
        act("respect_block", "phase == 4", put("phase", 6)),
        act("dispute_block", "phase == 4", put("phase", 5)),
        act(
            "show_contessa",
            "phase == 5 and contessa",
            put("own", "own - 1"),
            put("contessa", False),
            put("phase", 6),
        ),
        act("concede_block", "phase == 5", put("other", "other - 1"), put("phase", 7)),
        act("resolve_hit", "phase == 7", put("other", "other - 1"), put("phase", 6)),
        act(
            "rival_income",
            "phase == 6",
            put("turns", "turns + 1"),
            put("phase", 0),
            put("proved", False),
        ),
    ]
    model = position(
        state,
        actions,
        "own == 0 or other == 0 or turns == 2",
        ["own + other >= 1", "not proved or not assassin", "phase != 7 or other <= 1"],
    )
    return {
        "slug": "coup",
        "name": "Coup",
        "split": "validation",
        "source": "https://rules.dized.com/game/xzsTtI3VTV-2wvos3otxIg/01BDqR14SIS-pOg0SX72aw/assassinate-assassin",
        "edition": "Indie Boards & Cards original base game (publisher lists 2012 release), English publisher-verified Dized rules, consulted 2026-12-04; no Reformation",
        "sections": "Restrictions on choosing actions, Coup, Winning and losing challenges, Assassinate, Block assassinate. Product https://indieboardsandcards.com/our-games/coup/ ; index https://rules.dized.com/game/xzsTtI3VTV-2wvos3otxIg/undefined",
        "mapping": {
            "Public and private state": "Final two survivors of a multiplayer game both retain two influence. Focal player holds nine coins and one Assassin; target has no Contessa and fewer than nine coins. Both were able to accumulate or keep this position while others were eliminated.",
            "Claim sequence": "An unchallenged or proven Assassin claim commits three coins; a surrendered challenged claim loses influence and pays nothing. A proof exchanges its card with the court deck; one possible distinct nonmatching replacement is selected.",
            "Blocking and challenge": "The target may bluff Contessa. A respected block cancels the hit, leaving its price paid. A failed block challenge first removes influence for the lie, then for the original hit if the target is still in play.",
            "Coup and later turns": "A coup unconditionally removes one influence for seven coins. Ten or more forces that choice; rival_income abstracts the responding survivor's income turn and hands play back.",
        },
        "limits": [
            "Other roles, multiple challengers, stealing and deck probabilities are excluded. The role booleans select one hidden realization, without proving anything about strategic information.",
            "rival_income fixes an opponent with enough headroom that the ten-coin obligation does not apply. The modeled horizon ends at the second rival handoff or earlier when someone loses all influence. Withdrawing a claim may deliberately concede. When both influences were held, assume the other card is discarded, preserving any recorded role; subsequent claims may always be bluffs.",
        ],
        "model": model,
        "mutants": [
            mut(
                "Challenged surrender also pays",
                [
                    (
                        "actions.withdraw_claim.effects",
                        actions[6]["effects"] + [put("coins", "coins - 3")],
                    )
                ],
                "B",
                3,
                "An Assassin claim is challenged and its player declines to reveal.",
                "They pay three as well as losing influence.",
                "claim_assassin challenge withdraw_claim",
                "own == 1 and coins == 6",
                "Debit after an undisputed or proven claim.",
                "surrendered-claim-fee",
            ),
            mut(
                "Unheld Contessa can be proven",
                guard("show_contessa", "phase == 5"),
                "D",
                3,
                "A target without Contessa is challenged over its block.",
                "An invented card proof costs the challenger influence.",
                "claim_assassin waive_challenge block dispute_block show_contessa",
                "allowed and own == 1",
                "Require the actual hidden card for proof.",
                "unheld-role-proof",
            ),
            mut(
                "Ten coins bypass mandatory coup",
                guard("income", "phase == 0 and coins <= 10"),
                "F",
                3,
                "Income raises nine coins to ten and the next focal turn begins.",
                "The compulsory coup is deferred for further income.",
                "income rival_income income",
                "coins == 11",
                "Make all voluntary actions require strictly fewer than ten.",
                "mandatory-coup-at-ten",
            ),
            mut(
                "Coup wipes the entire family",
                change("launch_coup", 1, 0),
                "C",
                1,
                "The target holds two unrevealed cards.",
                "A single coup eliminates both influences.",
                "launch_coup",
                "terminal and other == 0",
                "Choose just one influence to lose.",
                "coup-single-influence",
            ),
            mut(
                "Unchallenged claim is free",
                change("waive_challenge", 0, "coins"),
                "B",
                2,
                "The target does not challenge Assassin.",
                "The attack reaches the block window without the fee.",
                "claim_assassin waive_challenge",
                "phase == 3 and coins == 9",
                "Charge three upon confirmation.",
                "confirmed-assassin-fee",
            ),
            mut(
                "Contessa intercepts an unconditional coup",
                [
                    (
                        "actions.launch_coup.effects",
                        [put("coins", "coins - 7"), put("phase", 3)],
                    )
                ],
                "G",
                4,
                "A seven-coin coup is incorrectly routed through an Assassin's response window.",
                "The target bluffs Contessa; honoring the block avoids an uncounterable loss.",
                "launch_coup block respect_block",
                "allowed and coins == 2 and other == 2 and phase == 6",
                "Resolve the coup directly and expose the Contessa window only for assassination.",
                "unconditional-coup-interception",
            ),
            mut(
                "Failed block suppresses its underlying hit",
                change("concede_block", 1, 6),
                "G",
                5,
                "A challenged bluffing Contessa yields against a paid assassination.",
                "The underlying loss is swallowed, so the two-influence defender survives.",
                "claim_assassin waive_challenge block dispute_block concede_block",
                "phase == 6 and other == 1",
                "Resume the pending assassination after challenge loss.",
                "counterchallenge-and-underlying-hit",
            ),
            mut(
                "Bluffed block refunds the proof-backed fee",
                [
                    (
                        "actions.respect_block.effects",
                        actions[9]["effects"] + [put("coins", "coins + 3", "proved")],
                    )
                ],
                "G",
                5,
                "The attacker proves Assassin, costing the challenger influence; the surviving target subsequently bluffs a block and is believed.",
                "The earlier established fee reappears when this counterclaim succeeds.",
                "claim_assassin challenge show_assassin block respect_block",
                "phase == 6 and proved and coins == 9",
                "Keep paid assassination cost independent of later block.",
                "proof-followed-by-refunded-block",
            ),
            mut(
                "Challenger's penalty cancels the accepted hit",
                change("accept_hit", 0, "not proved", "if"),
                "G",
                4,
                "The defender unsuccessfully challenges a real Assassin and accepts the subsequent hit.",
                "Only the challenge penalty is applied and the defender survives.",
                "claim_assassin challenge show_assassin accept_hit",
                "other == 1 and proved and phase == 6",
                "Resolve the two reasons for losing influence separately.",
                "failed-challenge-and-accepted-hit",
            ),
            mut(
                "Income interrupts a live counterclaim",
                guard("income", "(phase == 0 or phase == 4) and coins < 10"),
                "E",
                4,
                "A paid hit awaits the attacker's response to the announced block.",
                "A new ordinary action silently abandons the live counterclaim.",
                "claim_assassin waive_challenge block income",
                "allowed and phase == 6 and coins == 7",
                "Allow ordinary actions only on an open turn.",
                "interrupt-counterclaim",
            ),
        ],
        "controls": [
            ctl(
                "Credible bluff",
                [],
                "claim_assassin waive_challenge block respect_block",
                "coins == 6 and other == 2",
                "A target can claim an absent role if nobody contests it.",
            ),
            ctl(
                "Truthful Contessa",
                initial(contessa=True),
                "claim_assassin waive_challenge block dispute_block show_contessa",
                "own == 1 and other == 2",
                "A successful role proof loses the challenger influence.",
            ),
            ctl(
                "False Assassin gives way",
                initial(assassin=False),
                "claim_assassin challenge withdraw_claim",
                "coins == 9 and own == 1",
                "An unsuccessful initial claim is free of assassination cost.",
            ),
            ctl(
                "Coup at exactly seven",
                initial(coins=7),
                "launch_coup",
                "coins == 0 and other == 1",
                "The coup fee can consume every coin.",
            ),
            ctl(
                "Mandatory coup at ten",
                initial(coins=10),
                "launch_coup",
                "other == 1 and coins == 3",
                "The exact trigger allows and requires the paid coup.",
            ),
        ],
    }


def confirm_last_draw(deal, held, last, rival, shield, played_spy, rival_spy):
    """Replay a constructive 2019 two-player round prefix up to its final draw."""
    from collections import Counter

    aside, initial_hands, initial_deck, actor, commands = deal
    # First set-aside card is face down; next three are face up in this edition.
    assert Counter(aside + initial_hands + initial_deck) == Counter(
        "001111112233445566789"
    )
    cards = list(map(int, initial_deck))
    hands = list(map(int, initial_hands))
    shields = [False, False]
    spies = [False, False]
    for command in commands.split(","):
        rival_index = 1 - actor
        shields[actor] = False
        pair = [hands[actor], cards.pop(0)]
        card = int(command[0])
        assert card in pair and not (
            8 in pair and (5 in pair or 7 in pair) and card != 8
        )
        pair.remove(card)
        hands[actor] = pair[0]
        if card == 0:
            spies[actor] = True
        elif card == 3 and not shields[rival_index]:
            assert hands[actor] == hands[rival_index]
        elif card == 4:
            shields[actor] = True
        elif card == 5:
            target = int(command[1])
            assert target == actor or not shields[target]
            assert hands[target] != 9 and cards
            spies[target] |= hands[target] == 0
            hands[target] = cards.pop(0)
        elif card == 6:
            taken = cards[:2]
            del cards[:2]
            kept, *returned = map(int, command[1:])
            assert Counter([hands[actor], *taken]) == Counter([kept, *returned])
            hands[actor] = kept
            cards.extend(returned)
        elif card == 7 and not shields[rival_index]:
            hands.reverse()
        else:
            # A Guard can name any non-Guard, non-matching rank. A Priest or
            # Countess removes nobody; targeting a protected rival has no effect.
            assert card in {1, 2, 3, 7, 8}
        actor = rival_index
    assert actor == 0 and cards == [last] and hands == [held, rival]
    assert shields[1] == shield and spies == [played_spy, rival_spy]


LAST_DRAW_DEALS = {
    ("baron", False): (
        "9005",
        "11",
        "124168716235143",
        1,
        "1,2,4,1,6187,1,6123,51,4,3,8,7,2",
    ),
    ("baron", True): (
        "9553",
        "11",
        "618227401141603",
        0,
        "6118,2,2,7,4,0,1,1,4,1,6103,1,8,0",
    ),
    ("court", False): (
        "0053",
        "89",
        "111612474311625",
        0,
        "1,1,1,6912,4,7,4,3,1,1,6825,1,2,2",
    ),
    ("court", True): (
        "0533",
        "89",
        "116411472011625",
        0,
        "1,1,6841,1,4,7,2,0,1,1,6825,4,1,2",
    ),
    ("guard", False): (
        "9005",
        "83",
        "631224514711161",
        1,
        "6331,2,2,4,51,4,7,1,1,1,6311,1,1",
    ),
    ("guard", True): (
        "9553",
        "83",
        "471416121120601",
        0,
        "4,7,1,4,1,6132,1,1,2,0,6801,1,2,0",
    ),
    ("prince", False): (
        "9005",
        "12",
        "161833211174645",
        0,
        "1,6128,3,3,1,1,1,1,7,4,6145,2,8,4",
    ),
    ("prince", True): (
        "9533",
        "12",
        "071161104814625",
        0,
        "1,2,1,7,6111,0,4,8,1,0,6125,1,1,4",
    ),
    ("royal", False): (
        "0533",
        "92",
        "141701161182645",
        0,
        "1,2,1,7,0,1,1,6119,8,1,6445,1,4,4",
    ),
    ("royal", True): (
        "6533",
        "92",
        "181111470210645",
        0,
        "1,8,1,1,1,1,4,7,0,2,1,0,6945,4",
    ),
    ("spy", False): (
        "9055",
        "22",
        "131461148711630",
        0,
        "1,3,1,4,6211,4,8,7,1,1,6230,1,1,3",
    ),
    ("spy", True): (
        "9553",
        "22",
        "311118604174610",
        0,
        "3,1,1,1,1,8,6204,1,7,4,6210,0,4,1",
    ),
}


def opening_certificates(game):
    draws = {
        act["id"]: {effect["set"]: effect["value"] for effect in act["effects"]}
        for act in game["model"]["actions"]
        if act["id"].startswith("draw_")
    }
    certificates = []
    for (branch, prior_rival_spy), deal in LAST_DRAW_DEALS.items():
        fields = draws["draw_" + branch]
        confirm_last_draw(
            deal,
            fields["hand"],
            fields["drawn"],
            fields["other"],
            fields["protected"],
            fields["spy"],
            prior_rival_spy,
        )
        if branch == "prince":
            assert deal[0][0] == "9"
        certificates.append(
            {
                "draw": branch,
                "rival_spy": prior_rival_spy,
                "set_aside": deal[0],
                "hands": deal[1],
                "deck": deal[2],
                "first_seat": deal[3],
                "plays": deal[4],
            }
        )
    game["setup_certificates"] = certificates
    game["certificate_format"] = (
        "Ranks follow the 2019 deck. From left to right: set_aside "
        "starts with the hidden replacement and then three exposed cards; deck is top-first. "
        "plays lists one card per turn. A Prince appends target seat. A Chancellor appends the "
        "kept rank and the cards returned to the bottom, top-first. A Guard always names an "
        "incorrect legal rank. confirm_last_draw independently checks the physical history."
    )


GAMES = [catan(), splendor(), love_letter(), coup()]
opening_certificates(next(g for g in GAMES if g["slug"] == "love-letter"))
for game, texts in zip(
    GAMES,
    [
        [
            "A settlement beside a producing forest receives one lumber if the robber is elsewhere.",
            "도둑이 다른 칸에 있을 때 생산하는 숲에 인접한 정착지는 목재 한 장을 받는다.",
        ],
        [
            "You may take two matching gem tokens only if at least four remain in that pile before you take them.",
            "같은 색 보석 토큰 두 개를 가져가려면 가져가기 전에 그 색 더미에 네 개 이상 있어야 한다.",
        ],
        [
            "If the Prince forces you to discard the Princess, you are eliminated from the round.",
            "왕자의 효과로 공주를 버리면 그 라운드에서 탈락한다.",
        ],
        [
            "A successful Contessa block stops an assassination while the assassin still pays the three coins.",
            "백작부인이 암살을 막아도 암살을 선언한 플레이어는 동전 세 개를 지불한다.",
        ],
    ],
    strict=True,
):
    game["prose_inputs"] = texts

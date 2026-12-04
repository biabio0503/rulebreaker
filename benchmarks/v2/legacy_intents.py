"""Public game-wide contracts authored from the edition mappings, without case data.

These do not purport to encode a complete rulebook. The denominator stays 100.
"""

from panels import prop


def properties_for(game):
    import json

    from panels import BENCH

    source = json.loads((BENCH / "games" / game / "reference.json").read_text())[
        "source"
    ]

    def transition(name, rule):
        return prop(name + "_result", "transition", source, action=name, expect=rule)

    def invariant(name, rule):
        return prop(name, "invariant", source, expect=rule)

    def conservation(name, fields):
        return prop(name, "resource_conservation", source, fields=fields)

    contracts = {
        "catan": [
            conservation("wood_stock", ["wood", "foe_wood", "supply_wood"]),
            conservation("brick_stock", ["brick", "victim", "supply_brick"]),
            transition(
                "exchange", "post_wood == pre_wood - 4 and post_brick == pre_brick + 1"
            ),
            transition(
                "lay_road", "post_road and post_road_pieces == pre_road_pieces - 1"
            ),
        ],
        "connect-four": [
            transition(
                name + "_" + sq,
                f"post_open_slots == pre_open_slots - 1 and post_{sq} == {n}",
            )
            for name, n in (("red", 1), ("gold", 2))
            for sq in ("a6", "e5", "e6", "f6", "g5", "g6")
        ],
        "othello": [
            conservation("board_occupancy", ["black", "white", "empty"]),
            invariant(
                "winner_larger",
                "not ended or (black > white and winner == 1) or (white > black and winner == 2) or (black == white and winner == 0)",
            ),
        ],
        "monopoly": [
            conservation(
                "houses",
                ["bank_houses", "other_houses", "kentucky", "indiana", "illinois"],
            ),
            *[
                transition("build_" + street, "post_cash == pre_cash - 150")
                for street in ("kentucky", "illinois", "indiana")
            ],
        ],
        "splendor": [
            conservation("diamonds", ["white", "pile"]),
            conservation("jokers", ["gold", "bank_gold"]),
            invariant("reserve_cap", "holds <= 3"),
        ],
        "uno": [
            invariant(
                "round_winner_empty",
                "(round_winner != 2 or b_cards == 0) and (round_winner != 3 or c_cards == 0)",
            ),
            invariant(
                "score_target",
                "(game_winner != 2 or bob_points >= 500) and (game_winner != 3 or cara_points >= 500)",
            ),
        ],
        "coup": [
            transition("income", "post_coins == pre_coins + 1"),
            transition(
                "launch_coup",
                "post_coins == pre_coins - 7 and post_other == pre_other - 1",
            ),
            transition("withdraw_claim", "post_coins == pre_coins"),
        ],
        "love-letter": [
            invariant(
                "alive_award", "(alive or mine == 0) and (rival_alive or theirs == 0)"
            ),
            invariant(
                "tied_survivors",
                "not settled or not alive or not rival_alive or hand != other or (mine >= 1 and theirs >= 1)",
            ),
        ],
        "lost-cities": [
            invariant("exclusive_result", "not ahead or not behind"),
            invariant("flat_length_bonus", "length_bonus == 0 or length_bonus == 20"),
        ],
        "six-nimmt": [
            invariant(
                "ascending",
                "(left < 2 or card < second) and (left < 3 or second < third)",
            ),
            *[
                invariant("row_size_" + str(i), f"len{i} >= 1 and len{i} <= 5")
                for i in range(4)
            ],
        ],
    }
    return contracts[game]

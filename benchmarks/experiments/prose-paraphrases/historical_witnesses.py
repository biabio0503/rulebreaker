"""Published eight prior interpretations as witness-level checks, not full-game gold."""

# (abstract move, expected allowed/denied, expected projection, optional terminal)
# Branches restart at the declared initial state.
EXAMPLES = {
    "chips": (
        (1,),
        [
            [
                ("take", True, (4,), False),
                ("take", True, (7,), True),
                ("take", False, (7,), True),
            ]
        ],
    ),
    "reserve": (
        (4, 0),
        [
            [
                ("withdraw", True, (3, 1), None),
                ("withdraw", True, (2, 2), None),
                ("withdraw", True, (1, 3), None),
                ("withdraw", True, (0, 4), None),
                ("withdraw", False, (0, 4), None),
            ]
        ],
    ),
    "reward": (
        (0,),
        [
            [
                ("earn", True, (4,), False),
                ("earn", True, (8,), False),
                ("earn", True, (12,), True),
                ("earn", False, (12,), True),
            ]
        ],
    ),
    "gate": (
        (False,),
        [
            [
                ("pass", False, (False,), None),
                ("light", True, (True,), None),
                ("pass", True, (False,), None),
                ("pass", False, (False,), None),
            ]
        ],
    ),
    "dice": (
        (0,),
        [
            [
                ("six", True, (6,), None),
                ("two", True, (8,), None),
                ("three", True, (8,), None),
                ("one", True, (9,), None),
            ]
        ],
    ),
    "alternation": (
        (),
        [
            [
                ("yellow", False, (), None),
                ("blue", True, (), None),
                ("blue", False, (), None),
                ("yellow", True, (), None),
            ]
        ],
    ),
    "exchange": (
        (5, 0),
        [
            [
                ("trade", True, (3, 1), None),
                ("trade", True, (1, 2), None),
                ("trade", False, (1, 2), None),
            ]
        ],
    ),
    "bonus": (
        (0,),
        [
            [
                ("play", True, (2,), None),
                ("play", True, (9,), None),
                ("play", True, (11,), None),
                ("nextturn", True, (11,), None),
                ("play", True, (13,), None),
            ]
        ],
    ),
}

# Exercise the entire explicitly stated die face domain at the starting square.
for number, label in enumerate(("one", "two", "three", "four", "five", "six"), start=1):
    EXAMPLES["dice"][1].append([(label, True, (number,), None)])

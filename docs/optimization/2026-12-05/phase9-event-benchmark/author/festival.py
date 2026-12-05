"""Five independent festival editions. Counts are local scenario limits."""

from editions import (
    action as a,
)
from editions import (
    edge,
    family,
    graph,
    graph_target,
    permission,
    require,
    state,
)
from editions import (
    invariant as inv,
)
from editions import (
    mutate as m,
)
from editions import (
    trace as t,
)
from editions import (
    transition as tr,
)

passport = family(
    "trail-passport",
    "An issued passport records the two different campus missions before a stamped diploma can be exchanged.",
    {
        "card": False,
        "garden": False,
        "library": False,
        "stamps": (0, 4, 0),
        "diploma": False,
    },
    [
        a("issue", "not card", ("card", True)),
        a(
            "garden_visit",
            "card and not garden",
            ("garden", True),
            ("stamps", "stamps + 1"),
            ("visits", 1),
        ),
        a(
            "library_visit",
            "card and not library",
            ("library", True),
            ("stamps", "stamps + 1"),
            ("visits", 1),
        ),
        a("exchange", "card and stamps >= 2", ("diploma", True)),
    ],
    "diploma",
    [
        require(
            "passport_holder",
            "garden_visit",
            "card",
            "Only an issued passport collects garden stamps.",
        ),
        inv(
            "two_stations",
            "not diploma or (garden and library)",
            "The diploma represents both stations.",
        ),
        graph(
            "can_finish", "reachability", "There is a way to earn a diploma.", "diploma"
        ),
    ],
    [
        t(
            "!garden_visit issue library_visit garden_visit exchange",
            terminal=True,
            contribution={"visits": 2},
        ),
        t("issue library_visit !library_visit", state={"stamps": 1}),
    ],
    [
        m(
            "Unissued passport records mission",
            "eligibility",
            permission("garden_visit", "card", "passport_holder"),
            "garden_visit",
            ("garden_visit", "guard", "not garden"),
        ),
        m(
            "Garden prints a second receipt on the same stop",
            "duplicate_resource",
            state("stamps <= visits", "invariant_0"),
            "issue garden_visit",
            ("garden_visit", 1, "stamps + 2"),
        ),
        m(
            "Early exchange skips the second station",
            "prerequisite",
            state("not diploma or (garden and library)", "two_stations"),
            "issue library_visit exchange",
            ("exchange", "guard", "card and stamps >= 1"),
        ),
    ],
    explicit=("stamps <= visits",),
    exception="The two stations can be completed in either order.",
)
escrow = family(
    "prize-escrow",
    "A prepaid prize token moves between a wristband and a reserve locker before collection.",
    {"wallet": (0, 2, 1), "locker": (0, 2, 0), "packaged": False, "delivered": False},
    [
        a(
            "reserve",
            "wallet > 0 and locker == 0",
            ("wallet", "wallet - 1"),
            ("locker", "locker + 1"),
        ),
        a(
            "release",
            "locker > 0 and not packaged",
            ("locker", "locker - 1"),
            ("wallet", "wallet + 1"),
        ),
        a("wrap", "locker > 0 and not packaged", ("packaged", True)),
        a("collect", "packaged", ("delivered", True)),
    ],
    "delivered",
    [
        inv(
            "escrow_total",
            "wallet + locker == 1",
            "One paid token exists across the wristband and reserve locker.",
        ),
        require("pack_first", "collect", "packaged", "Hand over only a wrapped prize."),
    ],
    [
        t("reserve release reserve wrap collect", terminal=True, state={"wallet": 0}),
        t("reserve wrap !release", state={"locker": 1}),
    ],
    [
        m(
            "Unlock leaves a copy of the reservation",
            "duplicate_resource",
            state("wallet + locker == 1", "escrow_total"),
            "reserve release",
            ("release", 0, "locker"),
        ),
        m(
            "Hand-over accepts an unwrapped reservation",
            "permission",
            permission("collect", "packaged", "pack_first"),
            "reserve collect",
            ("collect", "guard", "locker > 0"),
        ),
    ],
    exception="Returning an unwrapped reservation and booking again is permitted.",
)
lounge = family(
    "lounge-lottery",
    "Guests may enter a draw, or present a VIP invitation for immediate lounge access.",
    {
        "registered": False,
        "invited": False,
        "drawn": False,
        "ticket": False,
        "inside": False,
    },
    [
        a("register", "not registered", ("registered", True)),
        a("present_invite", "not registered", ("registered", True), ("invited", True)),
        a("draw", "registered and not drawn", ("drawn", True), ("ticket", True)),
        a("enter", "registered and (ticket or invited)", ("inside", True)),
    ],
    "inside",
    [
        require(
            "entry_pass",
            "enter",
            "ticket or invited",
            "Admit holders of a drawn ticket or VIP invitation.",
        ),
        tr(
            "draw_receipt",
            "draw",
            "post_ticket",
            "A drawn guest receives their entrance ticket.",
        ),
    ],
    [
        t("present_invite enter", terminal=True),
        t("register !enter draw enter", terminal=True),
    ],
    [
        m(
            "General registry is mistaken for an invitation",
            "eligibility",
            permission("enter", "ticket or invited", "entry_pass"),
            "register enter",
            ("enter", "guard", "registered"),
        ),
        m(
            "Drawing marks the ballot used without issuing entry",
            "missing_effect",
            edge("draw", "post_ticket", "draw_receipt"),
            "register draw",
            ("draw", 1, False),
        ),
    ],
    exception="VIP invitation holders legitimately bypass the draw.",
)
capacity = family(
    "timed-booth",
    "A booth releases a timed pass after check-in, then may allot one shared demonstration seat and one waiting slip.",
    {
        "checked": False,
        "issued": False,
        "seats": (0, 2, 0),
        "waiting": False,
        "left": False,
    },
    [
        a("check_in", "not checked", ("checked", True)),
        a("print_pass", "checked and not issued", ("issued", True)),
        a("book", "issued and seats == 0", ("seats", "seats + 1")),
        a("waitlist", "seats == 1 and not waiting", ("waiting", True)),
        a("depart", "issued", ("left", True)),
    ],
    "left",
    [
        inv(
            "seat_limit",
            "seats <= 1",
            "Only one demonstration seat is released per timeslot.",
        ),
        graph(
            "wait_available",
            "reachability",
            "It must be possible to join the waiting list once the seat is taken.",
            "waiting",
        ),
    ],
    [
        t("check_in print_pass book waitlist depart", terminal=True),
        t("check_in print_pass depart", state={"seats": 0}, terminal=True),
    ],
    [
        m(
            "Second seat issued within one slot",
            "capacity",
            state("seats <= 1", "invariant_0", "seat_limit"),
            "check_in print_pass book book",
            ("book", "guard", "issued and seats < 2"),
        ),
        m(
            "Waitlist threshold exceeds the entire booth capacity",
            "unreachable_goal",
            graph_target("unreachable", "wait_available", expect="waiting"),
            "",
            ("waitlist", "guard", "seats == 2 and not waiting"),
            tags=("contradiction", "excessive_guard"),
        ),
    ],
    explicit=("seats <= 1",),
    exception="A checked-in pass holder may depart without reserving a seat.",
)
appeal = family(
    "stamp-appeal",
    "After a disputed stamp, the booth and information desk exchange a correction file before the duty manager closes it.",
    {"stage": (0, 5, 0), "ack": False},
    [
        a("file", "stage == 0", ("stage", 1)),
        a("inspect", "stage == 1", ("stage", 2)),
        a("route", "stage == 2", ("stage", 3)),
        a("query", "stage == 3", ("stage", 4)),
        a("reply", "stage == 4", ("stage", 3), ("ack", True)),
        a("resolve", "stage == 3 and ack", ("stage", 5)),
    ],
    "stage == 5",
    [
        graph(
            "reachable_desk",
            "reachability",
            "The case can reach the information desk.",
            "stage == 3",
        )
    ],
    [
        t("file inspect route query reply resolve", terminal=True),
        t("file inspect", state={"stage": 2}),
    ],
    [
        m(
            "Reciprocal referrals strand a disputed file",
            "closed_cycle",
            graph_target("closed_cycle", "settlement_cycle"),
            "file inspect route query reply",
            ("resolve", "guard", "stage == 3 and ack and not ack"),
            tags=("contradiction",),
        )
    ],
    duties=(
        graph(
            "settlement_cycle",
            "closed_cycle",
            "Every mandatory appeal route must retain a way out of a recurring referral.",
        ),
    ),
    exception="A repeated desk consultation is permitted while resolution remains available.",
)
FAMILIES = [passport, escrow, lounge, capacity, appeal]

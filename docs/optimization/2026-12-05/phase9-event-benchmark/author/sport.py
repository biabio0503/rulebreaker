"""Deposit, relay, finish record, heats and appeals."""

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

entry = family(
    "entry-deposit",
    "A registration desk takes a three-unit entry fee, issues a bib and returns a one-unit administration-adjusted refund for an unused entry.",
    {
        "application": False,
        "paid": False,
        "cash": (0, 8, 4),
        "bib": False,
        "started": False,
        "returned": False,
    },
    [
        a("apply", "not application", ("application", True)),
        a("pay", "application and not paid", ("paid", True), ("cash", "cash - 3")),
        a("assign_bib", "paid and not bib", ("bib", True)),
        a("race", "bib", ("started", True)),
        a("cancel", "paid and not started", ("returned", True), ("cash", "cash + 1")),
    ],
    "started or returned",
    [
        tr(
            "refund_amount",
            "cancel",
            "post_cash == pre_cash + 1",
            "A cancellation returns one unit after administration.",
        ),
        require(
            "paid_bib", "assign_bib", "paid", "Only paid applications receive a bib."
        ),
    ],
    [
        t("apply pay assign_bib race", terminal=True, state={"cash": 1}),
        t("apply pay cancel", terminal=True, state={"cash": 2}),
    ],
    [
        m(
            "Cancellation refunds the full entry charge",
            "wrong_debit",
            edge("cancel", "post_cash == pre_cash + 1", "refund_amount"),
            "apply pay cancel",
            ("cancel", 1, "cash + 3"),
        ),
        m(
            "Unpaid application is assigned a racing bib",
            "eligibility",
            permission("assign_bib", "paid", "paid_bib"),
            "apply assign_bib",
            ("assign_bib", "guard", "application and not bib"),
        ),
        m(
            "Entrant is released to race before bib assignment",
            "prerequisite",
            state("not started or bib", "invariant_0"),
            "apply pay race",
            ("race", "guard", "paid"),
        ),
    ],
    explicit=("not started or bib",),
    exception="Cancellation after payment legitimately refunds part of the fee.",
)
relay = family(
    "relay-substitute",
    "A captain lists a starter; if withdrawn, a reserve may be named before roll call locks the active roster.",
    {
        "captain": False,
        "starter": False,
        "withdrawn": False,
        "reserve": False,
        "locked": False,
        "racing": False,
    },
    [
        a("appoint", "not captain", ("captain", True)),
        a("list_runner", "captain and not starter", ("starter", True)),
        a("withdraw", "starter and not locked and not withdrawn", ("withdrawn", True)),
        a("substitute", "withdrawn and not locked", ("reserve", True)),
        a("roll_call", "starter and (not withdrawn or reserve)", ("locked", True)),
        a("start", "locked", ("racing", True)),
    ],
    "racing",
    [
        inv(
            "runner_present",
            "not racing or (not withdrawn or reserve)",
            "A withdrawn starter needs a reserve before racing.",
        ),
        require(
            "reserve_window",
            "substitute",
            "withdrawn",
            "Only a recorded withdrawal opens substitution.",
        ),
    ],
    [
        t("appoint list_runner withdraw substitute roll_call start", terminal=True),
        t("appoint list_runner roll_call start", terminal=True),
    ],
    [
        m(
            "Roster can lock with an empty lane",
            "missing_guard",
            state("not racing or (not withdrawn or reserve)", "runner_present"),
            "appoint list_runner withdraw roll_call start",
            ("roll_call", "guard", "starter"),
        ),
        m(
            "Reserve may be entered alongside active starter",
            "eligibility",
            permission("substitute", "withdrawn", "reserve_window"),
            "appoint list_runner substitute",
            ("substitute", "guard", "starter and not locked"),
        ),
    ],
    exception="A pre-race reserve legitimately takes a withdrawn starter's place.",
)
finish = family(
    "finish-token-scan",
    "At a timed community run, a finisher crosses the line and presents a personal barcode and finish token for a recorded result.",
    {
        "started": False,
        "crossed": False,
        "token": False,
        "barcode": False,
        "recorded": False,
        "returned": False,
    },
    [
        a("start", "not started", ("started", True)),
        a("cross", "started and not crossed", ("crossed", True), ("token", True)),
        a("show_code", "not barcode", ("barcode", True)),
        a("scan", "crossed and barcode and token and not recorded", ("recorded", True)),
        a("return_token", "crossed and token", ("token", False), ("returned", True)),
    ],
    "returned",
    [
        require(
            "identification",
            "scan",
            "barcode and token",
            "Pair a personal barcode and finish token to record the result.",
        ),
        inv(
            "finish_line",
            "not recorded or crossed",
            "A recorded finisher completed the course.",
        ),
    ],
    [
        t(
            "show_code start cross scan return_token",
            terminal=True,
            state={"recorded": True},
        ),
        t("start cross !scan return_token", terminal=True, state={"recorded": False}),
    ],
    [
        m(
            "Unidentified finish is recorded",
            "missing_guard",
            permission("scan", "barcode and token", "identification"),
            "start cross scan",
            ("scan", "guard", "crossed and token and not recorded"),
        ),
        m(
            "Checking a barcode can mark a finish before the line",
            "effect_mismatch",
            state("not recorded or crossed", "finish_line", "invariant_0"),
            "show_code",
            ("show_code", None, {"set": "recorded", "value": True}),
        ),
    ],
    explicit=("not recorded or crossed",),
    source="parkrun-results",
    exception="An unscanned participant can still return the finish token.",
)
heats = family(
    "heat-lanes",
    "One athlete qualifies through a heat and may enter one final division. A posted lane list can be amended before check-in.",
    {
        "qualified": False,
        "list": (0, 2, 0),
        "checked": False,
        "starts": (0, 3, 0),
        "posted": False,
    },
    [
        a("qualify", "not qualified", ("qualified", True)),
        a("open_lane", "qualified and list == 0", ("list", 1)),
        a("amend", "list == 1 and not checked", ("list", 2)),
        a("check", "list > 0 and not checked", ("checked", True)),
        a("final", "checked and starts == 0", ("starts", "starts + 1")),
        a("post", "starts > 0", ("posted", True)),
    ],
    "posted",
    [
        inv("single_division", "starts <= 1", "This registration can start one final."),
        graph(
            "amended_lane",
            "reachability",
            "The amended division must be available to a checked athlete.",
            "checked and list == 2",
        ),
    ],
    [
        t("qualify open_lane amend check final post", terminal=True),
        t("qualify open_lane check !amend final post", terminal=True),
    ],
    [
        m(
            "Repeated final starts share one registration",
            "quota",
            state("starts <= 1", "single_division", "invariant_0"),
            "qualify open_lane check final final",
            ("final", "guard", "checked and starts < 2"),
        ),
        m(
            "Amending a lane requires two mutually exclusive list states",
            "unreachable_goal",
            graph_target("unreachable", "amended_lane", expect="checked and list == 2"),
            "",
            ("amend", "guard", "list == 1 and list == 2"),
            tags=("contradiction",),
        ),
    ],
    explicit=("starts <= 1",),
    exception="A lane amendment before check-in is legitimate.",
)
appeals = family(
    "podium-protest",
    "An official posts provisional places, a protest holds the podium, and adjudication lifts the hold before medals are presented.",
    {"provisional": False, "protest": False, "adjudicated": False, "medal": False},
    [
        a("post_places", "not provisional", ("provisional", True)),
        a("protest", "provisional and not protest", ("protest", True)),
        a("adjudicate", "protest and not adjudicated", ("adjudicated", True)),
        a("present", "provisional and (not protest or adjudicated)", ("medal", True)),
    ],
    "medal",
    [
        graph(
            "podium_finish", "reachability", "A final podium must be possible.", "medal"
        )
    ],
    [
        t("post_places protest adjudicate present", terminal=True),
        t("post_places present", terminal=True),
    ],
    [
        m(
            "Medal ceremony proceeds during an unresolved protest",
            "prerequisite",
            state("not medal or not protest or adjudicated"),
            "post_places protest present",
            ("present", "guard", "provisional"),
        )
    ],
    exception="With no protest the ceremony proceeds directly.",
)
FAMILIES = [entry, relay, finish, heats, appeals]

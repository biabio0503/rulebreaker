"""Dues, workshop, delegation, orientation and reimbursement policies."""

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

dues = family(
    "dues-ballot",
    "Ballot credentials are issued after enrolment and collection of two fee units; withdrawal restores the seat without undoing ballot use.",
    {
        "member": False,
        "paid": False,
        "balance": (0, 5, 3),
        "voted": False,
        "ballots": (0, 3, 0),
        "closed": False,
    },
    [
        a("enrol", "not member", ("member", True)),
        a(
            "pay",
            "member and not paid and balance >= 2",
            ("balance", "balance - 2"),
            ("paid", True),
        ),
        a(
            "vote",
            "member and paid and not voted",
            ("voted", True),
            ("ballots", "ballots + 1"),
        ),
        a("leave", "member", ("member", False)),
        a("adjourn", "ballots > 0", ("closed", True)),
    ],
    "closed",
    [
        tr(
            "fee_amount",
            "pay",
            "post_balance == pre_balance - 2",
            "Collect two dues units in one payment.",
        ),
        inv(
            "one_ballot",
            "ballots <= 1",
            "Each election credential carries one lifetime ballot.",
        ),
    ],
    [
        t("enrol pay vote adjourn", terminal=True),
        t("enrol leave enrol", state={"member": True, "paid": False}),
    ],
    [
        m(
            "Fee collector debits only one unit",
            "wrong_debit",
            edge("pay", "post_balance == pre_balance - 2", "fee_amount"),
            "enrol pay",
            ("pay", 0, "balance - 1"),
        ),
        m(
            "Dues ledger survives a missing membership check",
            "eligibility",
            permission("vote", "member"),
            "enrol pay leave vote",
            ("vote", "guard", "paid and not voted"),
        ),
        m(
            "Ballot use is cleared on withdrawal",
            "wrong_reset",
            state("ballots <= 1", "one_ballot", "invariant_0"),
            "enrol pay vote leave enrol vote",
            ("leave", None, {"set": "voted", "value": False}),
            tags=("quota",),
        ),
    ],
    explicit=("ballots <= 1",),
    exception="A returning member keeps a paid dues receipt for this election.",
)
workshop = family(
    "workshop-ledger",
    "A member may attend successive rounds; a lead workshop cycle earns two units and a practice cycle one.",
    {"round": (0, 2, 0), "session": (0, 2, 0), "closed": False},
    [
        a("practice", "round < 2 and session == 0", ("session", 1)),
        a("lead", "round < 2 and session == 0", ("session", 2)),
        a(
            "credit",
            "session > 0",
            ("reward", "session"),
            ("visits", 1),
            ("round", "round + 1"),
            ("session", 0),
        ),
        a("end_day", "round > 0 and session == 0", ("closed", True)),
    ],
    "closed",
    [
        tr(
            "credit_tariff",
            "credit",
            "post_reward == pre_reward + pre_session",
            "Practice earns one and leading earns two.",
        ),
        inv(
            "attendance_total",
            "visits == round",
            "One completed round records one attendance.",
        ),
    ],
    [
        t("practice credit lead credit end_day", reward=3, terminal=True),
        t("lead !practice credit end_day", reward=2, terminal=True),
    ],
    [
        m(
            "Lead and practice receive the practice tariff",
            "unfair_reward",
            edge("credit", "post_reward == pre_reward + pre_session", "credit_tariff"),
            "lead credit",
            ("credit", 0, 1),
        ),
        m(
            "A completed workshop fails to count attendance",
            "missing_effect",
            state("visits == round", "attendance_total", "invariant_0"),
            "practice credit",
            ("credit", 1, 0),
        ),
    ],
    explicit=("visits == round",),
    exception="The higher lead tariff and participation in a second round are intentional.",
)
delegate = family(
    "delegate-desk",
    "At a club social a participant may choose an ordinary badge or verify a desk credential; only a seated desk delegate can override a lost tag.",
    {
        "badge": False,
        "delegate": False,
        "seated": False,
        "lost": False,
        "override": False,
        "closed": False,
    },
    [
        a("member_badge", "not badge", ("badge", True)),
        a("desk_badge", "not badge", ("badge", True), ("delegate", True)),
        a("sit", "badge and not seated", ("seated", True)),
        a("report_tag", "seated and not lost", ("lost", True)),
        a("override_tag", "delegate and seated and lost", ("override", True)),
        a("close", "lost", ("closed", True)),
    ],
    "closed",
    [
        require(
            "desk_authority",
            "override_tag",
            "delegate",
            "Override access is reserved for verified desk delegates.",
        ),
        graph(
            "close_possible", "reachability", "A tag report can be closed.", "closed"
        ),
    ],
    [
        t("desk_badge sit report_tag override_tag close", terminal=True),
        t("member_badge sit report_tag !override_tag close", terminal=True),
    ],
    [
        m(
            "An ordinary badge can override a lost tag",
            "permission",
            permission("override_tag", "delegate", "desk_authority"),
            "member_badge sit report_tag override_tag",
            ("override_tag", "guard", "seated and lost"),
        ),
        m(
            "A seated member changes into a desk delegate",
            "wrong_reset",
            edge("sit", "post_delegate == pre_delegate"),
            "member_badge sit",
            ("sit", None, {"set": "delegate", "value": True}),
        ),
    ],
    exception="The desk credential grants an override that the ordinary badge deliberately lacks.",
)
orientation = family(
    "orientation-bursary",
    "An orientation bursary is issued once after signup and a briefing. Correcting the address and replacing a letter can reopen delivery.",
    {
        "joined": False,
        "briefed": False,
        "issued": False,
        "returned": False,
        "corrected": False,
        "copies": (0, 2, 0),
        "reopened": False,
        "closed": False,
    },
    [
        a("signup", "not joined", ("joined", True)),
        a("brief", "joined and not briefed", ("briefed", True)),
        a("grant", "briefed and not issued", ("issued", True), ("reward", 2)),
        a("return_mail", "issued and not returned", ("returned", True)),
        a("correct", "returned and not corrected", ("corrected", True)),
        a("replace", "corrected and copies == 0", ("copies", 1)),
        a("archive", "issued", ("closed", True)),
    ],
    "closed",
    [
        inv(
            "bursary_cap",
            "reward <= 2",
            "Replacement letters do not authorize another bursary.",
        ),
        tr(
            "one_replacement",
            "replace",
            "post_copies == 1",
            "A replacement request releases one new letter.",
        ),
    ],
    [
        t(
            "signup brief grant return_mail correct replace archive",
            terminal=True,
            reward=2,
        ),
        t("signup brief grant archive", terminal=True),
    ],
    [
        m(
            "A reissued letter resets entitlement only after the address workflow",
            "interaction",
            state("reward <= 2", "bursary_cap"),
            "signup brief grant return_mail correct replace grant",
            ("correct", None, {"set": "reopened", "value": True}),
            ("replace", None, {"if": "reopened", "set": "issued", "value": False}),
        ),
        m(
            "Replacement counter skips a copy number",
            "effect_mismatch",
            edge("replace", "post_copies == 1", "one_replacement"),
            "signup brief grant return_mail correct replace",
            ("replace", 0, 2),
        ),
    ],
    exception="An address correction authorizes a replacement letter and leaves the original bursary intact.",
)
refund = family(
    "dues-refund-file",
    "A treasurer needs a returned key and clearance stamp before settling a membership deposit.",
    {
        "key": True,
        "returned": False,
        "receipt": False,
        "cleared": False,
        "settled": False,
    },
    [
        a("return_key", "key", ("key", False), ("returned", True)),
        a("receipt", "returned and not receipt", ("receipt", True)),
        a("clear", "receipt and not cleared", ("cleared", True)),
        a("settle", "cleared", ("settled", True), ("reward", 2)),
    ],
    "settled",
    [
        graph(
            "completion",
            "deadlock",
            "The mandatory refund desk must have a next step until settlement.",
        )
    ],
    [
        t("return_key receipt clear settle", reward=2, terminal=True),
        t("return_key !settle", state={"returned": True}),
    ],
    [
        m(
            "Refund requires possession of a key already surrendered",
            "deadlock",
            graph_target("deadlock", "completion"),
            "return_key receipt clear",
            ("settle", "guard", "cleared and key"),
            tags=("contradiction", "excessive_guard"),
        )
    ],
    exception="Settlement is intentionally unavailable while clearance is outstanding.",
)
FAMILIES = [dues, workshop, delegate, orientation, refund]

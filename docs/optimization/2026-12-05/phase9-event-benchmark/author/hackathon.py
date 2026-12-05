"""Registration, revision, judging, award and recusal editions."""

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

team = family(
    "on-site-team-table",
    "At on-site registration, a student checks in, then may form a team and change its track before registration is locked.",
    {
        "arrived": False,
        "badge": False,
        "team": False,
        "track": (0, 2, 0),
        "locked": False,
        "submitted": False,
    },
    [
        a("arrive", "not arrived", ("arrived", True)),
        a("check_in", "arrived and not badge", ("badge", True)),
        a("form", "badge and not team", ("team", True), ("track", 1)),
        a("change_track", "team and not locked", ("track", 2)),
        a("lock", "team and not locked", ("locked", True)),
        a("submit", "locked", ("submitted", True)),
    ],
    "submitted",
    [
        require(
            "checked_in",
            "form",
            "badge",
            "Use a registered on-site identity at the team table.",
        ),
        tr(
            "lock_track",
            "lock",
            "post_track == pre_track",
            "Registration closure keeps the team's chosen track.",
        ),
    ],
    [
        t(
            "arrive check_in form change_track lock !change_track submit",
            terminal=True,
            state={"track": 2},
        ),
        t("arrive check_in form lock submit", terminal=True),
    ],
    [
        m(
            "Arrival alone authorizes a team credential",
            "prerequisite",
            permission("form", "badge", "checked_in"),
            "arrive form",
            ("form", "guard", "arrived and not team"),
        ),
        m(
            "Locked team can move into another track",
            "permission",
            permission("change_track", "not locked"),
            "arrive check_in form lock change_track",
            ("change_track", "guard", "team"),
        ),
        m(
            "Closing registration overwrites an approved track",
            "wrong_reset",
            edge("lock", "post_track == pre_track", "lock_track"),
            "arrive check_in form change_track lock",
            ("lock", None, {"set": "track", "value": 1}),
        ),
    ],
    source="MLH-guide",
    exception="Teams may change track before the local lock.",
)
revision = family(
    "submission-revision",
    "A project deposits a draft, may replace it once, freezes a version, and sends that edition to the judges.",
    {"version": (0, 3, 0), "sealed": (0, 3, 0), "sent": (0, 3, 0)},
    [
        a("draft", "version == 0", ("version", 1)),
        a("revise", "version == 1 and sealed == 0", ("version", 2)),
        a("freeze", "version > 0 and sealed == 0", ("sealed", "version")),
        a("dispatch", "sealed > 0", ("sent", "sealed")),
    ],
    "sent > 0",
    [
        inv(
            "sent_edition",
            "sent == 0 or sent == sealed",
            "The panel receives exactly the frozen edition.",
        ),
        graph(
            "revised_entry",
            "reachability",
            "A corrected submission can reach the panel.",
            "sent == 2",
        ),
    ],
    [
        t("draft revise freeze dispatch", terminal=True, state={"sent": 2}),
        t("draft freeze !revise dispatch", terminal=True, state={"sent": 1}),
    ],
    [
        m(
            "Shipment silently falls back to first draft",
            "effect_mismatch",
            state("sent == 0 or sent == sealed", "sent_edition", "invariant_0"),
            "draft revise freeze dispatch",
            ("dispatch", 0, 1),
        ),
        m(
            "Revision is gated by a version nobody can produce",
            "unreachable_goal",
            graph_target("unreachable", "revised_entry", expect="sent == 2"),
            "",
            ("revise", "guard", "version == 3 and sealed == 0"),
            tags=("excessive_guard",),
        ),
    ],
    explicit=("sent == 0 or sent == sealed",),
    exception="An unrevised first submission is valid.",
)
jury = family(
    "anonymous-jury",
    "Entry packets are anonymized before review; a recorded panel score must have two readings before publication.",
    {
        "packet": False,
        "anon": False,
        "reviews": (0, 3, 0),
        "score": (0, 4, 0),
        "published": False,
    },
    [
        a("accept_packet", "not packet", ("packet", True)),
        a("mask", "packet and not anon", ("anon", True)),
        a(
            "read",
            "anon and reviews < 2",
            ("reviews", "reviews + 1"),
            ("score", "score + 2"),
        ),
        a("publish", "reviews == 2", ("published", True)),
    ],
    "published",
    [
        inv(
            "quorum",
            "not published or reviews == 2",
            "Release results after both panel readings.",
        ),
        require(
            "blind_review", "read", "anon", "Each reading requires an anonymous packet."
        ),
    ],
    [
        t("accept_packet mask read read publish", terminal=True, state={"score": 4}),
        t("accept_packet !read mask read", state={"reviews": 1}),
    ],
    [
        m(
            "A named packet can be read",
            "permission",
            permission("read", "anon", "blind_review"),
            "accept_packet read",
            ("read", "guard", "packet and reviews < 2"),
        ),
        m(
            "One reading can release results",
            "prerequisite",
            state("not published or reviews == 2", "quorum", "invariant_0"),
            "accept_packet mask read publish",
            ("publish", "guard", "reviews >= 1"),
        ),
    ],
    explicit=("not published or reviews == 2",),
    exception="A second panel reading intentionally generates score units again.",
)
awards = family(
    "award-election",
    "A finalist chooses a travel stipend or equipment voucher; an unclaimed selection can be released and reselected.",
    {
        "finalist": False,
        "award": (0, 2, 0),
        "paid": False,
        "voucher": False,
        "archived": False,
    },
    [
        a("shortlist", "not finalist", ("finalist", True)),
        a("travel", "finalist and award == 0", ("award", 1)),
        a("equipment", "finalist and award == 0", ("award", 2)),
        a("release", "award > 0 and not paid and not voucher", ("award", 0)),
        a("pay", "award == 1 and not paid", ("paid", True), ("reward", 2)),
        a("ship", "award == 2 and not voucher", ("voucher", True)),
        a("archive", "paid or voucher", ("archived", True)),
    ],
    "archived",
    [
        inv(
            "exclusive_award",
            "not (paid and voucher)",
            "Travel payment and equipment delivery are mutually exclusive.",
        ),
        tr(
            "stipend_tariff",
            "pay",
            "post_reward == pre_reward + 2",
            "The fixed travel stipend is two units.",
        ),
    ],
    [
        t("shortlist travel release equipment ship archive", terminal=True),
        t("shortlist travel pay !release archive", terminal=True, reward=2),
    ],
    [
        m(
            "Finishing payment reopens a choice and combines exclusive awards",
            "quota",
            state("not (paid and voucher)", "exclusive_award"),
            "shortlist travel pay release equipment ship",
            ("release", "guard", "award > 0 and not voucher"),
        ),
        m(
            "A travel stipend uses the wrong tariff",
            "wrong_debit",
            edge("pay", "post_reward == pre_reward + 2", "stipend_tariff"),
            "shortlist travel pay",
            ("pay", 1, 1),
        ),
    ],
    exception="Changing an unclaimed award choice is allowed.",
)
recusal = family(
    "panel-recusal",
    "A judge declares a conflict; a clerk reassigns the packet and a replacement may sign an adjudication.",
    {
        "allocated": False,
        "conflict": False,
        "reassigned": False,
        "signed": False,
        "released": False,
    },
    [
        a("allocate", "not allocated", ("allocated", True)),
        a("declare", "allocated and not conflict", ("conflict", True)),
        a("reassign", "conflict and not reassigned", ("reassigned", True)),
        a("sign", "reassigned and not signed", ("signed", True)),
        a("release", "signed", ("released", True)),
    ],
    "released",
    [
        inv(
            "decision_signed",
            "not released or signed",
            "Publishing a recused file requires a signed decision.",
        )
    ],
    [
        t("allocate declare reassign sign release", terminal=True),
        t("allocate declare !sign", state={"conflict": True}),
    ],
    [
        m(
            "A recused file can never obtain a replacement signature",
            "unreachable_goal",
            graph_target("unreachable", "replacement_finish", expect="released"),
            "",
            ("sign", "guard", "reassigned and not conflict"),
            tags=("contradiction",),
        )
    ],
    duties=(
        graph(
            "replacement_finish",
            "reachability",
            "A signature and final release must be attainable after recusal.",
            "released",
        ),
    ),
    exception="The recused judge cannot sign until the reassignment procedure.",
)
FAMILIES = [team, revision, jury, awards, recusal]

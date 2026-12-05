"""Tender, gift transfer, reversal, discount choice and expiry."""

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

tender = family(
    "mixed-tender",
    "A four-unit basket may use up to two promotional units; cash tender covers the remaining balance before dispatch.",
    {
        "basket": False,
        "promo": (0, 3, 0),
        "cash": (0, 5, 0),
        "settled": False,
        "sent": False,
    },
    [
        a("open", "not basket", ("basket", True)),
        a("apply_unit", "basket and not settled and promo < 2", ("promo", "promo + 1")),
        a("tender", "basket and not settled", ("cash", "4 - promo"), ("settled", True)),
        a("send", "settled", ("sent", True)),
    ],
    "sent",
    [
        inv(
            "balanced",
            "not settled or promo + cash == 4",
            "Every settled basket has four units of combined tender.",
        ),
        require("ship_paid", "send", "settled", "Dispatch follows settlement."),
    ],
    [
        t("open apply_unit apply_unit tender send", terminal=True, state={"cash": 2}),
        t("open tender send", terminal=True, state={"cash": 4}),
    ],
    [
        m(
            "Cash charge ignores promotional units",
            "wrong_debit",
            state("not settled or promo + cash == 4", "balanced", "invariant_0"),
            "open apply_unit tender",
            ("tender", 0, 4),
        ),
        m(
            "Third promotional unit exceeds policy maximum",
            "quota",
            state("promo <= 2"),
            "open apply_unit apply_unit apply_unit",
            ("apply_unit", "guard", "basket and not settled and promo < 3"),
        ),
        m(
            "Dispatch omits settlement",
            "prerequisite",
            permission("send", "settled", "ship_paid"),
            "open send",
            ("send", "guard", "basket"),
        ),
    ],
    explicit=("not settled or promo + cash == 4",),
    exception="Cash-only payment or cash plus one or two promotional units are legitimate alternatives.",
)
gift = family(
    "transfer-envelope",
    "A donor moves a voucher into a gift envelope; collection moves it into the recipient's wallet; an uncollected gift may be recalled.",
    {
        "donor": (0, 2, 1),
        "envelope": (0, 2, 0),
        "recipient": (0, 2, 0),
        "spent": (0, 2, 0),
    },
    [
        a(
            "enclose",
            "donor > 0 and envelope == 0",
            ("donor", "donor - 1"),
            ("envelope", "envelope + 1"),
        ),
        a(
            "recall",
            "envelope > 0",
            ("envelope", "envelope - 1"),
            ("donor", "donor + 1"),
        ),
        a(
            "collect",
            "envelope > 0",
            ("envelope", "envelope - 1"),
            ("recipient", "recipient + 1"),
        ),
        a(
            "redeem",
            "recipient > 0",
            ("recipient", "recipient - 1"),
            ("spent", "spent + 1"),
        ),
    ],
    "spent > 0",
    [
        inv(
            "supply",
            "donor + envelope + recipient + spent == 1",
            "Track one voucher through transfer, recall, collection and redemption.",
        ),
        {
            "id": "voucher_transfer",
            "kind": "resource_conservation",
            "fields": ["donor", "envelope", "recipient", "spent"],
            "balance": 0,
            "source": "Transfers must leave voucher supply unchanged across all four ledgers.",
        },
        graph(
            "can_give",
            "reachability",
            "The recipient can receive a voucher.",
            "recipient > 0",
        ),
    ],
    [
        t("enclose recall enclose collect redeem", terminal=True),
        t("enclose collect !recall", state={"recipient": 1}),
    ],
    [
        m(
            "Collection credits the recipient twice",
            "duplicate_resource",
            state(
                "donor + envelope + recipient + spent == 1",
                "supply",
                "invariant_0",
                "voucher_transfer",
            ),
            "enclose collect",
            ("collect", 1, "recipient + 2"),
        ),
        m(
            "Spent voucher still appears in the recipient's wallet",
            "missing_effect",
            state(
                "donor + envelope + recipient + spent == 1",
                "supply",
                "invariant_0",
                "voucher_transfer",
            ),
            "enclose collect redeem",
            ("redeem", 0, "recipient"),
        ),
    ],
    explicit=("donor + envelope + recipient + spent == 1",),
    exception="Recalling and resending an uncollected gift is legitimate.",
)
reversal = family(
    "cashback-reversal",
    "A card purchase vests cashback after shipment. Reversal after vesting returns both the merchandise and its earned points.",
    {
        "ordered": False,
        "sent": False,
        "vested": False,
        "returned": False,
        "receipt": False,
    },
    [
        a("buy", "not ordered", ("ordered", True)),
        a("ship", "ordered and not sent", ("sent", True)),
        a("vest", "sent and not vested", ("vested", True), ("reward", 3)),
        a(
            "return_order",
            "vested and not returned",
            ("returned", True),
            ("reward", -3),
        ),
        a("receipt", "returned", ("receipt", True)),
    ],
    "receipt",
    [
        tr(
            "reverse_points",
            "return_order",
            "post_reward == pre_reward - 3",
            "Reverse exactly the three points of settled cashback.",
        ),
        graph(
            "refund_path",
            "reachability",
            "A shipped order can complete its return.",
            "receipt",
        ),
    ],
    [
        t("buy ship vest return_order receipt", reward=0, terminal=True),
        t("buy ship !return_order vest", reward=3),
    ],
    [
        m(
            "Returning the order cancels only one of three points",
            "wrong_debit",
            edge("return_order", "post_reward == pre_reward - 3", "reverse_points"),
            "buy ship vest return_order",
            ("return_order", 1, -1),
        ),
        m(
            "The return stage can never issue the required receipt",
            "deadlock",
            graph_target("deadlock", "deadlock"),
            "buy ship vest return_order",
            ("receipt", "guard", "returned and not vested"),
            tags=("contradiction",),
        ),
    ],
    exception="A sale creates points and completing a return destroys them.",
)
stack = family(
    "checkout-campaign",
    "Regular and loyalty checkout lanes choose a coupon or member discount; an explicitly eligible loyalty basket may combine the reductions.",
    {
        "basket": False,
        "loyal": False,
        "coupon": False,
        "member_cut": False,
        "paid": False,
    },
    [
        a("regular", "not basket", ("basket", True)),
        a("loyalty", "not basket", ("basket", True), ("loyal", True)),
        a(
            "coupon",
            "basket and not coupon and (not member_cut or loyal)",
            ("coupon", True),
        ),
        a(
            "member_cut",
            "basket and not member_cut and (not coupon or loyal)",
            ("member_cut", True),
        ),
        a("pay", "basket", ("paid", True)),
    ],
    "paid",
    [
        inv(
            "stacking",
            "loyal or not (coupon and member_cut)",
            "Only loyalty baskets may combine the two campaign discounts.",
        ),
        graph(
            "loyal_pair",
            "reachability",
            "An eligible loyalty basket can take both reductions.",
            "loyal and coupon and member_cut",
        ),
    ],
    [
        t(
            "loyalty coupon member_cut pay",
            terminal=True,
            state={"member_cut": True, "coupon": True},
        ),
        t("regular member_cut !coupon pay", terminal=True),
    ],
    [
        m(
            "Stacking restriction checks only the first discount order",
            "missing_guard",
            state("loyal or not (coupon and member_cut)", "stacking", "invariant_0"),
            "regular coupon member_cut",
            ("member_cut", "guard", "basket and not member_cut"),
        ),
        m(
            "Selecting loyalty lane fails to mark its eligibility",
            "unreachable_goal",
            graph_target(
                "unreachable", "loyal_pair", expect="loyal and coupon and member_cut"
            ),
            "",
            ("loyalty", 1, False),
            tags=("missing_effect",),
        ),
    ],
    explicit=("loyal or not (coupon and member_cut)",),
    exception="The same two discounts may be stacked by loyalty accounts.",
)
expiry = family(
    "expiry-exchange",
    "A limited voucher may expire and an operator can issue a replacement after confirming the expired code; exactly one redemption is allowed.",
    {
        "issued": False,
        "expired": False,
        "confirmed": False,
        "replacement": False,
        "reactivated": False,
        "spent": (0, 2, 0),
        "closed": False,
    },
    [
        a("issue", "not issued", ("issued", True)),
        a("expire", "issued and not expired and spent == 0", ("expired", True)),
        a("verify", "expired and not confirmed", ("confirmed", True)),
        a("replace", "confirmed and not replacement", ("replacement", True)),
        a(
            "original_use",
            "issued and not expired and spent == 0",
            ("spent", "spent + 1"),
        ),
        a("new_use", "replacement and spent == 0", ("spent", "spent + 1")),
        a("close", "spent > 0", ("closed", True)),
    ],
    "closed",
    [
        graph(
            "replacement_use",
            "reachability",
            "An approved replacement can be redeemed.",
            "replacement and spent > 0",
        )
    ],
    [
        t("issue expire verify replace new_use close", terminal=True),
        t("issue original_use close", terminal=True),
    ],
    [
        m(
            "A reissued code and expired original settle twice",
            "interaction",
            state("spent <= 1"),
            "issue expire verify replace new_use original_use",
            (
                "original_use",
                "guard",
                "issued and ((not expired and spent == 0) or reactivated)",
            ),
            ("new_use", None, {"set": "reactivated", "value": True}),
        )
    ],
    exception="The original and its authorized replacement each provide a legitimate completion route.",
)
FAMILIES = [tender, gift, reversal, stack, expiry]

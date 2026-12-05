"""Attribution must explain the observed word, with no access to its edit history."""

from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.semantic_v2 import (
    semantic_trace_findings,
)
from test_semantic_v2 import game, req


def inspect(candidate, request, actions):
    return semantic_trace_findings(
        candidate,
        request,
        [BoardMove(actor="first", action=name) for name in actions],
    )[0]


def switches(*names):
    return {k: {"type": "bool", "scope": "shared", "initial": False} for k in names}


def paths(groups):
    return [[loc.path for loc in group] for group in groups]


def test_unconditional_domain_exclusion_points_to_unchanged_writer():
    model = game(
        [
            {
                "id": "issue",
                "effects": [{"set": "x", "value": 1}, {"set": "y", "value": 0}],
            }
        ],
        {
            k: {"type": "int", "min": 0, "max": 3, "initial": 0, "scope": "shared"}
            for k in ("x", "y")
        },
    )
    q = req(
        {
            "id": "quota",
            "kind": "invariant",
            "when": "x > 0",
            "expect": "(x == 1 and y == 2) or (x == 2 and y == 3)",
        }
    )
    w = inspect(model, q, ["issue"])
    assert paths([w.causes]) == [[["actions", 0, "effects", 1, "value"]]]


def test_first_violation_can_precede_final_move_of_transition_word():
    model = game([{"id": "take", "effects": [{"set": "x", "value": "x+1"}]}])
    q = req(
        {"id": "limit", "kind": "transition", "action": "take", "expect": "post_x <= 1"}
    )
    w = inspect(model, q, ["take"] * 3)
    assert w.first_violation_step == 2
    assert w.observed["post_x"] == 3


def test_pre_state_only_assertion_traces_preceding_action():
    model = game(
        [
            {"id": "set_x", "effects": [{"set": "x", "value": 3}]},
            {"id": "report", "effects": [{"set": "x", "value": 0}]},
        ]
    )
    q = req(
        {
            "id": "required",
            "kind": "transition",
            "action": "report",
            "expect": "pre_x == 0",
        }
    )
    w = inspect(model, q, ["set_x", "report"])
    assert paths([w.causes]) == [[["actions", 0, "effects", 0, "value"]]]


def test_implicit_guard_has_no_invented_yaml_coordinate():
    model = game([{"id": "pass_gate", "effects": []}])
    q = req(
        {"id": "forbid", "kind": "permission", "action": "pass_gate", "expect": False}
    )
    w = inspect(model, q, ["pass_gate"])
    for site in w.causes:
        assert tuple(site.path) in model.spans
        assert model.spans[tuple(site.path)] == (site.line, site.column)


def test_related_rules_follow_failed_conjunct_through_atomic_copies():
    model = game(
        [
            {
                "id": "issue",
                "effects": [
                    {"set": "ticket", "value": True},
                    {"set": "paint", "value": True},
                ],
            },
            {"id": "record", "effects": [{"set": "ready", "value": "ticket"}]},
        ],
        switches("ticket", "paint", "ready"),
    )
    q = req({"id": "audit", "kind": "invariant", "expect": "not ready and paint"})
    w = inspect(model, q, ["issue", "record"])
    related = [p.path for p in w.locations]
    assert ["actions", 0, "effects", 0, "value"] in related
    assert ["actions", 0, "effects", 1, "value"] not in related
    assert w.first_violation_step == 0


def test_later_attempt_inherits_value_through_an_unrelated_move():
    model = game(
        [
            {"id": "issue", "effects": [{"set": "x", "value": 3}]},
            {"id": "idle", "effects": []},
        ]
    )
    w = inspect(
        model,
        req(
            {
                "id": "limit",
                "kind": "transition",
                "action": "idle",
                "expect": "post_x == 0",
            }
        ),
        ["issue", "idle"],
    )
    assert ["actions", 0, "effects", 0, "value"] in [s.path for s in w.causes]
    assert ["actions", 1, "effects"] in [s.path for s in w.causes]


def test_only_one_companion_write_can_reverse_the_observed_sum():
    model = game(
        [
            {
                "id": "take",
                "effects": [{"set": "x", "value": 1}, {"set": "y", "value": 3}],
            }
        ],
        {k: {"type": "int", "min": 0, "max": 5, "initial": 0} for k in ("x", "y")},
    )
    for when, expected in [
        (True, [["actions", 0, "effects", 1, "value"]]),
        ("y > 0", [["actions", 0, "effects", i, "value"] for i in (0, 1)]),
    ]:
        w = inspect(
            model,
            req(
                {"id": "stock", "kind": "invariant", "when": when, "expect": "x+y <= 2"}
            ),
            ["take"],
        )
        assert [s.path for s in w.causes] == expected


def test_unfired_effect_would_have_satisfied_applicable_duty():
    model = game(
        [
            {
                "id": "issue",
                "effects": [
                    {"set": "ready", "value": True},
                    {"set": "ticket", "if": "paint", "value": "not ticket"},
                    {"set": "paint", "value": True},
                ],
            }
        ],
        switches("ready", "ticket", "paint"),
    )
    w = inspect(
        model,
        req(
            {"id": "ticketed", "kind": "invariant", "when": "ready", "expect": "ticket"}
        ),
        ["issue"],
    )
    assert [s.path for s in w.causes] == [["actions", 0, "effects", 1, "if"]]


def test_denied_guard_links_state_supplier_without_claiming_edited_writer():
    model = game(
        [
            {
                "id": "issue",
                "effects": [
                    {"set": "lost", "value": True},
                    {"set": "paint", "value": True},
                ],
            },
            {"id": "check", "guard": "not lost", "effects": []},
        ],
        switches("lost", "paint"),
    )
    w = inspect(
        model,
        req({"id": "admit", "kind": "permission", "action": "check", "expect": True}),
        ["issue", "check"],
    )
    assert ["actions", 0, "effects", 0, "value"] in [p.path for p in w.locations]
    assert ["actions", 0, "effects", 1, "value"] not in [p.path for p in w.locations]
    assert [s.path for s in w.causes] == [["actions", 1, "guard"]]


def test_balance_excludes_simultaneous_writes_with_zero_weight():
    model = game(
        [
            {
                "id": "raise",
                "effects": [
                    {"set": "x", "value": 3},
                    {"set": "y", "value": 1},
                    {"add_reward": 2},
                ],
            }
        ],
        {k: {"type": "int", "min": 0, "max": 5, "initial": 0} for k in ("x", "y")},
    )
    q = req(
        {
            "id": "stock",
            "kind": "resource_conservation",
            "fields": ["x", "y", "reward"],
            "weights": {"x": 1, "y": 2, "reward": 0},
            "balance": 2,
        }
    )
    w = inspect(model, q, ["raise"])
    assert [s.path for s in w.causes] == [["actions", 0, "effects", 0, "value"]]


def test_retained_writer_needs_an_admissible_value_and_an_active_contract():
    fields = switches("flag", "marker")
    model = game(
        [
            {
                "id": "stamp",
                "effects": [
                    {"set": "flag", "value": True},
                    {"set": "marker", "value": "marker"},
                ],
            }
        ],
        fields,
    )
    active = req({"id": "paired", "kind": "invariant", "expect": "flag == marker"})
    w = inspect(model, active, ["stamp"])
    assert paths([w.causes]) == [[["actions", 0, "effects", 1, "value"]]]
    conditional = req(
        {
            "id": "paired",
            "kind": "invariant",
            "when": "not marker",
            "expect": "not flag",
        }
    )
    w = inspect(model, conditional, ["stamp"])
    assert paths([w.causes]) == [[["actions", 0, "effects", 0, "value"]]]


def test_repeated_boundary_requires_a_preserved_occurrence_of_the_same_move():
    model = game(
        [
            {
                "id": "advance",
                "guard": "x <= 1",
                "effects": [{"set": "x", "value": "x+1"}],
            }
        ]
    )
    limit = req({"id": "limit", "kind": "invariant", "expect": "x <= 1"})
    w = inspect(model, limit, ["advance", "advance"])
    assert paths([w.causes]) == [[["actions", 0, "guard"]]]
    first = game(
        [{"id": "advance", "guard": "x <= 1", "effects": [{"set": "x", "value": 2}]}]
    )
    w = inspect(first, limit, ["advance"])
    assert paths([w.causes]) == [[["actions", 0, "effects", 0, "value"]]]

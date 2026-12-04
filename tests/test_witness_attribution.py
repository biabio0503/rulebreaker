"""Attribution must explain the observed word, with no access to its edit history."""

from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import (
    replay_semantic_witness,
    semantic_trace_findings,
)
from test_semantic_v2 import game, req


def inspect(candidate, request, actions, reference=None):
    return semantic_trace_findings(
        candidate,
        request,
        [BoardMove(actor="first", action=name) for name in actions],
        reference=reference,
    )[0]


def switches(*names):
    return {k: {"type": "bool", "scope": "shared", "initial": False} for k in names}


def compare(*keys):
    return SemanticRequest(mode="reference", reference_policy={"required": list(keys)})


def paths(groups):
    return [[loc.path for loc in group] for group in groups]


def test_permission_difference_restored_by_prior_writer_only():
    def board(flip):
        return game(
            [
                {
                    "id": "issue",
                    "effects": [
                        {"set": "ticket", "value": flip},
                        {"set": "paint", "value": flip},
                    ],
                },
                {"id": "copy", "effects": [{"set": "ready", "value": "ticket"}]},
                {"id": "pass_gate", "guard": "ready", "effects": []},
            ],
            switches("ticket", "paint", "ready"),
        )

    candidate, reference = board(True), board(False)
    request = compare("permission")
    w = inspect(candidate, request, ["issue", "copy", "pass_gate"], reference)
    path = ["actions", 0, "effects", 0, "value"]
    assert w.kind == "permission" and w.first_violation_step == 3
    assert paths([w.causes]) == paths(w.counterfactual_causes) == [[path]]
    assert list(candidate.spans[tuple(path)]) == [w.causes[0].line, w.causes[0].column]
    assert replay_semantic_witness(candidate, request, w, reference=reference)


def test_compound_and_alternative_minimal_restorations():
    def board(flip, guard):
        return game(
            [
                {
                    "id": "issue",
                    "effects": [
                        {"set": "a", "value": flip},
                        {"set": "b", "value": flip},
                    ],
                },
                {"id": "check", "guard": guard, "effects": []},
            ],
            switches("a", "b"),
        )

    a, b = (["actions", 0, "effects", i, "value"] for i in (0, 1))
    for guard, groups in (("a or b", [[a, b]]), ("a and b", [[a], [b]])):
        w = inspect(
            board(True, guard),
            compare("permission"),
            ["issue", "check"],
            board(False, guard),
        )
        assert paths(w.counterfactual_causes) == groups


def test_rejected_prefix_cannot_prove_an_endpoint_restoration():
    def board(flip):
        return game(
            [
                {"id": "first_move", "effects": [{"set": "flag", "value": flip}]},
                {
                    "id": "second_move",
                    "guard": "flag" if flip else True,
                    "effects": [{"set": "x", "value": flip}],
                },
            ],
            switches("flag", "x"),
        )

    w = next(
        w
        for w in semantic_trace_findings(
            board(True),
            compare("state.x"),
            [BoardMove(actor="first", action=k) for k in ("first_move", "second_move")],
            reference=board(False),
        )
        if w.property_id == "state.x"
    )
    assert paths(w.counterfactual_causes) == [[["actions", 1, "effects", 0, "value"]]]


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
    assert not w.counterfactual_causes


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


def test_absent_guard_is_not_located_at_document_root():
    candidate = game([{"id": "push", "effects": []}])
    reference = game([{"id": "push", "guard": False, "effects": []}])
    w = inspect(candidate, compare("permission"), ["push"], reference)
    assert w.causes[0].path == ["actions", 0]
    assert all(
        loc.line is None
        or (candidate if loc.side == "candidate" else reference).spans[tuple(loc.path)]
        == (loc.line, loc.column)
        for loc in w.locations + w.causes
    )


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
        assert not w.counterfactual_causes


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
    assert not w.counterfactual_causes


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
    assert not w.counterfactual_causes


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
    assert not w.counterfactual_causes

"""Hand-written relationship tables for contract coverage, independent of the scanner."""

from rulebreak.engine import Engine
from rulebreak.graph.contract_coverage import static_coverage
from rulebreak.verify.semantic_checks import Checks
from test_semantic_v2 import game, req

BIT = {"type": "bool", "initial": False, "scope": "shared"}


def inspect(*duties, **kwargs):
    model = game(
        [
            {"id": "unlock", "effects": [{"set": "gate", "value": True}]},
            {
                "id": "arm",
                "guard": "gate",
                "effects": [{"set": "armed", "value": True}],
            },
            {
                "id": "publish",
                "params": {"pick": {"type": "bool", "initial": True}},
                "effects": [{"if": "armed", "set": "result", "value": "pick"}],
            },
            {"id": "rest", "effects": [{"add_reward": 1}]},
        ],
        state={k: dict(BIT) for k in ("gate", "armed", "result", "spare")},
        **kwargs,
    )
    engine = Engine(model)
    return static_coverage(engine, Checks(engine, req(*duties)).checks)


def transition(name, expect, **fields):
    return dict(id=name, kind="transition", action="publish", expect=expect, **fields)


def test_postcondition_dependencies_and_unmentioned_items():
    report = inspect(transition("published", "post_result == pick"))
    row = report.duties["published"]
    assert row.direct_actions == ["publish"]
    assert row.read_variables == row.constraint_variables == ["result"]
    assert row.indirect_actions == ["arm", "unlock"]
    assert row.indirect_variables == ["armed", "gate"]
    assert row.constrained_effects == {"publish": ["result"]}
    assert row.assertion_actions == ["publish"]
    assert report.unobserved_variables == ["armed", "gate", "plays", "reward", "spare"]
    assert report.unreferenced_actions == ["arm", "rest", "unlock"]


def test_before_only_guard_and_prestate_comparison_do_not_check_effects():
    report = inspect(transition("before", "pre_result == pick", when="pre_gate"))
    row = report.duties["before"]
    assert row.read_variables == row.pre_variables == ["gate", "result"]
    assert row.constraint_variables == [] and row.constrained_effects == {}


def test_reflexive_alias_and_redundant_boolean_do_not_check_effects():
    for expr in (
        "post_result == result",
        "result or not post_result",
        "true or result",
    ):
        row = inspect(transition("empty", expr)).duties["empty"]
        assert row.read_variables == ["result"]
        assert row.constraint_variables == [] and row.assertion_actions == []


def test_parameter_shadow_and_literal_field_starting_with_an_instant_prefix():
    model = game(
        [
            {
                "id": "choose",
                "params": {"post_choice": {"type": "bool", "initial": True}},
                "effects": [{"set": "pre_mark", "value": "post_choice"}],
            }
        ],
        state={"pre_mark": BIT},
    )
    engine = Engine(model)
    duties = req(
        {
            "id": "accept",
            "kind": "transition",
            "action": "choose",
            "when": "not pre_pre_mark",
            "expect": "pre_mark == post_choice",
        }
    )
    row = static_coverage(engine, Checks(engine, duties).checks).duties["accept"]
    assert row.read_variables == row.constraint_variables == ["pre_mark"]


def test_history_and_ledger_observations():
    report = inspect(
        {
            "id": "order",
            "kind": "transition",
            "criterion": "action_order",
            "action": "publish",
            "prerequisite_actions": ["arm", "unlock"],
            "reset_action": "rest",
        },
        {
            "id": "total",
            "kind": "resource_conservation",
            "fields": ["reward", "plays"],
            "weights": {"plays": 0},
        },
    )
    assert report.unreferenced_actions == []
    assert report.duties["order"].direct_actions == ["arm", "publish", "rest", "unlock"]
    assert report.duties["order"].assertion_actions == ["publish"]
    assert report.duties["total"].read_variables == ["plays", "reward"]
    assert report.duties["total"].constraint_variables == ["reward"]
    assert report.duties["total"].constrained_effects == {"rest": ["reward"]}


def test_duplicates_conflicts_scope_and_non_conflicts():
    def permission(name, expect, **extra):
        return dict(
            id=name, kind="permission", action="publish", expect=expect, **extra
        )

    report = inspect(
        permission("allow", "result", params={"pick": True}),
        permission("again", "(result)", params={"pick": True}, source="a second note"),
        permission("opposite", "not result", params={"pick": True}),
        permission("other_arg", "not result", params={"pick": False}),
        permission("other_seat", "not result", params={"pick": True}, actor="second"),
    )
    assert report.duplicate_candidates == [("again", "allow")]
    assert ("again", "opposite") in report.conflict_candidates
    assert ("allow", "opposite") in report.conflict_candidates
    assert not any("other_arg" in pair for pair in report.conflict_candidates)


def test_fixed_range_tautology_has_no_independent_variable_constraint():
    row = inspect({"id": "range", "kind": "invariant", "expect": "reward >= 0"}).duties[
        "range"
    ]
    assert row.read_variables == ["reward"]
    assert row.constraint_variables == []


def test_conditional_self_evidence_does_not_expand_a_state_contract():
    report = inspect(
        {"id": "gate", "kind": "invariant", "when": "gate", "expect": "gate and result"}
    )
    assert report.duties["gate"].constraint_variables == ["result"]


def test_necessary_condition_does_not_require_admission():
    def necessary(name, expect):
        return {
            "id": name,
            "kind": "permission",
            "criterion": "precondition",
            "expect": expect,
            "action": "publish",
        }

    report = inspect(necessary("no_gate", True), necessary("blocked", False))
    assert report.conflict_candidates == []
    assert report.duties["no_gate"].assertion_actions == []
    assert report.duties["blocked"].assertion_actions == ["publish"]


def test_disjoint_and_shared_actor_writes():
    model = game(
        [
            {
                "id": "move",
                "actors": ["second"],
                "effects": [
                    {"set": "personal", "value": True},
                    {"set": "common", "value": True},
                ],
            }
        ],
        state={"personal": {**BIT, "scope": "actor"}, "common": BIT},
    )
    engine = Engine(model)
    request = req(
        {
            "id": "scope",
            "kind": "invariant",
            "actor": "first",
            "expect": "personal and common",
        }
    )
    row = static_coverage(engine, Checks(engine, request).checks).duties["scope"]
    assert row.constrained_effects == {"move": ["common"]}


def test_display_graph_limit_does_not_hide_a_writer():
    from rulebreak.graph import build_graph

    actions = [
        {"id": f"op_{i}", "effects": [{"add_reward": 0} for _ in range(40)]}
        for i in range(7)
    ]
    actions.append({"id": "late", "effects": [{"set": "flag", "value": True}]})
    model = game(actions, state={"flag": BIT})
    assert build_graph(model)["truncated"]
    engine = Engine(model)
    request = req({"id": "flagged", "kind": "invariant", "expect": "flag"})
    row = static_coverage(engine, Checks(engine, request).checks).duties["flagged"]
    assert row.indirect_actions == ["late"]
    assert row.constrained_effects == {"late": ["flag"]}

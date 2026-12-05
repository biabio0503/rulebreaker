"""Hand-enumerated checks for B-mode execution accounting on finite games."""

from rulebreak.engine import Engine, Move
from rulebreak.verify.coverage_monitor import observe_duties
from rulebreak.verify.semantic_checks import Checks
from rulebreak.verify.witness_timing import first_violation
from test_semantic_v2 import game, req


def test_permission_counts_only_the_prohibited_side_and_replay_is_private():
    engine = Engine(game([{"id": "admit", "effects": [{"set": "x", "value": 1}]}]))
    duties = [
        {
            "id": "bound",
            "kind": "permission",
            "action": "admit",
            "actor": "first",
            "criterion": "precondition",
            "expect": "x == 1",
        },
    ]
    monitor = Checks(engine, req(*duties))
    monitor.observations = observe_duties(engine, monitor.checks)
    row = monitor.observations["bound"]
    move = Move("first", "admit")
    first = engine.step(engine.initial, move)
    (witness,) = monitor.edge(first, [])
    monitor.edge(engine.step(first.after, move), [])
    monitor.edge(engine.step(engine.initial, Move("second", "admit")), [])
    assert first_violation(witness, monitor, (first,)) == 1
    assert (
        row.opportunities,
        row.antecedent_true,
        row.applications,
        row.checks,
        row.violations,
    ) == (2, 2, 1, 1, 1)
    assert row.checked_actions == {"admit"} and not row.checked_variables


def test_a_response_counts_triggers_separately_from_pending_and_exempt_states():
    engine = Engine(
        game([{"id": name, "effects": []} for name in ("open", "tick", "answer")])
    )
    duty = {
        "id": "due",
        "kind": "response",
        "criterion": "required_action",
        "action": "open",
        "actor": "first",
        "fulfill_action": "answer",
        "when": True,
        "expect": True,
        "within": 2,
    }
    monitor = Checks(engine, req(duty))
    monitor.observations = observe_duties(engine, monitor.checks)
    row = monitor.observations["due"]
    slots = list(monitor.initial_slots)
    monitor.state(engine.initial, slots, None)
    for name in ("open", "tick", "answer", "tick"):
        monitor.state(engine.initial, slots, Move("first", name))
    assert (
        row.opportunities,
        row.antecedent_true,
        row.applications,
        row.checks,
        row.violations,
    ) == (1, 1, 1, 3, 0)
    assert row.executed_actions == {"open", "answer"}
    assert row.checked_actions == {"answer"}


def test_invariant_credits_only_a_fired_shared_or_actor_visible_effect():
    engine = Engine(
        game(
            [{"id": "mark", "effects": [{"set": "x", "value": 1}]}],
            {"x": {"type": "int", "min": 0, "max": 2, "initial": 0}},
        )
    )
    monitor = Checks(
        engine,
        req({"id": "cap", "actor": "first", "kind": "invariant", "expect": "x != 2"}),
    )
    monitor.observations = observe_duties(engine, monitor.checks)
    row = monitor.observations["cap"]
    step = engine.step(engine.initial, Move("second", "mark"))
    monitor.state(step.after, [], step.move, outputs={"x"})
    assert row.checked_variables == {"x"} and not row.checked_actions
    step = engine.step(engine.initial, Move("first", "mark"))
    monitor.state(step.after, [], step.move, outputs={"x"})
    assert row.checked_actions == {"mark"}


def test_nested_short_circuit_and_prohibition_have_different_checked_operands():
    fields = {
        name: {"type": "bool", "scope": "shared", "initial": True}
        for name in ("shown", "hidden", "flag")
    }
    engine = Engine(game([{"id": "test", "effects": []}], fields))
    monitor = Checks(
        engine,
        req(
            {
                "id": "compound",
                "kind": "transition",
                "action": "test",
                "expect": "(shown or hidden) == flag",
            },
            {
                "id": "forbidden",
                "kind": "transition",
                "action": "test",
                "expect": False,
            },
        ),
    )
    monitor.observations = observe_duties(engine, monitor.checks)
    step = engine.step(engine.initial, Move("first", "test"))
    monitor.edge(step, [])
    assert monitor.observations["compound"].checked_variables == {"shown", "flag"}
    denied = monitor.observations["forbidden"]
    assert denied.checked_actions == {"test"} and denied.violations == 1


def test_exempt_trigger_and_each_unfulfilled_dead_end():
    from rulebreak.verify.semantic_v2 import verify_semantic

    engine = game([{"id": "idle", "guard": False, "effects": []}])
    check = req(
        {"id": "pending", "kind": "response", "within": 2, "expect": False},
        {
            "id": "excused",
            "kind": "response",
            "within": 2,
            "expect": False,
            "exempt_when": True,
        },
        {"id": "examined", "kind": "invariant", "expect": "x != 1"},
    )
    result = verify_semantic(engine, check)
    assert result.reason == "pending_without_legal_successor"
    rows = result.contract_coverage.dynamic
    assert rows["pending"].status == "incomplete" and rows["pending"].checks == 2
    assert rows["examined"].status == "exercised"
    assert rows["excused"].status == "vacuous"
    assert (
        rows["excused"].antecedent_true,
        rows["excused"].applications,
        rows["excused"].checks,
    ) == (2, 0, 0)


def test_cancelled_before_the_initial_state_has_no_observations():
    from rulebreak.verify.semantic_v2 import verify_semantic

    model = game([{"id": "play", "effects": []}])
    result = verify_semantic(
        model,
        req({"id": "needed", "kind": "invariant", "expect": True}),
        cancelled=lambda: True,
    )
    row = result.contract_coverage.dynamic["needed"]
    assert result.reason == "cancelled" and row.status == "incomplete"
    assert (row.opportunities, row.antecedent_true, row.applications, row.checks) == (
        0,
        0,
        0,
        0,
    )


def test_graph_counts_are_completed_observations_at_the_right_scope():
    from rulebreak.verify.semantic_v2 import verify_semantic

    # Both actors can take the same self-loop; there is only one physical world.
    model = game([{"id": "stay", "effects": []}])
    query = req(
        {"id": "progress", "kind": "closed_cycle"},
        {"id": "legal", "kind": "deadlock"},
        {"id": "goal", "kind": "reachability", "actor": "first", "expect": "x == 1"},
    )
    result = verify_semantic(model, query)
    rows = result.contract_coverage.dynamic
    assert (
        rows["progress"].applications,
        rows["progress"].checks,
        rows["progress"].violations,
    ) == (1, 1, 1)
    assert (
        rows["legal"].applications,
        rows["legal"].checks,
        rows["legal"].violations,
    ) == (1, 1, 0)
    assert (
        rows["goal"].applications,
        rows["goal"].checks,
        rows["goal"].violations,
    ) == (3, 3, 1)
    assert not rows["goal"].related_state_reached
    query.bounds.depth = 0
    partial = verify_semantic(model, query).contract_coverage.dynamic
    assert partial["progress"].applications == 1 and not partial["progress"].checks
    assert partial["progress"].status == "incomplete" and not partial["goal"].violations

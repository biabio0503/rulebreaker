"""Standalone board mechanics written for verifier acceptance, outside the evaluator."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.semantic_v2 import (
    SemanticRequest,
    replay_semantic_witness,
    verify_semantic,
)


def game(actions, state=None, **extra):
    return compile_model(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "positions",
                "actors": ["first", "second"],
                "state": state
                or {
                    "x": {
                        "type": "int",
                        "min": 0,
                        "max": 18,
                        "initial": 0,
                        "scope": "shared",
                    }
                },
                "reward": {"min": 0, "max": 5, "initial": 0},
                "contribution": {"plays": {"min": 0, "max": 5, "initial": 0}},
                "actions": actions,
                "normal_actions": [],
                **extra,
            },
            sort_keys=False,
        )
    )


def req(*props, **kw):
    return SemanticRequest.model_validate(
        dict(
            mode="intent" if props else "rules",
            **({"properties": list(props)} if props else {}),
            **kw,
        )
    )


def test_multiplayer_resource_accounting_and_compound_witness():
    model = game(
        [{"id": "draw", "effects": [{"set": "hand", "value": "hand+1"}]}],
        {
            "hand": {"type": "int", "initial": 0, "min": 0, "max": 2},
            "bank": {
                "type": "int",
                "scope": "shared",
                "initial": 2,
                "min": 0,
                "max": 2,
            },
        },
    )
    demand = req(
        {"id": "stock", "kind": "resource_conservation", "fields": ["hand", "bank"]},
        {"id": "cap", "kind": "action_limit", "action": "draw", "limit": 1},
    )
    r = verify_semantic(model, demand)
    assert r.status == "CONFIRMED"
    assert {w.property_id for w in r.findings} == {"stock", "cap"}
    for w in r.findings:
        assert replay_semantic_witness(model, demand, w)
        assert w.trace[-1].allowed
    stock = next(w for w in r.findings if w.property_id == "stock")
    assert (stock.expected, stock.actual) == (2, 3)
    assert any(pos.line and pos.path[-1] == "value" for pos in stock.locations)
    assert not replay_semantic_witness(
        model, demand, stock.model_copy(update={"actual": 100})
    )


def test_branching_closed_scc_has_full_certificate_and_escape_invalidates_it():
    actions = [
        {"id": "left", "effects": [{"set": "x", "value": 0}]},
        {"id": "right", "effects": [{"set": "x", "value": 1}]},
    ]
    demand = req({"id": "exit_exists", "kind": "closed_cycle"})
    model = game(actions, terminal="x == 2")
    r = verify_semantic(model, demand)
    assert r.status == "CONFIRMED" and r.witness.certificate.members == 2
    assert r.witness.loop_start is not None and replay_semantic_witness(
        model, demand, r.witness
    )
    assert (
        verify_semantic(
            game(
                [*actions, {"id": "finish", "effects": [{"set": "x", "value": 2}]}],
                terminal="x == 2",
            ),
            demand,
        ).status
        == "PROVEN"
    )
    assert verify_semantic(model, req()).status == "POTENTIAL_RISK"
    demand.bounds.states = 1
    assert verify_semantic(model, demand).status == "INCONCLUSIVE"


def test_deeper_finite_path_and_unreachable_proof_require_closure():
    model = game(
        [{"id": "walk", "guard": "x < 13", "effects": [{"set": "x", "value": "x+1"}]}],
        invariants=["x < 12"],
    )
    r = verify_semantic(model, req())
    assert len(r.witness.moves) == 12 and r.witness.basis == "explicit"
    assert replay_semantic_witness(model, req(), r.witness)
    clean = game(
        [{"id": "walk", "guard": "x < 13", "effects": [{"set": "x", "value": "x+1"}]}]
    )
    goal = {"id": "be_there", "kind": "reachability", "expect": "x == 18"}
    assert (
        verify_semantic(clean, req(goal, bounds={"depth": 8})).status
        == "BOUNDED_NO_FINDING"
    )
    check = req(goal)
    w = verify_semantic(clean, check).witness
    assert w.certificate.members == 14 and replay_semantic_witness(clean, check, w)
    assert (
        verify_semantic(clean, req(goal, bounds={"transitions": 1})).status
        == "INCONCLUSIVE"
    )


def test_permission_reports_denied_attempt_and_actor_ownership():
    model = game(
        [{"id": "take", "actors": ["first"], "effects": []}],
        {
            "owner": {
                "type": "enum",
                "values": ["first", "second"],
                "initial": "second",
                "scope": "shared",
            }
        },
    )
    check = req(
        {
            "id": "owner_may",
            "kind": "permission",
            "action": "take",
            "expect": "owner == active_player",
        }
    )
    w = verify_semantic(model, check).witness
    assert w.actual is True and w.expected is False and w.moves[-1].actor == "first"
    denied = req(
        {
            "id": "owner_may",
            "kind": "permission",
            "action": "take",
            "actor": "second",
            "expect": True,
        }
    )
    w = verify_semantic(model, denied).witness
    assert w.trace[-1].reason == "ACTOR_RESTRICTED" and not w.trace[-1].allowed
    assert replay_semantic_witness(model, denied, w)


def test_temporal_monitor_survives_physical_state_revisit_and_resets_for_its_actor():
    model = game(
        [
            {"id": "signal", "effects": []},
            {"id": "wait", "effects": []},
            {"id": "reset", "effects": []},
        ]
    )
    check = req(
        {
            "id": "owed",
            "kind": "response",
            "action": "signal",
            "expect": "x > 0",
            "within": 19,
            "actor": "first",
        },
        {
            "id": "cap",
            "kind": "action_limit",
            "limit": 1,
            "action": "wait",
            "reset_action": "reset",
            "actor": "first",
        },
    )
    r = verify_semantic(model, check)
    assert len(r.findings) == 2
    assert len(next(w for w in r.findings if w.property_id == "owed").moves) == 20
    assert all(replay_semantic_witness(model, check, w) for w in r.findings)


def test_field_weight_and_source_sink_allowance_are_enforced():
    model = game([{"id": "mint", "effects": [{"set": "x", "value": "x+1"}]}])
    check = req(
        {
            "id": "minting",
            "kind": "resource_growth",
            "fields": ["x"],
            "weights": {"x": 2},
            "balance": 2,
        }
    )
    assert verify_semantic(model, check).status == "PROVEN"
    check.properties[0].balance = 1
    w = verify_semantic(model, check).witness
    assert (w.expected, w.actual) == (1, 2)


def test_timeout_partial_scope_never_earn_proof():
    model = game([{"id": "wait", "effects": []}])
    assert verify_semantic(model, req(), cancelled=lambda: True).reason == "cancelled"
    extra = req(
        {
            "id": "not_exercised",
            "kind": "transition",
            "action": "wait",
            "when": "x > 0",
            "expect": False,
        }
    )
    assert verify_semantic(model, extra).status == "INCONCLUSIVE"


def test_rules_only_reads_explicit_yaml_obligations_and_records_source():
    actions = [{"id": "tick", "effects": []}]
    clean = game(actions)
    assert clean.digest == game(actions, obligations=[]).digest
    c = game(
        actions,
        obligations=[
            {
                "id": "reach_end",
                "kind": "reachability",
                "expect": "x == 1",
                "source": "A finish must be possible.",
            }
        ],
    )
    r = verify_semantic(c, req())
    assert r.status == "CONFIRMED" and r.witness.basis == "explicit"
    assert any(
        v.side == "candidate" and v.path == ["obligations", 0] and v.line
        for v in r.witness.locations
    )
    assert replay_semantic_witness(c, req(), r.witness)


def test_executable_ownership_uses_actor_identity_but_preserves_existing_field_and_parameter():
    from rulebreak.engine import Engine, Move
    from rulebreak.graph import build_graph

    a = [
        {
            "id": "capture",
            "guard": "owner != active_player",
            "effects": [{"set": "owner", "value": "active_player"}],
        }
    ]
    model = game(
        a,
        {
            "owner": {
                "type": "enum",
                "scope": "shared",
                "values": ["first", "second"],
                "initial": "first",
            }
        },
    )
    e = Engine(model)
    assert not e.step(e.initial, Move("first", "capture")).allowed
    step = e.step(e.initial, Move("second", "capture"))
    assert (
        step.allowed and e.snapshot(step.after, "first")["state"]["owner"] == "second"
    )
    assert any(n["id"] == "actor:active_player" for n in build_graph(model)["nodes"])
    s = game(
        [{"id": "tick", "guard": "active_player", "effects": []}],
        {"active_player": {"type": "bool", "initial": True}},
    )
    assert Engine(s).step(Engine(s).initial, Move("second", "tick")).allowed
    p = game(
        [
            {
                "id": "tick",
                "guard": "active_player",
                "params": {"active_player": {"type": "bool", "initial": False}},
                "effects": [],
            }
        ]
    )
    step = Engine(p).step(
        Engine(p).initial, Move("first", "tick", (("active_player", False),))
    )
    assert not step.allowed


def test_failed_transition_cause_excludes_context_and_unrelated_writes():
    model = game(
        [
            {
                "id": "push",
                "guard": "x < 3",
                "effects": [{"set": "x", "value": "x+1"}, {"add_reward": 1}],
            }
        ]
    )
    check = req(
        {
            "id": "double_push",
            "kind": "transition",
            "action": "push",
            "when": "pre_x < 3",
            "expect": "post_x == pre_x + 2",
        }
    )
    w = verify_semantic(model, check).witness
    assert [c.path for c in w.causes] == [["actions", 0, "effects", 0, "value"]]
    assert {tuple(c.path) for c in w.locations} > {tuple(c.path) for c in w.causes}


def test_retained_proof_budget_and_filtered_step_replay(monkeypatch):
    from rulebreak.verify import semantic_v2
    from rulebreak.verify.board_types import BoardMove

    model = game([{"id": "jump", "effects": [{"set": "x", "value": 2}]}])
    check = req(
        {
            "id": "safe",
            "kind": "transition",
            "action": "jump",
            "expect": "post_x == pre_x + 1",
        },
        {"id": "bounded", "kind": "invariant", "expect": "x <= 1"},
    )
    path = [BoardMove(actor="first", action="jump")]
    findings = semantic_v2.semantic_trace_findings(model, check, path)
    assert {w.property_id for w in findings} == {"safe", "bounded"}
    assert [
        w.actor
        for w in semantic_v2.semantic_trace_findings(
            model, check, path, property_id="bounded", actor="second"
        )
    ] == ["second"]
    monkeypatch.setattr(semantic_v2, "MAX_EVIDENCE_CELLS", 10)
    result = verify_semantic(model, check)
    assert result.status == "INCONCLUSIVE" and result.reason == "evidence_size_limit"
    assert not result.findings

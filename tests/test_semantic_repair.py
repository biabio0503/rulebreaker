"""Repair must retain edition-specific behavior and gameplay in the ordinary API."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_types import SemanticRequest
from test_board_repair import exchange


def test_conservation_patches_the_missing_credit_without_disabling_trade():
    raw = exchange()
    del raw["invariants"]
    base = compile_model(yaml.safe_dump(raw))
    req = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "stock",
                    "kind": "resource_conservation",
                    "fields": ["left", "right"],
                }
            ],
        }
    )
    answer = repair_semantic(base, req)
    assert answer.status == "NEEDS_PROTECTION_EVIDENCE"
    best = answer.candidates[0]
    assert len(best.edits) == 1
    engine = Engine(compile_model(best.source))
    word = [Move("p", "take"), Move("p", "give"), *[Move("p", "take")] * 4]
    result = engine.replay(word)
    assert all(step.allowed for step in result.steps)
    assert engine.terminal(result.final, "p")
    assert best.protected_steps > 0
    assert best.original_steps == 0
    assert best.verification == "NEEDS_PROTECTION_EVIDENCE"


def test_reference_exception_survives_a_separate_required_fix():
    clean = exchange()
    clean["actions"][0]["effects"].append({"set": "right", "value": "right + 1"})
    clean["state"]["marker"] = {"type": "bool", "initial": False}
    ref = compile_model(yaml.safe_dump(clean))
    clean["actions"][0]["effects"][1]["value"] = "right + 2"
    clean["state"]["marker"]["initial"] = True
    base = compile_model(yaml.safe_dump(clean))
    req = SemanticRequest.model_validate(
        {
            "mode": "reference",
            "reference_policy": {"required": ["*"], "allowed": ["state.marker"]},
        }
    )
    answer = repair_semantic(base, req, reference=ref)
    assert answer.candidates
    for proposal in answer.candidates:
        fixed = compile_model(proposal.source)
        assert fixed.model.state["marker"].initial is True
        assert len(proposal.edits) == 1


def test_uncertain_or_depth_limited_checks_cannot_certify_a_repair():
    base = compile_model(yaml.safe_dump(exchange()))
    inferred = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "stock",
                    "kind": "resource_conservation",
                    "fields": ["left", "right"],
                    "basis": "inferred",
                }
            ],
        }
    )
    assert not repair_semantic(base, inferred).candidates
    shallow = SemanticRequest.model_validate(
        {
            "mode": "rules",
            "bounds": {"depth": 1},
        }
    )
    assert not repair_semantic(base, shallow).candidates


def test_dynamic_ownership_and_event_reward_are_repaired_from_gamewide_intent():
    raw = exchange()
    raw.update(actors=["blue", "red"], invariants=[], terminal=False)
    raw["state"] = {
        "holder": {
            "type": "enum",
            "values": ["red", "blue"],
            "initial": "blue",
            "scope": "shared",
        },
    }
    raw["reward"]["max"] = 3
    raw["actions"] = [
        {"id": "claim", "effects": [{"set": "holder", "value": "active_player"}]},
        {"id": "collect", "guard": "reward < 3", "effects": [{"add_reward": 2}]},
    ]
    raw["normal_actions"] = ["claim", "collect"]
    model = compile_model(yaml.safe_dump(raw))
    request = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "owner",
                    "kind": "permission",
                    "action": "collect",
                    "expect": "active_player == holder and pre_reward < 3",
                },
                {
                    "id": "award",
                    "kind": "transition",
                    "action": "collect",
                    "expect": "post_reward == pre_reward + 1",
                },
            ],
        }
    )
    result = repair_semantic(model, request)
    assert result.candidates
    patch = result.candidates[0]
    assert len(patch.edits) == 2
    e = Engine(compile_model(patch.source))
    trace = e.replay(
        [
            Move("red", "collect"),
            Move("blue", "collect"),
            Move("red", "claim"),
            Move("red", "collect"),
        ]
    )
    assert [s.allowed for s in trace.steps] == [False, True, True, True]
    assert e.snapshot(trace.final, "red")["reward"] == 1


def test_explicit_transfer_obligation_can_generate_repairs_without_external_intent():
    raw = exchange()
    raw.pop("invariants")
    raw["obligations"] = [
        {"id": "balance", "kind": "resource_conservation", "fields": ["left", "right"]}
    ]
    model = compile_model(yaml.safe_dump(raw))
    result = repair_semantic(model, SemanticRequest(mode="rules"))
    assert result.candidates
    assert (
        model.model.obligations
        == compile_model(result.candidates[0].source).model.obligations
    )


def test_restore_quota_with_memory_local_to_each_actor_and_reset():
    raw = exchange()
    raw.update(actors=["p", "q"], terminal=False, invariants=[])
    raw["state"] = {"mark": {"type": "bool", "initial": False}}
    raw["actions"] = [
        {"id": "stamp", "effects": [{"set": "mark", "value": "not mark"}]},
        {"id": "renew", "effects": []},
    ]
    raw["normal_actions"] = ["stamp", "renew"]
    model = compile_model(yaml.safe_dump(raw))
    req = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "turn_quota",
                    "kind": "action_limit",
                    "action": "stamp",
                    "limit": 1,
                    "reset_action": "renew",
                }
            ],
        }
    )
    result = repair_semantic(model, req)
    assert result.candidates
    proposal = result.candidates[0]
    engine = Engine(compile_model(proposal.source))
    steps = engine.replay(
        [
            Move("p", "stamp"),
            Move("p", "stamp"),
            Move("q", "stamp"),
            Move("q", "renew"),
            Move("p", "stamp"),
            Move("q", "stamp"),
            Move("p", "renew"),
            Move("p", "stamp"),
        ]
    ).steps
    assert [s.allowed for s in steps] == [
        True,
        False,
        True,
        True,
        False,
        True,
        True,
        True,
    ]
    assert proposal.verification == "PROVEN" and proposal.original_steps > 0


def test_conditional_weighted_exchange_obeys_the_declared_per_move_supply():
    # Exchanging one token should mint three coins plus a one-coin promotion.
    # A player's alternative action within the same rule must still work.
    raw = exchange()
    raw.pop("invariants")
    raw["terminal"] = False
    raw["state"] = {
        "token": {"type": "int", "min": 0, "max": 2, "initial": 2},
        "coin": {"type": "int", "min": 0, "max": 8, "initial": 0},
        "receipt": {"type": "bool", "initial": False},
    }
    raw["actions"] = [
        {
            "id": "change",
            "params": {"spend": {"type": "bool", "initial": False}},
            "guard": "not spend or token > 0",
            "effects": [
                {"set": "token", "value": "token - 1", "if": "spend"},
                {"set": "receipt", "value": "not receipt"},
            ],
        }
    ]
    raw["normal_actions"] = ["change"]
    raw["obligations"] = [
        {
            "id": "exchange_rate",
            "kind": "resource_conservation",
            "action": "change",
            "when": "spend",
            "fields": ["token", "coin"],
            "weights": {"token": 3},
            "balance": 1,
        }
    ]
    result = repair_semantic(
        compile_model(yaml.safe_dump(raw)), SemanticRequest(mode="rules")
    )
    assert (
        result.status == "CANDIDATES" and result.candidates[0].verification == "PROVEN"
    )
    engine = Engine(compile_model(result.candidates[0].source))
    word = [
        Move("p", "change", (("spend", value),)) for value in [True, False, True, True]
    ]
    steps = engine.replay(word).steps
    assert [s.allowed for s in steps] == [True, True, True, False]
    assert [engine.snapshot(s.after, "p")["state"]["coin"] for s in steps] == [
        4,
        4,
        8,
        8,
    ]
    assert [engine.snapshot(s.after, "p")["state"]["token"] for s in steps] == [
        1,
        1,
        0,
        0,
    ]


def test_normative_permission_and_exact_outcomes_can_protect_a_restored_choice():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "choose",
                "guard": "x == 0",
                "params": {"amount": {"type": "int", "min": 1, "max": 2, "initial": 1}},
                "effects": [{"set": "x", "value": "amount + 1"}],
            }
        ],
        actors=["p"],
        terminal="x > 0",
    )
    permission = {
        "id": "available",
        "kind": "permission",
        "action": "choose",
        "expect": "pre_x == 0",
    }
    effect = {
        "id": "selected",
        "kind": "transition",
        "action": "choose",
        "expect": "post_x == amount",
    }
    repair = repair_semantic(model, req(permission, effect))
    assert repair.status == "CANDIDATES"
    candidate = repair.candidates[0]
    assert candidate.verification == "PROVEN" and candidate.original_steps == 0
    assert candidate.contract_steps == 2
    e = Engine(compile_model(candidate.source))
    for amount in (1, 2):
        step = e.step(e.initial, Move("p", "choose", (("amount", amount),)))
        assert step.allowed and e.snapshot(step.after, "p")["state"]["x"] == amount
        assert e.terminal(step.after, "p")
    partial = repair_semantic(model, req(effect))
    assert not any(p.verification == "PROVEN" for p in partial.candidates)


def test_reference_can_restore_the_winner_while_preserving_an_edition_marker():
    from copy import deepcopy

    from test_game_setup_outcomes import build, race

    reference = race()
    reference["state"]["marker"] = {"type": "bool", "initial": False}
    candidate = deepcopy(reference)
    candidate["state"]["marker"]["initial"] = True
    candidate["outcomes"][0]["result"] = "loss"
    req = SemanticRequest.model_validate(
        {
            "mode": "reference",
            "reference_policy": {"required": ["*"], "allowed": ["state.marker"]},
        }
    )
    result = repair_semantic(build(candidate), req, reference=build(reference))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert [edit.path for edit in patch.edits] == [("outcomes", 0, "result")]
    e = Engine(compile_model(patch.source))
    after = e.step(e.initial, Move("south", "advance")).after
    assert e.outcome(after, "south") == "win" and e.outcome(after, "north") == "loss"
    assert e.snapshot(after, "south")["state"]["marker"] is True


def test_reference_can_restore_asymmetric_start_and_preserve_sibling_override():
    from copy import deepcopy

    from test_game_setup_outcomes import build, race

    reference = race()
    candidate = deepcopy(reference)
    candidate["setup"]["south"]["reward"] = 4
    candidate["setup"]["south"]["contribution"]["work"] = 2
    req = SemanticRequest.model_validate(
        {
            "mode": "reference",
            "reference_policy": {"required": ["*"], "allowed": ["contribution.work"]},
        }
    )
    result = repair_semantic(build(candidate), req, reference=build(reference))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert [e.path for e in patch.edits] == [("setup", "south", "reward")]
    e = Engine(compile_model(patch.source))
    assert e.snapshot(e.initial, "south")["reward"] == 2
    assert e.snapshot(e.initial, "south")["contribution"]["work"] == 2
    assert e.snapshot(e.initial, "north")["reward"] == 0


def test_affirmed_permission_rechecks_original_choice_effects_with_only_admission_changed():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "take",
                "guard": False,
                "params": {"size": {"type": "int", "min": 1, "max": 2, "initial": 1}},
                "effects": [{"set": "x", "value": "size"}, {"add_reward": "size"}],
            }
        ],
        actors=["first"],
        terminal="x > 0",
    )
    q = req(
        {
            "id": "playable",
            "kind": "permission",
            "action": "take",
            "expect": "pre_x == 0",
        }
    )
    report = repair_semantic(model, q)
    assert report.status == "CANDIDATES" and len(report.candidates) == 1
    patch = report.candidates[0]
    assert patch.original_steps == 0 and patch.counterfactual_steps == 2
    engine = Engine(compile_model(patch.source))
    for n in (1, 2):
        move = Move("first", "take", (("size", n),))
        start = engine.step(engine.initial, move)
        assert start.allowed and engine.snapshot(start.after, "first")["state"] == {
            "x": n
        }
        assert start.after.rewards == (n,)
        assert engine.step(start.after, move).reason == "TERMINAL"


def test_counterfactual_admission_cannot_bypass_terminal_domains_or_change_payout():
    from rulebreak.patch.semantic_preservation import check_preservation
    from test_semantic_v2 import game, req

    def build(guard, reward):
        return Engine(
            game(
                [
                    {
                        "id": "claim",
                        "guard": guard,
                        "params": {
                            "n": {"type": "int", "min": 1, "max": 2, "initial": 1}
                        },
                        "effects": [{"set": "x", "value": "n"}, {"add_reward": reward}],
                    }
                ],
                terminal="x > 0",
            )
        )

    base = build(False, 1)
    for actor, amount, reason in [
        ("outsider", 1, "UNKNOWN_ACTOR"),
        ("first", 3, "PARAMETER"),
    ]:
        attempt = Move(actor, "claim", (("n", amount),))
        assert base.step_assuming_permission(base.initial, attempt).reason == reason
    move = Move("first", "claim", (("n", 2),))
    admitted = base.step_assuming_permission(base.initial, move)
    assert admitted.allowed
    assert base.step_assuming_permission(admitted.after, move).reason == "TERMINAL"
    overflow = build(False, 6)
    assert (
        overflow.step_assuming_permission(overflow.initial, move).reason
        == "OUT_OF_RANGE"
    )
    q = req(
        {
            "id": "available",
            "kind": "permission",
            "action": "claim",
            "expect": "pre_x == 0",
        }
    )
    collateral = check_preservation(base, build(True, 2), q, lambda: False)
    assert collateral is None or (
        not collateral.counterfactual_steps and not collateral.contract_steps
    )


def test_repair_splits_a_conditional_debit_from_a_free_choice_without_erasing_it():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "draw",
                "params": {"paid": {"type": "bool", "initial": True}},
                "guard": "x < 2",
                "effects": [{"set": "x", "value": "x + 1"}, {"add_reward": 1}],
            }
        ],
        actors=["first"],
    )
    # The same action includes both a free issue and a paid issue. When the
    # free issue is chosen its reward must remain unchanged.
    request = req(
        {
            "id": "free",
            "kind": "transition",
            "action": "draw",
            "when": "not paid",
            "expect": "post_reward == pre_reward",
        }
    )
    result = repair_semantic(model, request)
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert [e.path for e in patch.edits] == [("actions", 0, "effects", 1, "if")]
    e = Engine(compile_model(patch.source))
    for paid, expected in ((True, 1), (False, 0)):
        after = e.step(e.initial, Move("first", "draw", (("paid", paid),)))
        assert after.allowed and after.after.rewards == (expected,)


def test_repair_can_restore_a_missing_conditional_setter_with_a_bare_postfield():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "ship",
                "params": {"express": {"type": "bool", "initial": True}},
                "effects": [
                    {"set": "x", "if": False, "value": "x + 1"},
                    {"add_reward": 1},
                ],
            }
        ],
        actors=["first"],
    )
    request = req(
        {
            "id": "ship_fast",
            "kind": "transition",
            "action": "ship",
            "when": "express",
            "expect": "x == pre_x + 1",
        }
    )
    result = repair_semantic(model, request)
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert [e.path for e in patch.edits] == [("actions", 0, "effects", 0, "if")]
    e = Engine(compile_model(patch.source))
    for express, expected in ((True, 1), (False, 0)):
        s = e.step(e.initial, Move("first", "ship", (("express", express),)))
        assert s.allowed and e.snapshot(s.after, "first")["state"]["x"] == expected


def test_truth_valued_transition_contracts_restore_flags_including_negation():
    from test_semantic_v2 import game, req

    for initial, expected in ((False, True), (True, False)):
        model = game(
            [
                {
                    "id": "submit",
                    "guard": "plays == 0",
                    "effects": [{"add_contribution": "plays", "value": 1}],
                }
            ],
            {"open": {"type": "bool", "initial": initial}},
            actors=["first"],
            terminal="plays == 1",
        )
        q = req(
            {
                "id": "legal",
                "kind": "permission",
                "action": "submit",
                "expect": "pre_plays == 0",
            },
            {
                "id": "flag",
                "kind": "transition",
                "action": "submit",
                "expect": "post_open" if expected else "not post_open",
            },
        )
        result = repair_semantic(model, q)
        assert result.status == "CANDIDATES"
        patch = result.candidates[0]
        assert patch.contract_steps == 1 and len(patch.edits) == 1
        fixed = Engine(compile_model(patch.source))
        s = fixed.step(fixed.initial, Move("first", "submit"))
        assert (
            s.allowed and fixed.snapshot(s.after, "first")["state"]["open"] is expected
        )


def test_strict_order_obligation_synthesizes_a_small_integer_boundary():
    from test_semantic_v2 import game, req

    model = game(
        [{"id": "advance", "guard": "x == 0", "effects": [{"set": "x", "value": 1}]}],
        {"x": {"type": "int", "min": 0, "max": 2, "initial": 0}},
        actors=["first"],
        terminal="x > 0",
    )
    q = req(
        {
            "id": "turn",
            "kind": "permission",
            "action": "advance",
            "expect": "pre_x == 0",
        },
        {
            "id": "beyond",
            "kind": "transition",
            "action": "advance",
            "expect": "post_x > 1",
        },
    )
    result = repair_semantic(model, q)
    assert result.status == "CANDIDATES" and result.candidates[0].contract_steps == 1
    fixed = Engine(compile_model(result.candidates[0].source))
    assert (
        fixed.snapshot(
            fixed.step(fixed.initial, Move("first", "advance")).after, "first"
        )["state"]["x"]
        == 2
    )


def test_rules_alone_can_restore_a_missing_conditional_field_without_disabling_an_action():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "file",
                "params": {"close": {"type": "bool", "initial": False}},
                "effects": [
                    {"set": "closed", "value": "close"},
                    {"set": "turn", "value": "not turn"},
                ],
            }
        ],
        {
            "closed": {"type": "bool", "initial": False},
            "signed": {"type": "bool", "initial": False},
            "turn": {"type": "bool", "initial": False},
        },
        actors=["first"],
        terminal="closed",
        invariants=["not closed or signed"],
    )
    result = repair_semantic(model, req())
    assert result.status == "CANDIDATES"
    engine = Engine(compile_model(result.candidates[0].source))
    steps = engine.replay(
        [Move("first", "file", (("close", close),)) for close in [False, True]]
    ).steps
    assert all(s.allowed for s in steps)
    assert [engine.snapshot(s.after, "first")["state"] for s in steps] == [
        {"closed": False, "signed": False, "turn": True},
        {"closed": True, "signed": True, "turn": False},
    ]


def test_unique_invariant_correction_preserves_declared_normal_choices_with_distinct_targets():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "pick",
                "params": {"slot": {"type": "int", "min": 1, "max": 2, "initial": 1}},
                "guard": "x == 0",
                "effects": [{"set": "x", "value": "slot"}],
            }
        ],
        {
            "x": {"type": "int", "min": 0, "max": 2, "initial": 0},
            "recorded": {"type": "bool", "initial": False},
        },
        actors=["first"],
        normal_actions=["pick"],
        terminal="x > 0",
        obligations=[
            {"id": "record", "kind": "invariant", "when": "x > 0", "expect": "recorded"}
        ],
    )
    report = repair_semantic(model, req())
    assert report.status == "CANDIDATES"
    patch = report.candidates[0]
    assert patch.original_steps == 0 and patch.contract_steps == 2
    engine = Engine(compile_model(patch.source))
    for slot in [1, 2]:
        step = engine.step(engine.initial, Move("first", "pick", (("slot", slot),)))
        assert step.allowed and engine.snapshot(step.after, "first")["state"] == {
            "x": slot,
            "recorded": True,
        }


def test_rules_only_repairs_a_missing_weighted_reward_for_each_players_ledger():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "claim",
                "params": {"units": {"type": "int", "min": 0, "max": 2, "initial": 0}},
                "guard": "plays + units <= 3",
                "effects": [
                    {"add_contribution": "plays", "value": "units"},
                    {"set": "receipt", "value": "not receipt"},
                ],
            }
        ],
        {"receipt": {"type": "bool", "initial": False}},
        reward={"min": 0, "max": 9, "initial": 0},
        contribution={"plays": {"min": 0, "max": 3, "initial": 0}},
        normal_actions=["claim"],
        obligations=[
            {
                "id": "settlement",
                "kind": "resource_conservation",
                "fields": ["reward", "plays"],
                "weights": {"plays": -3},
            }
        ],
    )
    result = repair_semantic(model, req())
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert len(patch.edits) == 1 and patch.edits[0].after.get("add_reward")
    e = Engine(compile_model(patch.source))
    choices = [("first", 0), ("second", 2), ("first", 1), ("second", 2), ("first", 2)]
    steps = e.replay([Move(a, "claim", (("units", n),)) for a, n in choices]).steps
    assert [s.allowed for s in steps] == [True, True, True, False, True]
    assert e.snapshot(steps[-1].after, "first")["reward"] == 9
    assert e.snapshot(steps[-1].after, "second")["reward"] == 6


def test_weighted_ledger_repair_accounts_for_other_writers_and_protects_free_branch():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "settle",
                "params": {"bonus": {"type": "bool", "initial": False}},
                "effects": [
                    {"add_reward": 2},
                    {"add_reward": 1, "if": "bonus"},
                    {"add_contribution": "plays", "value": 1},
                    {"add_contribution": "plays", "value": 1, "if": "bonus"},
                    {"set": "done", "value": True},
                ],
            }
        ],
        {"done": {"type": "bool", "initial": False}},
        actors=["first"],
        terminal="done",
        normal_actions=["settle"],
        obligations=[
            {
                "id": "units",
                "kind": "resource_conservation",
                "fields": ["reward", "plays"],
                "weights": {"plays": -2},
            }
        ],
    )
    result = repair_semantic(model, req())
    assert result.status == "CANDIDATES"
    for candidate in result.candidates:
        e = Engine(compile_model(candidate.source))
        for bonus in (False, True):
            move = Move("first", "settle", (("bonus", bonus),))
            step = e.step(e.initial, move)
            view = e.snapshot(step.after, "first")
            assert step.allowed and e.terminal(step.after, "first")
            assert view["reward"] == (4 if bonus else 2)
            assert view["contribution"]["plays"] == (2 if bonus else 1)


def test_weighted_ledger_does_not_round_a_fractional_obligation_or_drop_payment():
    from test_semantic_v2 import game, req

    model = game(
        [{"id": "pay", "effects": [{"add_reward": 1}]}],
        actors=["first"],
        normal_actions=["pay"],
        obligations=[
            {
                "id": "units",
                "kind": "resource_conservation",
                "fields": ["reward", "plays"],
                "weights": {"plays": -2},
            }
        ],
    )
    assert repair_semantic(model, req()).status == "NO_VERIFIED_CANDIDATE"


def test_weighted_ledger_can_restore_a_missing_contribution_in_one_branch():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "cash",
                "params": {"paid": {"type": "bool", "initial": False}},
                "effects": [
                    {"set": "done", "value": True},
                    {"add_reward": 4, "if": "paid"},
                ],
            }
        ],
        {"done": {"type": "bool", "initial": False}},
        terminal="done",
        normal_actions=["cash"],
        obligations=[
            {
                "id": "settlement",
                "kind": "resource_conservation",
                "fields": ["reward", "plays"],
                "weights": {"plays": -2},
            }
        ],
    )
    result = repair_semantic(model, req())
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert patch.edits[0].after["add_contribution"] == "plays"
    engine = Engine(compile_model(patch.source))
    for paid in (False, True):
        move = Move("second", "cash", (("paid", paid),))
        step = engine.step(engine.initial, move)
        view = engine.snapshot(step.after, "second")
        assert step.allowed and view["reward"] == (4 if paid else 0)
        assert view["contribution"]["plays"] == (2 if paid else 0)
        assert engine.snapshot(step.after, "first")["contribution"]["plays"] == 0


def test_rule_only_repair_preserves_the_declared_manifest_relation_across_setup_values():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "file",
                "params": {"submit": {"type": "bool", "initial": False}},
                "effects": [
                    {"set": "closed", "value": "submit"},
                    {"set": "turn", "value": "not turn"},
                ],
            }
        ],
        {
            "manifest": {"type": "int", "min": 0, "max": 6, "initial": 0},
            "quantity": {"type": "int", "min": 1, "max": 3, "initial": 1},
            "closed": {"type": "bool", "initial": False},
            "turn": {"type": "bool", "initial": False},
        },
        actors=["first"],
        terminal="closed",
        normal_actions=["file"],
        obligations=[
            {
                "id": "ledger",
                "kind": "invariant",
                "when": "closed",
                "expect": "manifest == quantity + quantity",
            },
            {
                "id": "order",
                "kind": "transition",
                "action": "file",
                "expect": "post_quantity == pre_quantity",
            },
        ],
    )
    result = repair_semantic(model, req())
    assert result.status == "CANDIDATES"
    corrected = yaml.safe_load(result.candidates[0].source)
    for quantity in (1, 2, 3):
        corrected["state"]["quantity"]["initial"] = quantity
        engine = Engine(compile_model(yaml.safe_dump(corrected)))
        for submit in (False, True):
            step = engine.step(
                engine.initial, Move("first", "file", (("submit", submit),))
            )
            view = engine.snapshot(step.after, "first")["state"]
            assert step.allowed and view["quantity"] == quantity
            assert view["manifest"] == (2 * quantity if submit else 0)


def test_symbolic_repair_uses_simultaneous_postvalues_outside_the_scalar_enumeration_limit():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "file",
                "params": {
                    "lots": {"type": "int", "min": 1, "max": 3, "initial": 1},
                    "submit": {"type": "bool", "initial": False},
                },
                "effects": [
                    {"set": "closed", "value": "submit"},
                    {"set": "quantity", "value": "lots"},
                    {"set": "manifest", "value": 1, "if": "submit"},
                ],
            }
        ],
        {
            "manifest": {"type": "int", "min": 0, "max": 600, "initial": 0},
            "quantity": {"type": "int", "min": 0, "max": 3, "initial": 0},
            "closed": {"type": "bool", "initial": False},
        },
        actors=["first"],
        terminal="closed",
        normal_actions=["file"],
        obligations=[
            {
                "id": "order",
                "kind": "invariant",
                "when": "closed",
                "expect": "manifest == quantity + quantity",
            }
        ],
    )
    result = repair_semantic(model, req())
    assert result.status == "CANDIDATES" and len(result.candidates[0].edits) == 1
    engine = Engine(compile_model(result.candidates[0].source))
    for lots in (1, 2, 3):
        for submit in (False, True):
            move = Move("first", "file", (("lots", lots), ("submit", submit)))
            step = engine.step(engine.initial, move)
            view = engine.snapshot(step.after, "first")["state"]
            assert step.allowed and view["quantity"] == lots
            assert view["manifest"] == (2 * lots if submit else 0)

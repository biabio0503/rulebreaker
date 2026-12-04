"""Independent checks on repair projections, original-play evidence and bounded progress."""

import pytest
from rulebreak.engine import Engine
from rulebreak.patch.semantic_preservation import check_preservation
from rulebreak.verify.semantic_v2 import SemanticRequest
from test_semantic_v2 import game, req


def moving(
    value=1, *, marker=False, add_marker=False, guard="x == 0", terminal="x == 2"
):
    actions = [
        {"id": "enter", "guard": guard, "effects": [{"set": "x", "value": value}]},
        {"id": "finish", "guard": "x == 1", "effects": [{"set": "x", "value": 2}]},
    ]
    if add_marker:
        actions[0]["effects"].append({"set": "marker", "value": True})
    return Engine(
        game(
            actions,
            {
                "x": {
                    "type": "int",
                    "scope": "shared",
                    "initial": 0,
                    "min": 0,
                    "max": 3,
                },
                "marker": {"type": "bool", "scope": "shared", "initial": marker},
            },
            terminal=terminal,
        )
    )


def edition(required, allowed=()):
    return SemanticRequest.model_validate(
        {
            "mode": "reference",
            "reference_policy": {"required": required, "allowed": list(allowed)},
        }
    )


def test_permitted_edition_fields_are_preserved_before_and_after_repair():
    base = moving()
    policy = edition(["*"], ["state.marker"])
    assert check_preservation(base, base, policy, lambda: False).original_actions == {
        "enter",
        "finish",
    }
    assert check_preservation(base, moving(marker=True), policy, lambda: False) is None
    assert (
        check_preservation(base, moving(add_marker=True), policy, lambda: False) is None
    )
    assert (
        check_preservation(
            base, moving(guard=False), edition(["*"], ["permission"]), lambda: False
        )
        is None
    )


def test_independent_permission_floor_and_progress_to_a_finish_are_required():
    base = moving()
    check = req({"id": "unchanged", "kind": "invariant", "expect": "x <= 3"})
    assert check_preservation(base, moving(guard=False), check, lambda: False) is None
    # x=3 is a reachable nonterminal non-progress state under both engines.
    trap = moving(value=3)
    assert check_preservation(trap, trap, check, lambda: False) is None
    assert check_preservation(base, base, check, lambda: False).original_steps > 0


@pytest.mark.parametrize("limit", [{"states": 1}, {"depth": 0}, {"transitions": 1}])
def test_exhausted_protection_monitor_cannot_generate_a_success_certificate(limit):
    m = moving()
    check = req({"id": "p", "kind": "deadlock"}, bounds=limit)
    with pytest.raises(TimeoutError):
        check_preservation(m, m, check, lambda: False)
    with pytest.raises(TimeoutError):
        check_preservation(m, m, req(), lambda: True)


def test_distinct_original_targets_cannot_be_repaired_into_the_same_choice():
    def model(formula):
        return Engine(
            game(
                [
                    {
                        "id": "choose",
                        "guard": "x == 0",
                        "params": {
                            "slot": {"type": "int", "min": 1, "max": 2, "initial": 1}
                        },
                        "effects": [{"set": "x", "value": formula}],
                    }
                ]
            )
        )

    assert (
        check_preservation(model("slot"), model(1), edition(["*"]), lambda: False)
        is None
    )


def test_synthetic_state_correction_has_separate_original_play_evidence():
    base = moving()
    fixed = moving(marker=True)
    out = check_preservation(base, fixed, edition(["*"]), lambda: False)
    assert (
        out
        and out.steps > 0
        and out.progress > 0
        and out.original_steps == 0
        and not out.original_actions
    )


def test_partial_or_circular_outcome_evidence_cannot_certify_an_unrelated_edit():
    # The corrected first move changes both x and a marker. The designer only
    # specified x. Repeating the observed post value in an equation adds no oracle.
    original = moving(value=3, terminal="x >= 1")
    fixed = moving(value=1, add_marker=True, terminal="x >= 1")
    allowed = {
        "id": "legal",
        "action": "enter",
        "kind": "permission",
        "expect": "pre_x == 0",
    }
    assignment = {
        "id": "next",
        "action": "enter",
        "kind": "transition",
        "expect": "post_x == 1",
    }
    tautology = {
        **assignment,
        "id": "marker_rule",
        "expect": "post_marker == post_marker",
    }
    q = req(allowed, assignment, tautology)
    results = check_preservation(original, fixed, q, lambda: False)
    assert results is None or (
        not results.contract_steps and not results.contract_actions
    )
    exact = req(allowed, assignment, {**tautology, "expect": "post_marker == true"})
    results = check_preservation(original, fixed, exact, lambda: False)
    assert (
        results and results.contract_steps > 0 and results.contract_actions == {"enter"}
    )


def test_empty_repair_search_and_failed_protection_have_separate_reasons():
    from rulebreak.patch.semantic_v2 import repair_semantic

    stuck = moving(guard=False)
    result = repair_semantic(stuck.compiled, req({"id": "live", "kind": "deadlock"}))
    assert result.status == "NO_VERIFIED_CANDIDATE" and result.attempted == 0
    assert result.rejections == {"no_applicable_edit": 1}
    reasons = []
    q = req({"id": "safe", "kind": "invariant", "expect": "x <= 3"})
    assert check_preservation(moving(), stuck, q, lambda: False, reasons.append) is None
    assert reasons == ["unjustified_permission_change"]


def test_one_protected_choice_does_not_license_collateral_changes_on_a_faulty_sibling():
    from test_semantic_v2 import game

    def variant(flag, reward):
        return Engine(
            game(
                [
                    {
                        "id": "choose",
                        "params": {"paid": {"type": "bool", "initial": True}},
                        "guard": "x == 0",
                        "effects": [
                            {"set": "x", "value": 1},
                            {"set": "flag", "value": flag},
                            {"add_reward": reward, "if": "paid"},
                        ],
                    }
                ],
                {
                    "x": {"type": "int", "min": 0, "max": 1, "initial": 0},
                    "flag": {"type": "bool", "initial": False},
                },
                actors=["first"],
                invariants=["not flag"],
                terminal="x == 1",
            )
        )

    before = variant("paid", 2)
    correct = variant(False, 2)
    collateral = variant(False, 1)
    assert check_preservation(before, correct, req(), lambda: False)
    assert check_preservation(before, collateral, req(), lambda: False) is None

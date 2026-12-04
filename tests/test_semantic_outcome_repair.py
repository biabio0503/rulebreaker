"""Independent outcomes for two terminal choices with identical legal state paths."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.patch.semantic_preservation import check_preservation
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_v2 import verify_semantic
from test_semantic_v2 import game, req


def round_game(results, *, obligations=()):
    return game(
        [
            {
                "id": "finish",
                "guard": "x == 0",
                "params": {"choice": {"type": "int", "min": 1, "max": 2, "initial": 1}},
                "effects": [{"set": "x", "value": "choice"}],
            }
        ],
        outcomes=[
            {"id": f"ending_{i}", "when": f"x == {i}", "result": result}
            for i, result in enumerate(results, 1)
        ],
        obligations=list(obligations),
    )


def test_preservation_rejects_changing_an_unrelated_winner_with_identical_moves():
    duty = {"id": "bounded", "kind": "invariant", "expect": "x <= 2"}
    base = round_game(["draw", "win"])
    fixed = round_game(["draw", "loss"])
    reasons = []
    proof = check_preservation(
        Engine(base), Engine(fixed), req(duty), lambda: False, reasons.append
    )
    assert proof is None and "unjustified_result_change" in reasons


def test_rules_only_outcome_repair_proves_cooperative_win_and_preserves_other_draw():
    duty = {
        "id": "team_finish",
        "kind": "invariant",
        "when": "x == 1",
        "expect": "game_result == 'win'",
    }
    base = round_game(["loss", "draw"], obligations=[duty])
    assert verify_semantic(base, req()).status == "CONFIRMED"
    answer = repair_semantic(base, req())
    assert answer.status == "CANDIDATES"
    candidate = answer.candidates[0]
    assert candidate.verification == "PROVEN" and candidate.original_steps == 2
    repaired = compile_model(candidate.source)
    assert [row.result for row in repaired.model.outcomes] == ["win", "draw"]
    assert verify_semantic(repaired, req()).status == "PROVEN"


def test_conditional_win_cannot_overwrite_an_unregulated_shared_ending():
    duty = {
        "id": "required_win",
        "kind": "invariant",
        "when": "x == 1",
        "expect": "game_result == 'win'",
    }
    # One clause covers both reachable endings. Flipping it also awards x=2 a win.
    model = round_game(["draw", "draw"], obligations=[duty]).model.model_dump(
        by_alias=True, exclude_none=True
    )
    model["outcomes"] = [{"id": "ending", "when": "x > 0", "result": "draw"}]
    base = compile_model(yaml.safe_dump(model))
    assert verify_semantic(base, req()).status == "CONFIRMED"
    repair = repair_semantic(base, req())
    assert not repair.candidates
    assert repair.rejections["unjustified_result_change"] >= 1


def test_ambiguous_winner_obligation_cannot_authorize_one_result():
    base = round_game(["loss", "draw"])
    changed = round_game(["win", "draw"])
    duty = {
        "id": "avoid_loss",
        "kind": "invariant",
        "when": "x == 1",
        "expect": "game_result != 'loss'",
    }
    reasons = []
    assert (
        check_preservation(
            Engine(base), Engine(changed), req(duty), lambda: False, reasons.append
        )
        is None
    )
    assert "unjustified_result_change" in reasons


def test_repair_report_distinguishes_retained_and_restored_protected_endings(
    legacy_lab,
):
    duty = {
        "id": "team_finish",
        "kind": "invariant",
        "when": "x == 1",
        "expect": "game_result == 'win'",
    }
    model = round_game(["loss", "draw"], obligations=[duty])
    goldens = [
        {
            "id": f"choice_{i}",
            "actor": "first",
            "intent": "Check the chosen ending",
            "actions": [
                {"actor": "second", "action": "finish", "params": {"choice": i}}
            ],
            "expected": {
                "allowed": [True],
                "reward": 0,
                "contribution": {"plays": 0},
                "state": {"x": i},
                "terminal": True,
                "outcome": expected,
            },
        }
        for i, expected in enumerate(("win", "draw"), 1)
    ]
    client, _ = legacy_lab
    res = client.post(
        "/api/v1/semantic/repair",
        json={
            "source": yaml.safe_dump(
                model.model.model_dump(by_alias=True, exclude_none=True)
            ),
            "contract": {"mode": "rules"},
            "goldens": goldens,
        },
    )
    res.raise_for_status()
    doc = res.json()
    assert [
        (r["id"], r["passed"], r["actual"]["outcome"])
        for r in doc["original_scenarios"]
    ] == [("choice_1", False, "loss"), ("choice_2", True, "draw")]
    after = doc["candidates"][0]["protected_scenarios"]
    assert [(r["passed"], r["actual"]["outcome"]) for r in after] == [
        (True, "win"),
        (True, "draw"),
    ]
    assert all(r["actual"] == r["expected"] for r in after)

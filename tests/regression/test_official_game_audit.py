"""Official-rule checkpoints, with hand-derived verdicts independent of the DSL."""

import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))
from oracle import Reference, expression

GAMES = ("uno", "lost-cities")


def models(game, faulty):
    model = yaml.safe_load(
        (ROOT / "benchmarks/games" / game / "model.yaml").read_text()
    )
    actions = {action["id"]: action for action in model["actions"]}
    if game == "uno":
        if faulty:
            # Test variant: two penalty cards disappear from Bob's hand.
            effects = {
                effect["set"]: effect for effect in actions["challenge"]["effects"]
            }
            effects["b_cards"]["value"] = "b_cards + 4"
        duty = {
            "id": "failed_challenge_draws_six",
            "source": "Mattel W2085, Wild Draw 4 challenge when the active player is innocent.",
            "kind": "transition",
            "action": "challenge",
            "expect": "post_b_cards == pre_b_cards + 6",
        }
    else:
        if faulty:
            actions["take_green"]["guard"] = "phase == 1"
        duty = {
            "id": "cannot_reclaim_just_discarded",
            "source": "Lost Cities 691821, Draw a Card, page 3.",
            "kind": "permission",
            "action": "take_green",
            "when": "phase == 1 and offered_green",
            "expect": False,
        }
    return model, duty


def post(client, route, payload):
    response = client.post("/api/v1/" + route, json=payload)
    response.raise_for_status()
    return response.json()


def actor_view(model, position):
    row = position["table"]
    return {
        "state": {name: row[name] for name in model["state"]},
        "reward": row["reward"],
        "contribution": {name: row[name] for name in model["contribution"]},
    }


def assert_snapshot(actual, expected):
    # JSON serialization also distinguishes booleans from integers.
    assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


@pytest.mark.parametrize("game", GAMES)
@pytest.mark.parametrize("faulty", [False, True], ids=["official", "test-variant"])
def test_official_checkpoint_and_first_violation(lab, game, faulty):
    client, _ = lab
    model, duty = models(game, faulty)
    oracle = Reference(model)
    source = yaml.safe_dump(model, sort_keys=False)
    project = post(client, "projects", {"name": game, "source": source})
    if game == "uno":
        sequence = ["wild_blue", "challenge", "blue_one", "score_cara", "blue_one"]
        decisions = [True, True, True, True, False]
        final = {
            "stock": 80,
            "b_cards": 5 if faulty else 7,
            "round_winner": 3,
            "game_winner": 3,
            "cara_points": 468 + 2 + 20 + sum(range(1, 7)),
        }
    else:
        sequence = [
            "offer_five",
            "take_green",
            "take_blue",
            "rival_closes",
            "value_routes",
            "weight_routes",
            "record_match",
            "take_stock",
        ]
        decisions = [True, faulty, not faulty, True, True, True, True, False]
        final = {
            "taken": 5 if faulty else 4,
            "phase": 6,
            "round_points": (22 - 20) * 3 + (15 - 20) * 2,
            "ahead": False,
            "behind": True,
        }
    moves = [{"actor": "table", "action": action, "params": {}} for action in sequence]
    simulation = post(
        client, "simulate", {"revision_id": project["head_id"], "moves": moves}
    )
    states, independent_decisions = oracle.replay(moves)
    assert (
        independent_decisions
        == decisions
        == [step["allowed"] for step in simulation["steps"]]
    )
    assert_snapshot(simulation["initial"]["table"], actor_view(model, states[0]))
    for i, step in enumerate(simulation["steps"]):
        assert step["move"] == moves[i]
        assert_snapshot(step["before"], actor_view(model, states[i]))
        assert_snapshot(step["after"], actor_view(model, states[i + 1]))
    assert_snapshot(simulation["final"]["table"], actor_view(model, states[-1]))
    row = simulation["final"]["table"]["state"]
    assert_snapshot({key: row[key] for key in final}, final)

    packet = post(
        client,
        "semantic/result?include_violation_step=true",
        {"source": source, "contract": {"mode": "intent", "properties": [duty]}},
    )
    report = packet["analysis"]
    assert report["status"] == ("CONFIRMED" if faulty else "PROVEN")
    assert len(report["findings"]) == int(faulty)
    for witness, detail in zip(
        report["findings"], packet["finding_details"], strict=True
    ):
        assert witness["property_id"] == duty["id"]
        assert witness["certainty"] == "CONFIRMED" and witness["basis"] == "intent"
        assert witness["moves"] == moves[:2] and detail["violation_step"] == 2
        positions, allowed = oracle.replay(witness["moves"])
        for i, frame in enumerate(witness["trace"]):
            assert frame["allowed"] == allowed[i]
            for side, position in (
                ("before", positions[i]),
                ("after", positions[i + 1]),
            ):
                expected = actor_view(model, position)
                expected["terminal"] = expression(model["terminal"], position["table"])
                assert_snapshot(frame[side]["table"], expected)
        if game == "uno":
            assert (
                positions[2]["table"]["b_cards"] - positions[1]["table"]["b_cards"] == 4
            )
        else:
            assert positions[1]["table"]["offered_green"] is True and allowed[1]
            assert positions[2]["table"]["taken"] == 5


@pytest.mark.parametrize(
    ("bounds", "reason"),
    [({"seconds": 1e-12}, "timeout"), ({"states": 1}, "state_limit")],
)
def test_interrupted_official_position_is_not_a_proof(lab, bounds, reason):
    model, duty = models("uno", True)
    report = post(
        lab[0],
        "semantic/analyze",
        {
            "source": yaml.safe_dump(model),
            "contract": {"mode": "intent", "properties": [duty], "bounds": bounds},
        },
    )
    assert (report["status"], report["reason"], report["search_extent"]) == (
        "INCONCLUSIVE",
        reason,
        "partial",
    )
    assert report["findings"] == []


def test_edition_comparison_and_rules_only_have_distinct_evidence(lab):
    client, _ = lab
    correct, _ = models("uno", False)
    changed, _ = models("uno", True)
    source = yaml.safe_dump(changed)
    result = post(
        client, "semantic/analyze", {"source": source, "contract": {"mode": "rules"}}
    )
    # The bundled assertions constrain winner/round/scoring, not failed challenges.
    assert result["search_extent"] == "exhaustive" and not result["findings"]

    packet = post(
        client,
        "semantic/result?include_violation_step=true",
        {
            "source": source,
            "reference": yaml.safe_dump(correct),
            "contract": {"mode": "reference", "reference_policy": {"required": ["*"]}},
        },
    )
    report = packet["analysis"]
    (witness,) = report["findings"]
    assert (
        report["status"],
        witness["property_id"],
        witness["expected"],
        witness["actual"],
    ) == ("CONFIRMED", "state.b_cards", 7, 5)
    assert [m["action"] for m in witness["moves"]] == ["wild_blue", "challenge"]
    assert packet["finding_details"][0]["violation_step"] == 2
    for prefix, model in (("", changed), ("reference_", correct)):
        oracle = Reference(model)
        states, decisions = oracle.replay(witness[prefix + "moves"])
        assert decisions == [True, True]
        for i, frame in enumerate(witness[prefix + "trace"]):
            assert frame["allowed"] == decisions[i]
            for j, side in enumerate(("before", "after")):
                assert_snapshot(
                    frame[side]["table"],
                    {**actor_view(model, states[i + j]), "terminal": False},
                )


def test_permitted_edition_notation_does_not_change_the_game(lab):
    model, _ = models("uno", False)
    model["state"]["notation"] = {"type": "int", "min": 0, "max": 1, "initial": 0}
    reference = yaml.safe_dump(model)
    model["state"]["notation"]["initial"] = 1
    data = {
        "source": yaml.safe_dump(model),
        "reference": reference,
        "contract": {
            "mode": "reference",
            "reference_policy": {"required": ["*"], "allowed": ["state.notation"]},
        },
    }
    report = post(lab[0], "semantic/analyze", data)
    assert (report["status"], report["search_extent"], report["findings"]) == (
        "PROVEN",
        "exhaustive",
        [],
    )


@pytest.mark.parametrize("issue", ["yaml", "reference", "type"])
def test_invalid_edits_preserve_the_reopened_game_revision(lab, issue):
    client, _ = lab
    model, _ = models("uno", False)
    source = yaml.safe_dump(model)
    project = post(client, "projects", {"name": "Saved game", "source": source})
    model["actions"][0]["guard"] = (
        "missing_hand > 0" if issue == "reference" else "stock"
    )
    invalid = "actions: [\n" if issue == "yaml" else yaml.safe_dump(model)
    bad = client.post(
        f"/api/v1/projects/{project['id']}/revisions",
        json={"parent_id": project["head_id"], "source": invalid},
    )
    assert bad.status_code == 400
    if issue != "yaml":
        assert bad.json()["path"] == ["actions", 0, "guard"]
    saved = client.get(f"/api/v1/projects/{project['id']}").json()
    assert saved["head_id"] == project["head_id"]
    assert (
        client.get("/api/v1/revisions/" + saved["head_id"]).json()["source"] == source
    )

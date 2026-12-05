"""Draft interpretations must establish what each player's choice denotes."""

import copy

import pytest
import yaml
from rulebreak.dsl.compiler import compile_model


def event():
    return {
        "schema_version": 1,
        "id": "choose_token",
        "actors": ["player"],
        "state": {},
        "reward": {"min": 0, "max": 1, "initial": 0},
        "contribution": {"turns": {"min": 0, "max": 0, "initial": 0}},
        "actions": [
            {
                "id": "show",
                "params": {
                    "token": {
                        "type": "enum",
                        "values": ["named", "other"],
                        "initial": "named",
                        "labels": {"named": "Amber"},
                    }
                },
                "effects": [{"add_reward": 1, "if": "token == 'named'"}],
            }
        ],
        "normal_actions": [],
        "terminal": "reward == 1",
    }


@pytest.mark.parametrize("changed", [{"named": "Linen"}, {}])
def test_shared_action_id_cannot_certify_a_different_or_unknown_named_choice(
    legacy_lab, changed
):
    client, _ = legacy_lab
    reference = event()
    candidate = copy.deepcopy(reference)
    candidate["actions"][0]["params"]["token"]["labels"] = changed
    a, b = (yaml.safe_dump(m) for m in (reference, candidate))
    assert compile_model(a).digest == compile_model(b).digest
    comparison = client.post(
        "/api/v1/interpretations/compare",
        json={
            "left": a,
            "right": b,
            "moves": [
                {"actor": "player", "action": "show", "params": {"token": "named"}}
            ],
        },
    ).json()
    assert not comparison["comparable"] and "show.token" in comparison["reason"]

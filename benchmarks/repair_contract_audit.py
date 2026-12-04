"""Public, synthetic board-game checks for repair scope at the real ASGI boundary."""

import copy
import json

import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient
from oracle import Reference
from rulebreak.api import board


def request(client, path, data):
    r = client.post(f"/api/v1/board/{path}", json=data)
    r.raise_for_status()
    return r.json()


def domain(maximum, initial=0):
    return {"type": "int", "min": 0, "max": maximum, "initial": initial}


def game(state, actions):
    return {
        "schema_version": 1,
        "id": "pots",
        "actors": ["p"],
        "state": state,
        "actions": actions,
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"turns": {"min": 0, "max": 0, "initial": 0}},
        "normal_actions": [act["id"] for act in actions],
    }


def bank_case(client):
    action = {
        "id": "take",
        "guard": "bank > 0",
        "effects": [{"set": "bank", "value": "bank - 1"}],
    }
    board = game({"bank": domain(3, 3), "red": domain(3), "blue": domain(3)}, [action])
    board.update(invariants=["bank + red + blue == 3"], terminal="bank == 0")
    source = yaml.safe_dump(board, sort_keys=False)
    expected = copy.deepcopy(board)
    expected["actions"][0]["effects"].append({"set": "red", "value": "red + 1"})
    intent = [
        {
            "id": "redonly",
            "kind": "transition",
            "action": "take",
            "expect": "post_red == pre_red + 1",
        }
    ]
    specs = [
        {"mode": "rules", "source": source},
        {"mode": "intent", "source": source, "properties": intent},
        {"mode": "reference", "source": source, "reference": yaml.safe_dump(expected)},
    ]
    modes = {}
    for spec in specs:
        repaired = request(client, "repair", spec)
        rows = []
        for p in repaired["candidates"]:
            trace, legal = Reference(yaml.safe_load(p["source"])).replay(["take"])
            assert legal == [True]
            after = trace[-1]["p"]
            rows.append(
                {
                    "after": [after[k] for k in ["bank", "red", "blue"]],
                    "protected": p["protected_steps"],
                }
            )
        modes[spec["mode"]] = {
            "status": repaired["status"],
            "depth": repaired["bounds"]["depth"],
            "goldens": repaired["golden_total"],
            "verification": [p["verification"] for p in repaired["candidates"]],
            "candidates": rows,
        }
    invalid = [
        {**specs[0], "properties": intent},
        {**specs[1], "reference": source},
        {**specs[0], "mode": "reference"},
        {**specs[0], "foo": "x"},
    ]
    codes = [client.post("/api/v1/board/analyze", json=b).status_code for b in invalid]
    return modes, codes


def depth_case(client):
    def action(name, phase, marker):
        return {
            "id": name,
            "guard": f"phase == {phase}",
            "effects": [
                {"set": "phase", "value": phase + 1},
                {"set": "marker", "value": marker},
            ],
        }

    b = game(
        {"phase": domain(5), "marker": domain(5)},
        [action("early", 0, 2), action("late", 1, 3)],
    )
    reference = {**b, "actions": [action("early", 0, 1), action("late", 1, 2)]}
    data = {
        "source": yaml.safe_dump(b),
        "mode": "reference",
        "reference": yaml.safe_dump(reference),
        "bounds": {"depth": 1},
    }
    result = request(client, "repair", data)
    checks = []
    for p in result["candidates"]:
        afters = [
            request(
                client,
                "analyze",
                {**data, "source": p["source"], "bounds": {"depth": d}},
            )
            for d in (1, 2)
        ]
        checks.append(
            {
                "edit": p["edits"],
                "verification": p["verification"],
                "reason": p["reason"],
                "depth": result["bounds"]["depth"],
                "after": [r["status"] for r in afters],
            }
        )
    return {"repair": result["status"], "candidates": checks}


if __name__ == "__main__":
    api = FastAPI()
    api.include_router(board.router)
    # Earlier product snapshots served repair on the board router itself.
    if hasattr(board, "legacy_router"):
        api.include_router(board.legacy_router)
    with TestClient(api) as client:
        modes, boundary = bank_case(client)
        print(
            json.dumps(
                {"bank": modes, "invalid_http": boundary, "depth": depth_case(client)},
                indent=2,
            )
        )

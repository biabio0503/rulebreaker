"""Paired synthetic controls for global duties when a choice is named active_player."""

import json
from collections import Counter
from itertools import product

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic


def run(mode):
    seats = ["first", "second"]
    tally = Counter()
    for kind, mover, argument, owner in product(
        ("resource_growth", "resource_conservation"), seats, seats, seats
    ):
        duty = {
            "id": "supply",
            "kind": kind,
            "when": f"active_player == '{owner}'",
            "fields": ["reward"],
        }
        model = {
            "schema_version": 1,
            "id": "probe",
            "actors": seats,
            "state": {},
            "contribution": {"count": {"min": 0, "max": 1, "initial": 0}},
            "reward": {"min": 0, "max": 5, "initial": 0},
            "normal_actions": [],
            "actions": [
                {
                    "id": "take",
                    "actors": [mover],
                    "guard": f"active_player == '{argument}'",
                    "params": {
                        "active_player": {
                            "type": "enum",
                            "values": list(seats),
                            "initial": argument,
                        }
                    },
                    "effects": [{"add_reward": 1}],
                }
            ],
            "obligations": [duty] if mode == "rules" else [],
        }
        request = SemanticRequest.model_validate(
            {"mode": mode, "properties": [duty] if mode == "intent" else []}
        )
        r = verify_semantic(compile_model(yaml.safe_dump(model)), request)
        positive = mover == owner
        detected = r.status == "CONFIRMED"
        tally[("T" if positive == detected else "F") + ("P" if detected else "N")] += 1
        if detected:
            w = r.witness
            assert len(w.moves) == len(w.trace) == 1 and w.moves[0].actor == mover
            assert w.moves[0].params == {"active_player": argument}
            assert w.trace[0].allowed and w.trace[0].before[mover].reward == 0
            assert w.trace[0].after[mover].reward == 1 and (w.expected, w.actual) == (
                0,
                1,
            )
            tally["replayed_moves"] += 1
    return tally


if __name__ == "__main__":
    print(
        json.dumps(
            {mode: run(mode) for mode in ("rules", "intent")}, sort_keys=True, indent=2
        )
    )

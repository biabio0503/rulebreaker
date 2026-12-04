"""Direct product-engine inputs for two previously missed public examples."""

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [
    str(ROOT / "backend"),
    str(ROOT / "docs/evidence/search-result"),
    str(ROOT / "benchmarks/v2"),
]
from legacy_intents import properties_for
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic
from team_budget import model


def frames(engine, moves):
    trace = engine.replay(moves)
    return [
        {
            "action": s.move.action,
            "actor": s.move.actor,
            "params": dict(s.move.params),
            "allowed": s.allowed,
            "reason": s.reason,
            "views": {a: engine.snapshot(s.after, a) for a in engine.actors},
        }
        for s in trace.steps
    ]


def admission_minimum():
    document = {
        "schema_version": 1,
        "id": "square",
        "actors": ["p"],
        "state": {"occupied": {"type": "bool", "initial": False}},
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"spent": {"min": 0, "max": 0, "initial": 0}},
        "actions": [
            {
                "id": "place",
                "guard": "not occupied",
                "effects": [{"set": "occupied", "value": True}],
            }
        ],
        "normal_actions": [],
    }
    normal = compile_model(yaml.safe_dump(document))
    document["actions"][0]["guard"] = False
    faulty = compile_model(yaml.safe_dump(document))
    common = {
        "id": "written",
        "kind": "transition",
        "action": "place",
        "expect": "post_occupied",
    }
    right = {
        "id": "admit",
        "kind": "permission",
        "action": "place",
        "when": "not occupied",
        "expect": True,
    }
    out = {}
    for name, properties in [
        ("post_only", [common]),
        ("explicit_admission", [common, right]),
        ("unconditional_admission", [common, right | {"when": True}]),
    ]:
        q = SemanticRequest.model_validate(
            {
                "mode": "intent",
                "properties": properties,
                "bounds": {
                    "depth": 24,
                    "states": 12000,
                    "seconds": 3,
                    "transitions": 1000000,
                },
            }
        )
        out[name] = {}
        for label, m in (("normal", normal), ("faulty", faulty)):
            r = verify_semantic(m, q)
            out[name][label] = {
                "status": r.status,
                "reason": r.reason,
                "extent": r.search_extent,
                "findings": [w.property_id for w in r.findings],
                "coverage": r.coverage,
            }
    assert out["post_only"]["faulty"]["extent"] == "exhaustive"
    assert not out["post_only"]["faulty"]["findings"]
    assert out["explicit_admission"]["faulty"]["findings"] == ["admit"]
    assert not out["explicit_admission"]["normal"]["findings"]
    assert out["unconditional_admission"]["normal"]["findings"] == ["admit"]
    return out


def run():
    game = "connect-four"
    source = (ROOT / "benchmarks/mutations/dd505c32047f2f6f.yaml").read_text()
    reference = (ROOT / "benchmarks/games" / game / "model.yaml").read_text()
    candidate, expected = [Engine(compile_model(s)) for s in (source, reference)]
    moves = [Move("table", action) for action in ("red_a6", "gold_e5", "red_e6")]
    actual, normal = frames(candidate, moves), frames(expected, moves)
    assert actual[:2] == normal[:2]
    assert actual[2]["allowed"] != normal[2]["allowed"]
    req = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": properties_for(game),
            "bounds": {
                "depth": 24,
                "states": 12000,
                "transitions": 1000000,
                "seconds": 3,
            },
        }
    )
    intent = verify_semantic(candidate.compiled, req)
    assert not intent.findings and intent.reason == "unexercised_property"

    raw = yaml.safe_load(model())
    engine = Engine(compile_model(model()))
    moves = [
        Move(actor, "deliver", (("destination", lane),))
        for actor, lane, n in (("east", 0, 8), ("north", 1, 8), ("south", 2, 7))
        for _ in range(n)
    ] + [Move("east", "settle")]
    delivery = frames(engine, moves)
    raw["actions"][1]["effects"][0]["add_reward"] = 1
    normal_delivery = frames(Engine(compile_model(yaml.safe_dump(raw))), moves)
    assert delivery[:23] == normal_delivery[:23] and all(s["allowed"] for s in delivery)
    assert delivery[-1]["views"]["east"]["reward"] == 2
    assert normal_delivery[-1]["views"]["east"]["reward"] == 1

    return {
        "minimal_admission": admission_minimum(),
        "connect_four": {
            "candidate": actual,
            "published_reference": normal,
            "first_difference": 3,
            "mode_b": intent.reason,
            "coverage": intent.coverage,
            "extent": intent.search_extent,
            "states": intent.states,
            "attempts": intent.transitions,
        },
        "delivery": {
            "candidate": delivery,
            "control_last": normal_delivery[-1],
            "first_difference": 24,
            "control": "identical model with settlement reward 1",
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

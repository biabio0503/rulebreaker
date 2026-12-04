"""Public, unmerged depth-five walk over three named development games using benchmarks/oracle.py."""

import hashlib
import json
import re
import sys
from pathlib import Path

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

sys.path.insert(0, str(Path.cwd() / "benchmarks"))
from oracle import Reference, expression


def rename(value, names):
    if isinstance(value, dict):
        return {names.get(k, k): rename(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [rename(item, names) for item in value]
    if isinstance(value, str):
        return re.sub(r"\b\w+\b", lambda m: names.get(m[0], m[0]), value)
    return value


def run(game, field, rewrite):
    model = yaml.safe_load((Path("benchmarks/games") / game / "model.yaml").read_text())
    if rewrite:
        names = {k: f"piece_{k}" for k in model["state"]}
        names.update({a["id"]: "play_" + a["id"] for a in model["actions"]})
        model = rename(model, names)
        model["state"] = dict(reversed(model["state"].items()))
        model["actions"].reverse()
        field = names[field]
    duty = f"{field} == {model['state'][field]['initial']}"
    properties = [
        {"id": f"original_{i}", "kind": "invariant", "expect": expression_}
        for i, expression_ in enumerate(model.get("invariants", []))
    ]
    properties.extend(
        [
            {"id": "probe", "kind": "invariant", "expect": duty},
            {"id": "always", "kind": "invariant", "expect": True},
        ]
    )
    q = SemanticRequest(
        mode="intent",
        bounds={"depth": 5, "seconds": 3},
        properties=list(reversed(properties)) if rewrite else properties,
    )
    oracle = Reference(model)
    choices = sorted(
        oracle.grounded(),
        key=lambda m: (m["actor"], m["action"], sorted(m["params"].items())),
    )
    states = set()
    frontier = [(oracle.initial, ())]
    expected = {}
    attempts = denied = words = 0
    for depth in range(6):
        layer = []
        for state, word in frontier:
            words += 1
            states.add(json.dumps(state, sort_keys=True))
            for p in properties:
                for actor, values in sorted(state.items()):
                    if not expression(p["expect"], values):
                        expected.setdefault(p["id"], (actor, word))
            if depth == 5:
                continue
            for move in choices:
                after, ok = oracle.step(state, move)
                attempts += 1
                if ok:
                    layer.append(
                        (
                            after,
                            (
                                *word,
                                (
                                    move["actor"],
                                    move["action"],
                                    tuple(sorted(move["params"].items())),
                                ),
                            ),
                        )
                    )
                else:
                    denied += 1
        frontier = layer
    c = compile_model(yaml.safe_dump(model, sort_keys=False))
    result = verify_semantic(c, q)
    actual = {
        w.property_id: (
            w.actor,
            tuple(
                (m.actor, m.action, tuple(sorted(m.params.items()))) for m in w.moves
            ),
        )
        for w in result.findings
    }
    assert actual == expected and result.states == len(states), (
        game,
        actual,
        expected,
        len(states),
        result,
    )
    return {
        "game": game,
        "renamed_and_reversed": rewrite,
        "words": words,
        "states": len(states),
        "attempts": attempts,
        "denied": denied,
        "required": len(properties),
        "first": {key: len(val[1]) for key, val in expected.items()},
        "reason": result.reason,
        "wire_sha256": hashlib.sha256(result.model_dump_json().encode()).hexdigest(),
    }


if __name__ == "__main__":
    all_rows = []
    for game, field in [
        ("catan", "wood"),
        ("monopoly", "bank_houses"),
        ("splendor", "gold"),
    ]:
        original, renamed = (run(game, field, rename_) for rename_ in (False, True))
        for key in [
            "words",
            "states",
            "attempts",
            "denied",
            "first",
            "reason",
            "required",
        ]:
            assert original[key] == renamed[key], (game, key)
        all_rows.extend([original, renamed])
    print(json.dumps(all_rows, indent=2))

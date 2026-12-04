"""Challenge the shipping reward-pair minimizer with an independent scalar interpreter."""

import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
from oracle import Reference, expression

DEPTH = 8


def product_pairs(source):
    """Capture the actual reducer outputs. The scorer below uses no product transitions."""
    from rulebreak.blame import replay_pair
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine
    from rulebreak.search import Bounds, run_hunt

    engine = Engine(compile_model(source))
    hunt = run_hunt(engine, Bounds(depth=DEPTH))
    assert hunt.status == "COMPLETE"

    def moves(trace):
        return [
            {
                "actor": s.move.actor,
                "action": s.move.action,
                "params": dict(s.move.params),
            }
            for s in trace.steps
        ]

    for pair in hunt.pairs:
        result = replay_pair(engine, pair, hunt.bounds, baseline_hunt=hunt)
        yield {
            "actor": pair.actor,
            "normal_max": pair.normal_reward,
            "one_minimal": result.one_minimal,
            "status": result.status,
            "original": [
                moves(result.original_normal),
                moves(result.original_alternative),
            ],
            "reduced": [
                moves(result.minimal_normal),
                moves(result.minimal_alternative),
            ],
        }


def normal_policy(model, word):
    actions = [m["action"] for m in word]
    return actions in model.get("normal_paths", []) or set(actions) <= set(
        model["normal_actions"]
    )


def cohort(model, state, word, actor):
    if not expression(model.get("endpoint", True), state[actor]):
        return None
    schedule = tuple(m["actor"] for m in word) or (actor,)
    if len(set(schedule)) == 1:
        schedule = schedule[:1]
    return (
        actor,
        schedule,
        tuple(tuple(row[k] for k in model["contribution"]) for row in state.values()),
        tuple(
            state[actor][k]
            for k, d in model["state"].items()
            if d.get("scope") == "shared"
        ),
        tuple(tuple(row[k] for k in model["context"]) for row in state.values()),
    )


def normal_maxima(oracle):
    """Enumerate all legal normal paths in these no-parameter, single-actor examples."""
    assert not oracle.model.get("normal_paths") and len(oracle.initial) == 1
    moves = [
        m for m in oracle.grounded() if m["action"] in oracle.model["normal_actions"]
    ]
    maxima = {}
    frontier = [(oracle.initial, [])]
    for _ in range(DEPTH + 1):
        following = []
        for state, word in frontier:
            signature = cohort(oracle.model, state, word, oracle.default)
            if signature:
                value = state[oracle.default]["reward"]
                maxima[signature] = max(maxima.get(signature, value), value)
            if len(word) < DEPTH:
                for m in moves:
                    after, allowed = oracle.step(state, m)
                    if allowed:
                        following.append((after, word + [m]))
        frontier = following
    return maxima


def qualifies(oracle, word, normal, actor, signature, normal_max):
    states, allowed = oracle.replay(word)
    reward = states[-1][actor]["reward"]
    return (
        all(allowed)
        and normal_policy(oracle.model, word) == normal
        and cohort(oracle.model, states[-1], word, actor) == signature
        and (reward == normal_max if normal else reward > normal_max)
    )


def check_case(name):
    source = (ROOT / "examples" / name / "model.yaml").read_text()
    pairs = list(product_pairs(source))
    oracle = Reference(yaml.safe_load(source))
    maxima = normal_maxima(oracle)
    rows = []
    for pair in pairs:
        actor = pair["actor"]
        original_normal = pair["original"][0]
        state = oracle.replay(original_normal)[0][-1]
        signature = cohort(oracle.model, state, original_normal, actor)
        assert signature is not None and maxima[signature] == pair["normal_max"]
        assert pair["one_minimal"] and pair["status"] == "COMPLETE"

        for key in ("original", "reduced"):
            assert all(
                qualifies(oracle, word, side == 0, actor, signature, pair["normal_max"])
                for side, word in enumerate(pair[key])
            )
        checked = 0
        for side, word in enumerate(pair["reduced"]):
            for i in range(len(word)):
                assert not qualifies(
                    oracle,
                    word[:i] + word[i + 1 :],
                    side == 0,
                    actor,
                    signature,
                    pair["normal_max"],
                )
                checked += 1
        rows.append(pair | {"verified_one_minimal": True, "deletions": checked})
    return {"source_sha256": hashlib.sha256(source.encode()).hexdigest(), "pairs": rows}


if __name__ == "__main__":
    print(
        json.dumps(
            {name: check_case(name) for name in ("club-attendance", "quest-receipt")},
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )

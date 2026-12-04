"""Evaluator-side bindings and independent positive/negative probes for the frozen candidate vocabulary."""

import itertools

import yaml
from oracle import Reference, expression
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move


def inspect_candidate(game, entry):
    engine = Engine(compile_model(entry["source"]))
    oracle = Reference(yaml.safe_load(entry["source"]))
    if engine.compiled.digest != entry["sha256"]:
        raise ValueError("Draft digest no longer matches its YAML")
    cases = []

    def scenario(label, word, expected_allowed, expected_fields):
        moves = [Move("p1", act, tuple(params.items())) for act, params in word]
        trace = engine.replay(moves)
        wire = [
            {"actor": m.actor, "action": m.action, "params": dict(m.params)}
            for m in moves
        ]
        raw, decisions = oracle.replay(wire)
        states = [engine.initial, *(step.after for step in trace.steps)]
        consistent = [step.allowed for step in trace.steps] == decisions
        for state, oracle_frame in zip(states, raw, strict=True):
            for actor in engine.actors:
                snap = engine.snapshot(state, actor)
                flat = {
                    **snap["state"],
                    **snap["contribution"],
                    "reward": snap["reward"],
                }
                consistent &= flat == oracle_frame[actor]
                consistent &= engine.terminal(state, actor) == bool(
                    expression(oracle.model.get("terminal", False), oracle_frame[actor])
                )
        actual = raw[-1]["p1"]
        observed = {k: actual.get(k) for k in expected_fields}
        ok = (
            consistent
            and decisions == expected_allowed
            and all(
                type(observed[k]) is type(v) and observed[k] == v
                for k, v in expected_fields.items()
            )
        )
        cases.append(
            {
                "test": label,
                "accepted": decisions,
                "expected_accepted": expected_allowed,
                "observed": observed,
                "expected": expected_fields,
                "engines_agree": consistent,
                "passed": ok,
            }
        )

    if game == "lost-cities":
        for count, subtotal, factor in itertools.product(
            range(10), range(-5, 6), (1, 2, 3)
        ):
            value = subtotal * factor + (20 if count >= 8 else 0)
            args = {"count": count, "subtotal": subtotal, "factor": factor}
            scenario(
                f"score {count}/{subtotal}/{factor}",
                [("score", args), ("score", args)],
                [True, False],
                {
                    "reward": value,
                    "obs_count": count,
                    "obs_subtotal": subtotal,
                    "obs_factor": factor,
                },
            )
    elif game == "love-letter":
        for force, cause, card in itertools.product(
            (True, False), ("specified", "other"), ("specified", "other")
        ):
            eliminated = force and cause == "specified" and card == "specified"
            args = {"forced": force, "cause": cause, "card": card}
            scenario(
                f"discard {force}/{cause}/{card}",
                [("discard", args)],
                [True],
                {"eliminated": eliminated, "discarded": True},
            )
    elif game == "six-nimmt":
        for a, b in itertools.permutations((1, 2, 3), 2):
            low, high = ("a", "b") if a < b else ("b", "a")
            scenario(
                f"rank {a}/{b}",
                [
                    ("set_context", {"a": a, "b": b}),
                    (f"place_{high}", {}),
                    (f"place_{low}", {}),
                    (f"place_{high}", {}),
                ],
                [True, False, True, True],
                {"placed_a": True, "placed_b": True},
            )
    elif game == "splendor":
        for a, b, pile in itertools.product(range(7), range(7), ("a", "b")):
            stock = {"a": a, "b": b}
            allowed = stock[pile] >= 4
            take = 2 * int(allowed)
            scenario(
                f"pile {a}/{b}/{pile}",
                [("set_context", {"a": a, "b": b}), (f"take_{pile}", {})],
                [True, allowed],
                {
                    "stock_a": a - (take if pile == "a" else 0),
                    "stock_b": b - (take if pile == "b" else 0),
                    "collected_a": take if pile == "a" else 0,
                    "collected_b": take if pile == "b" else 0,
                },
            )
    return cases

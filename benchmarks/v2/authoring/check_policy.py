"""Probe the public compiler, endpoint comparison and edit enumeration for the UI ledger task."""

import sys

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.mutations import materialize, mutation_groups
from rulebreak.search.hunt import signature


def check(source: str) -> None:
    """Check the registered choice semantics on the actual form-generated YAML."""
    compiled = compile_model(source)
    engine = Engine(compiled)
    move = Move("A", "score", (("enabled", True), ("lane", "paid"), ("n", 1)))
    final = engine.replay((move, move)).final
    assert signature(engine, engine.initial, (), "A") is None
    sig = signature(engine, final, (move, move), "A")
    assert sig is not None and sig.context == ((2, "idle"), (2, "idle"))
    groups = mutation_groups(compiled, lambda: False)
    assert len(groups) == 1
    options = groups[0]
    assert len(options) == 3
    # The three declared alternatives change a guard, a payout or a once-per-actor flag.
    alternatives = []
    for edits in options:
        fixed, _ = materialize(yaml.safe_load(source), edits)
        candidate = Engine(compile_model(fixed))
        trace = candidate.replay((move, move))
        assert all(step.allowed for step in trace.steps)
        alternatives.append(
            tuple(candidate.snapshot(s.after, "A")["reward"] for s in trace.steps)
        )
    assert sorted(alternatives) == [(2, 2), (2, 2), (3, 5)]


if __name__ == "__main__":
    check(sys.stdin.read())

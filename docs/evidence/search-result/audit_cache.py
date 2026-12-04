"""Check cache pollution, error precedence and a global terminal using raw scalar transitions."""

import hashlib
import json
from collections import Counter
from dataclasses import asdict

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move


def main():
    stock = {"type": "int", "min": 0, "max": 2, "initial": 0}
    count = {"min": 0, "max": 2, "initial": 0}
    source = {
        "schema_version": 1,
        "id": "relay",
        "actors": ["a", "b"],
        "normal_actions": [],
        "state": {"stock": stock, "common": {**stock, "scope": "shared"}},
        "setup": {
            "b": {"state": {"stock": 1}, "reward": 1, "contribution": {"ticks": 1}}
        },
        "reward": count,
        "contribution": {"ticks": count.copy()},
        "outcomes": [{"id": "scored", "when": "stock == 2", "result": "win"}],
        "actions": [
            {
                "id": "bid",
                "params": {"n": stock.copy()},
                "guard": "n != common",
                "effects": [
                    {"set": "stock", "value": "n"},
                    {"set": "common", "value": "stock"},
                    {"add_contribution": "ticks", "value": 1},
                    {"add_reward": 1},
                ],
            },
            {
                "id": "bonus",
                "actors": ["a"],
                "effects": [{"set": "common", "value": 1}, {"add_reward": 3}],
            },
            {"id": "check", "guard": "common == stock", "effects": []},
        ],
    }
    c = compile_model(yaml.safe_dump(source, sort_keys=False))
    # Use the optimized production engine if available, otherwise the frozen baseline.
    engine = (
        Engine(c, reuse_step_inputs=True)
        if "reuse_step_inputs" in Engine.__init__.__annotations__
        else Engine(c)
    )
    choices = [Move(a, "bid", (("n", v),)) for a in ("a", "b") for v in (0, 1, 2)]
    choices.extend(Move(a, "check") for a in ("a", "b"))
    choices.extend(
        [
            Move("a", "bid"),
            Move("a", "bid", (("n", True),)),
            Move("b", "bad"),
            Move("a", "bonus"),
            Move("b", "bonus"),
            Move("ghost", "check"),
        ]
    )
    choices.sort(key=lambda m: (m.actor, m.action, repr(m.params)))
    counts = Counter()
    digest = hashlib.sha256()
    # Shared value, followed by (stock/reward/ledger) rows for 'a' and 'b'.
    initial = (0, (0, 0, 0), (1, 1, 1))
    layer = [(engine.initial, initial)]
    for _ in range(5):
        following = []
        for state, physical in layer:
            for move in choices:
                rowid = 1 if move.actor == "a" else 2
                common, row, args = physical[0], physical[rowid], dict(move.params)
                terminal = any(r[0] == 2 for r in physical[1:])
                guard = None
                after = physical
                if move.actor == "ghost":
                    reason = "UNKNOWN_ACTOR"
                elif move.action == "bad":
                    reason = "UNKNOWN_ACTION"
                elif move.action == "bonus" and move.actor != "a":
                    reason = "ACTOR_RESTRICTED"
                elif move.action == "bid" and (
                    "n" not in args or type(args["n"]) is not int
                ):
                    reason = "PARAMETER"
                elif terminal:
                    reason = "TERMINAL"
                elif move.action == "bonus":
                    guard, reason = True, "OUT_OF_RANGE"
                elif move.action == "check":
                    guard = common == row[0]
                    reason = "ALLOWED" if guard else "GUARD_FALSE"
                else:
                    guard = args["n"] != common
                    if not guard:
                        reason = "GUARD_FALSE"
                    elif max(row[1:]) == 2:
                        reason = "OUT_OF_RANGE"
                    else:
                        reason = "ALLOWED"
                        rows = list(physical)
                        rows[0] = row[0]
                        rows[rowid] = (args["n"], row[1] + 1, row[2] + 1)
                        after = tuple(rows)
                step = engine.step(state, move)
                assert (step.reason, step.allowed, step.guard) == (
                    reason,
                    reason == "ALLOWED",
                    guard,
                )
                for actor, rowid in (("a", 1), ("b", 2)):

                    def snapshot(physical, rowid=rowid):
                        local, reward, ledger = physical[rowid]
                        return {
                            "state": {"stock": local, "common": physical[0]},
                            "contribution": {"ticks": ledger},
                            "reward": reward,
                        }

                    assert engine.snapshot(state, actor) == snapshot(physical)
                    assert engine.snapshot(step.after, actor) == snapshot(after)
                if step.allowed:
                    following.append((step.after, after))
                else:
                    assert not any(e.fired for e in step.effects)
                counts[reason] += 1
                digest.update(json.dumps(asdict(step), sort_keys=True).encode())
                digest.update(b"\n")
        layer = following
    print(
        json.dumps(
            {
                "attempts": sum(counts.values()),
                "reasons": dict(sorted(counts.items())),
                "detailed_steps_sha256": digest.hexdigest(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

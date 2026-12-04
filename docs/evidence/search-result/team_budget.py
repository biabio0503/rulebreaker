"""Public development game, one bounded sweep on a four-player delivery rule."""

import argparse
import json
import os
import resource
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import yaml


def model():
    seats = ["east", "north", "south", "west"]

    def counter(high, **opts):
        return {"type": "int", "min": 0, "max": high, "initial": 0, **opts}

    return yaml.safe_dump(
        {
            "schema_version": 1,
            "id": "team-delivery",
            "actors": seats,
            "setup": {a: {"state": {"lane": i}} for i, a in enumerate(seats)},
            "state": {
                "lane": counter(3),
                "delivered": counter(8),
                "team": counter(32, scope="shared"),
            },
            "reward": {"min": 0, "max": 2, "initial": 0},
            "contribution": {"cargo": {"min": 0, "max": 8, "initial": 0}},
            "actions": [
                {
                    "id": "deliver",
                    "params": {"destination": counter(3)},
                    "guard": "destination == lane and delivered < 8",
                    "effects": [
                        {"set": "delivered", "value": "delivered + 1"},
                        {"set": "team", "value": "team + 1"},
                        {"add_contribution": "cargo", "value": 1},
                    ],
                },
                {"id": "settle", "guard": "team >= 23", "effects": [{"add_reward": 2}]},
            ],
            "invariants": ["reward <= 1"],
            "normal_actions": ["deliver", "settle"],
        },
        sort_keys=False,
    )


def worker(backend, seconds):
    sys.path.insert(0, str(backend))
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

    compiled = compile_model(model())
    request = SemanticRequest.model_validate(
        {
            "mode": "rules",
            "bounds": {
                "depth": 24,
                "states": 12000,
                "seconds": seconds,
                "transitions": 1000000,
            },
        }
    )
    start = perf_counter()
    r = verify_semantic(compiled, request)
    elapsed = perf_counter() - start
    if r.witness:
        delivered = dict.fromkeys(("east", "north", "south", "west"), 0)
        for move in r.witness.moves[:-1]:
            assert move.action == "deliver" and move.params["destination"] == sorted(
                delivered
            ).index(move.actor)
            delivered[move.actor] += 1
        assert max(delivered.values()) <= 8 and sum(delivered.values()) == 23
        assert r.witness.moves[-1].action == "settle"
        assert r.witness.actual is False and r.witness.observed["reward"] == 2
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "elapsed_ms": elapsed * 1000,
        "peak_rss_bytes": rss if sys.platform == "darwin" else rss * 1024,
        "states": r.states,
        "transitions": r.transitions,
        "reason": r.reason,
        "status": r.status,
        "witness_length": len(r.witness.moves) if r.witness else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backends", type=Path, nargs="+")
    parser.add_argument("--seconds", type=float)
    args = parser.parse_args()
    if args.seconds:
        print(json.dumps(worker(args.backends[0].resolve(), args.seconds)))
    else:
        for seconds in (0.25, 0.5, 1, 3):
            for repeat in range(4):
                order = list(enumerate(args.backends))
                for version, b in reversed(order) if repeat % 2 else order:
                    out = subprocess.check_output(
                        [
                            sys.executable,
                            "-I",
                            "-B",
                            __file__,
                            str(b.resolve()),
                            "--seconds",
                            str(seconds),
                        ],
                        env={"PATH": os.defpath, "LANG": "C"},
                    )
                    print(
                        json.dumps(
                            {
                                "version": version,
                                "repeat": repeat,
                                "seconds": seconds,
                                **json.loads(out),
                            }
                        ),
                        flush=True,
                    )

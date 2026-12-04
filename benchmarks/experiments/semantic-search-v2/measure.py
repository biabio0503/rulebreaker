"""Engineering comparison on two public synthetic games; no benchmark truth inputs."""

from __future__ import annotations

import json
import platform
import resource
import statistics
import subprocess
import sys
from collections import deque
from pathlib import Path
from time import perf_counter

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt
from rulebreak.verify.semantic_v2 import (
    SemanticProperty,
    SemanticRequest,
    verify_semantic,
)


def build(branching: bool):
    return compile_model(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "tokens",
                "actors": ["east", "west"],
                "state": {
                    "n": {
                        "type": "int",
                        "initial": 0,
                        "scope": "shared",
                        "min": 0,
                        "max": 6,
                    }
                },
                "reward": {"min": 0, "max": 1, "initial": 0},
                "contribution": {"rounds": {"min": 0, "max": 1, "initial": 0}},
                "actions": [
                    {
                        "id": name,
                        "guard": True if branching else "n < 6",
                        "effects": [{"set": "n", "value": i if branching else "n + 1"}],
                    }
                    for i, name in enumerate(("left", "right"))
                ],
                "normal_actions": [],
                "terminal": "n == 6" if branching else False,
                "endpoint": False,
                "invariants": ["n >= 0"],
            },
            sort_keys=False,
        )
    )


def expanding():
    """Sixteen independent actor-local switches have 2**16 distinct physical positions."""
    keys = ("north", "east", "south", "west")
    return compile_model(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "switches",
                "actors": ["a", "b", "c", "d"],
                "state": {
                    k: {"type": "bool", "initial": False, "scope": "actor"}
                    for k in keys
                },
                "reward": {"initial": 0, "min": 0, "max": 1},
                "contribution": {"rounds": {"initial": 0, "min": 0, "max": 1}},
                "actions": [
                    {
                        "id": "set_" + k,
                        "guard": "not " + k,
                        "effects": [{"set": k, "value": True}],
                    }
                    for k in keys
                ],
                "normal_actions": [],
                "invariants": ["reward == 0"],
            },
            sort_keys=False,
        )
    )


def paths(engine: Engine):
    """Unmerged control visits each distinct prefix, even when successors coincide."""
    pending = deque([(engine.initial, 0)])
    nodes = attempts = 0
    while pending:
        state, depth = pending.popleft()
        nodes += 1
        if engine.invariants(state):
            raise AssertionError("Unexpected invariant failure.")
        if depth >= 8:
            return {
                "status": "BOUNDED_NO_FINDING",
                "visited": nodes,
                "attempts": attempts,
            }
        for move in engine.moves:
            attempts += 1
            step = engine.step(state, move)
            if step.allowed:
                pending.append((step.after, depth + 1))
    return {"status": "PROVEN", "visited": nodes, "attempts": attempts}


def measure(method: str):
    branching = method in {"forced", "scc"}
    compiled = expanding() if method == "budget" else build(branching)
    engine = Engine(compiled)
    start = perf_counter()
    if method == "unmerged":
        result = paths(engine)
    elif method == "forced":
        v1 = run_hunt(engine, Bounds(depth=8))
        result = {
            "status": v1.status,
            "visited": v1.visited,
            "closed_components": sum(
                f.kind == "closed_cycle" for f in v1.progress_findings
            ),
        }
    else:
        req = (
            SemanticRequest(
                mode="intent",
                properties=[SemanticProperty(id="finish", kind="closed_cycle")],
            )
            if branching
            else SemanticRequest(mode="rules")
        )
        req.bounds.depth = 24 if method == "budget" else 8
        req.bounds.seconds = 3
        v2 = verify_semantic(compiled, req)
        result = {"status": v2.status, "visited": v2.states, "attempts": v2.transitions}
        if method == "budget":
            result["stop_reason"] = v2.reason
        if branching:
            result["closed_components"] = sum(
                w.kind == "closed_cycle" for w in v2.findings
            )
    result["wall_ms"] = round(1000 * (perf_counter() - start), 3)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result["process_peak_mib"] = round(
        rss / (1024**2 if sys.platform == "darwin" else 1024), 3
    )
    return result


if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(json.dumps(measure(sys.argv[1])))
    else:
        rows = {}
        for algorithm in ("unmerged", "exact", "forced", "scc", "budget"):
            runs = [
                json.loads(
                    subprocess.check_output(
                        [sys.executable, str(Path(__file__)), algorithm]
                    )
                )
                for _ in range(3)
            ]
            rows[algorithm] = {
                **{
                    k: v
                    for k, v in runs[0].items()
                    if k not in {"wall_ms", "process_peak_mib"}
                },
                "wall_ms_median": statistics.median(r["wall_ms"] for r in runs),
                "process_peak_mib_max": max(r["process_peak_mib"] for r in runs),
            }
        print(
            json.dumps(
                {
                    "python": platform.python_version(),
                    "platform": sys.platform,
                    "independent_processes_per_method": 3,
                    "results": rows,
                },
                indent=2,
            )
        )

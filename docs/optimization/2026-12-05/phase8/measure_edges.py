"""Cross over two frozen backends on an explicit multi-contract development model."""

import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns


def sample():
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_types import SemanticRequest
    from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic

    integer = {"type": "int", "min": 0, "max": 10, "initial": 0}
    model = compile_model(
        json.dumps(
            {
                "schema_version": 1,
                "id": "Pair",
                "actors": ["p", "q"],
                "state": {"x": integer},
                "reward": {"min": 0, "max": 1, "initial": 0},
                "contribution": {"uses": {"min": 0, "max": 1, "initial": 0}},
                "normal_actions": [],
                "actions": [
                    {
                        "id": "step",
                        "guard": "x < 10",
                        "effects": [{"set": "x", "value": "x+1"}],
                    },
                    {"id": "clear", "effects": [{"set": "x", "value": 0}]},
                ],
            }
        )
    )
    # Distinct ranges exercise different antecedents over the same reached pre-state.
    duties = [
        {
            "id": f"range_{i}",
            "action": "step",
            "kind": "transition",
            "when": f"pre_x >= {i}",
            "expect": "post_x == pre_x + 1",
        }
        for i in range(10)
    ]
    duties += [
        {"id": "admit", "kind": "permission", "action": "step", "expect": "x < 10"},
        {
            "id": "contrast",
            "kind": "transition",
            "action": "clear",
            "when": "pre_x == 3",
            "expect": "post_x == 1",
        },
    ]
    request = SemanticRequest.model_validate(
        {"mode": "intent", "properties": duties, "bounds": {"depth": 32, "seconds": 8}}
    )
    start = perf_counter_ns()
    result = verify_semantic(model, request)
    ms = (perf_counter_ns() - start) / 1e6
    assert [w.property_id for w in result.findings] == ["contrast"]
    assert result.search_extent == "exhaustive"
    assert all(replay_semantic_witness(model, request, w) for w in result.findings)
    data = result.model_dump(mode="json")
    return {
        "ms": ms,
        "sha256": hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest(),
        "states": result.states,
        "attempts": result.transitions,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("revisions", nargs="*")
    args = parser.parse_args()
    if args.sample:
        print(json.dumps(sample()))
        return
    if len(args.revisions) != 2:
        parser.error("supply the reference and candidate revisions")
    args.revisions = [
        subprocess.check_output(["git", "rev-parse", rev], text=True).strip()
        for rev in args.revisions
    ]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for rev in args.revisions:
            dest = Path(tmp) / rev
            dest.mkdir()
            archive = subprocess.check_output(["git", "archive", rev, "backend"])
            subprocess.run(["tar", "xf", "-", "-C", dest], input=archive, check=True)
        for i in range(7):
            for rev in args.revisions[:: 1 if i % 2 == 0 else -1]:
                row = json.loads(
                    subprocess.check_output(
                        [sys.executable, str(Path(__file__).resolve()), "--sample"],
                        cwd=tmp,
                        env={
                            **os.environ,
                            "PYTHONPATH": str(Path(tmp) / rev / "backend"),
                        },
                    )
                )
                rows.append({"revision": rev, "repeat": i, **row})
    assert len({r["sha256"] for r in rows}) == 1
    print(
        json.dumps(
            {
                "median_ms": {
                    rev: statistics.median(
                        r["ms"] for r in rows if r["revision"] == rev
                    )
                    for rev in args.revisions
                },
                "rows": rows,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

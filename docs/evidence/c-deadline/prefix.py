"""Trace the baseline's equal-work search order and edge-buffer occupancy."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from measure import MODES, fixture, replace_once, snapshot


def trace(backend):
    sys.path.insert(0, str(backend))
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2 as api

    assert Path(api.__file__).resolve().is_relative_to(backend.resolve())
    c, r = map(compile_model, fixture.documents())
    rows = {}
    for mode in MODES:
        request = api.SemanticRequest.model_validate(
            {
                "mode": "reference",
                "state_observation_mode": mode,
                "reference_policy": {"required": ["permission"]},
                "bounds": {"depth": 24, "seconds": 1, "transitions": 384},
            }
        )
        api.edge_trace = []
        result = api.verify_semantic(c, request, reference=r)
        rows[mode] = api.edge_trace
        assert result.reason == "depth_limit" and result.transitions == 384
        assert [m.action for m in result.witness.moves] == ["advance"] * 23 + ["claim"]
    assert [r[:4] + r[5:] for r in rows["off"]] == [
        r[:4] + r[5:] for r in rows["focused"]
    ]
    assert rows["focused"][369] == [370, 23, 23, "claim", 346, ["permission"]]
    return {
        "columns": [
            "attempt",
            "node",
            "depth",
            "action",
            "buffer_before_step",
            "primary_matches",
        ],
        **rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--worker", type=Path)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(trace(args.worker)))
        return
    with TemporaryDirectory() as tmp:
        backend, rev, _ = snapshot(Path(tmp), "5bad20a")
        path = backend / "rulebreak/verify/semantic_v2.py"
        statement = "                save(matches, node, choice)"
        path.write_text(
            replace_once(
                path.read_text(),
                statement,
                """
                edge_trace.append([attempts, node, depth, choice.candidate.action,
                                   len(observed_edges), [m.property_id for m in matches]])
"""
                + statement,
            )
        )
        raw = subprocess.check_output(
            [sys.executable, __file__, str(args.output), "--worker", str(backend)]
        )
    data = json.loads(raw)
    args.output.write_text(
        json.dumps({"revision": rev, **data}, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()

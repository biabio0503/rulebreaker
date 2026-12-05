"""Counterchecks of the independent scorer using the public three-position graph, outside the panel."""

import json
import subprocess
import sys
from copy import deepcopy

from independent import ROOT, Graph, key
from witness import check_claim, property_map, span_map


def main():
    # Existing public acceptance graph from tests/detection/test_graph_oracle.py (mask=1).
    source = key(
        {
            "schema_version": 1,
            "id": "positions",
            "actors": ["seat"],
            "state": {
                "x": {
                    "type": "int",
                    "min": 0,
                    "max": 18,
                    "initial": 0,
                    "scope": "shared",
                }
            },
            "reward": {"min": 0, "max": 5, "initial": 0},
            "contribution": {"plays": {"min": 0, "max": 5, "initial": 0}},
            "actions": [
                {
                    "id": "edge_0_0",
                    "guard": "x == 0",
                    "effects": [{"set": "x", "value": 0}],
                }
            ],
            "normal_actions": [],
            "terminal": "x == 2",
        }
    )
    properties = [
        {"id": "visit", "kind": "reachability", "expect": "x == 2"},
        {"id": "exit", "kind": "closed_cycle"},
        {"id": "cap", "kind": "invariant", "expect": "x > 0"},
        {
            "id": "must",
            "kind": "permission",
            "action": "edge_0_0",
            "criterion": "precondition",
            "expect": "x > 0",
        },
    ]
    request = {"mode": "intent", "properties": properties}
    out = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(ROOT / "benchmarks/v2/worker.py"),
            str(ROOT / "backend"),
        ],
        input=key({"candidate": source, "request": request}),
        text=True,
        capture_output=True,
        check=True,
    )
    packet = json.loads(out.stdout)
    graph = Graph(json.loads(source))
    ctx = {
        "case": {"target": None},
        "candidate": graph,
        "clean": graph,
        "properties": property_map(graph, properties, "B"),
        "revision": packet["candidate_hash"],
        "contract": properties,
        "spans": span_map(source),
    }
    found = set()
    for w in packet["findings"]:
        checked = check_claim(ctx, w, "fixture")
        assert checked["replayed"] and not checked["matched"], (w, checked)
        wrong = deepcopy(w)
        wrong["actual"] = w["expected"]
        assert not check_claim(ctx, wrong, "fixture")["replayed"]
        if w.get("certificate"):
            wrong = deepcopy(w)
            wrong["certificate"]["digest"] = "0" * 64
            assert not check_claim(ctx, wrong, "fixture")["replayed"]
        found.add(w["property_id"])
    assert found == {p["id"] for p in properties}
    print(
        "Historical one-position closure, lasso, initial invariant and precondition all replay; altered facts/digests rejected."
    )


if __name__ == "__main__":
    main()

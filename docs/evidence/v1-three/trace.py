"""Replay independently certified public words in the selected product revision.

The harness first replays the supplied path and separately observes an ordinary
blind BFS run. Only after that run does the historical evaluator check attribution.
"""

import json
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BENCH = ROOT / "benchmarks"
sys.path.insert(0, str(BENCH))
from oracle import Reference
from run import historical_backend
from score import witness_matches


def compare_case(item):
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine, Move
    from rulebreak.search.hunt import Bounds, Exploration

    ident = item["id"]
    cand = yaml.safe_load((BENCH / "mutations" / f"{ident}.yaml").read_text())
    ref = yaml.safe_load((BENCH / "games" / item["game"] / "model.yaml").read_text())
    ce = Engine(compile_model((BENCH / "mutations" / f"{ident}.yaml").read_text()))
    re = Engine(
        compile_model((BENCH / "games" / item["game"] / "model.yaml").read_text())
    )
    report = item["shortest_accepted"]["report"]
    moves = tuple(
        Move(m["actor"], m["action"], tuple(m["params"].items()))
        for m in report["moves"]
    )
    word = {moves[:i]: i for i in range(len(moves) + 1)}
    ct, rt = ce.replay(moves), re.replay(moves)
    assert all(s.allowed for s in ct.steps)
    cs = [ce.initial] + [s.after for s in ct.steps]
    rs = [re.initial] + [s.after for s in rt.steps]
    visits = {}
    expanded = set()

    class Instrumented(Exploration):
        def observe(self, node):
            super().observe(node)
            if len(node.moves) < self.bounds.depth:
                expanded.add(node.state)
            if node.moves in word:
                i = word[node.moves]
                assert node.state == cs[i]
                visits[i] = True

    result = Instrumented(
        ce, Bounds(depth=8, max_states=12000, timeout_s=3), None
    ).run()
    # The two known-public legacy games alone supply scorer-side truth.
    label = next(
        c
        for c in json.loads(
            (BENCH / "ground_truth/final" / (item["game"] + ".json")).read_bytes()
        )
        if c["id"] == ident
    )
    target, normal = Reference(cand), Reference(ref)

    def matches(row):
        st, ok = target.replay(row["moves"])
        return witness_matches(label, row, target, normal, st, ok)

    def wire(path):
        return [
            {"actor": m.actor, "action": m.action, "params": dict(m.params)}
            for m in path
        ]

    rows = [
        {"kind": "invariant", "rule": key, "moves": wire(path)}
        for key, path in result.violations.items()
    ]
    rows += [
        {
            "kind": f.kind,
            "rule": f.rule,
            "moves": wire(f.moves),
            "loop_start": f.loop_start,
        }
        for f in result.progress_findings
    ]
    for row in rows:
        row["credited"] = matches(row)
    actor = ce.actors[0]
    frames = []
    for i, (left, right) in enumerate(zip(cs, rs, strict=True)):
        c, r = ce.snapshot(left, actor), re.snapshot(right, actor)
        row = report | {"moves": report["moves"][:i]}
        frames.append(
            {
                "prefix": i,
                "choice": None if i == 0 else wire([moves[i - 1]])[0],
                "candidate_allowed": None if i == 0 else ct.steps[i - 1].allowed,
                "reference_allowed": None if i == 0 else rt.steps[i - 1].allowed,
                "candidate_invariants": ce.invariants(left),
                "reference_invariants": re.invariants(right),
                "candidate_terminal": ce.terminal(left, actor),
                "reference_terminal": re.terminal(right, actor),
                "candidate_legal": sum(ce.step(left, m).allowed for m in ce.moves),
                "reference_legal": sum(re.step(right, m).allowed for m in re.moves),
                "different_fields": {
                    k: {"expected": r["state"][k], "actual": v}
                    for k, v in c["state"].items()
                    if v != r["state"][k]
                },
                "exact_bfs_prefix_visited": visits.get(i, False),
                "fixed_scorer_accepts": matches(row),
            }
        )
    assert all(f["exact_bfs_prefix_visited"] for f in frames)
    assert frames[-1]["fixed_scorer_accepts"]
    return {
        "id": ident,
        "registered_check": label["check"],
        "rule": cand["invariants"][int(report["rule"].split(".")[-1])]
        if report["kind"] == "invariant"
        else cand["terminal"],
        "status": result.status,
        "states": result.visited,
        "distinct_deadlocks": sum(
            not all(ce.terminal(state, a) for a in ce.actors)
            and not any(ce.step(state, m).allowed for m in ce.moves)
            for state in expanded
        ),
        "frames": frames,
        "blind_reports": rows,
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        backend, rev = historical_backend(sys.argv[1], Path(tmp))
        sys.path.insert(0, str(backend))
        print(
            json.dumps(
                {
                    "revision": rev,
                    "cases": [
                        compare_case(c)
                        for c in json.loads((HERE / "history.json").read_bytes())[
                            "cases"
                        ]
                    ],
                },
                indent=2,
            )
        )

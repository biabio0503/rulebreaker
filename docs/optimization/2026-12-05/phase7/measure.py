"""Alternate frozen versions on three integrated development models and an attribution word."""

import argparse
import ast
import cProfile
import hashlib
import json
import os
import pstats
import resource
import statistics
import subprocess
import sys
import tempfile
from math import ceil
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "885dd6f"
ARMS = {
    "baseline": [],
    "effects": ["c6724b4"],
    "replay": ["60da279"],
    "causes": ["6f65fed"],
    "priority": ["ca6194e"],
    "no_monitors": [],
    "syntax_cache": [],
}


def digest(packet):
    return hashlib.sha256(
        json.dumps(packet, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def child(instrument):
    import probe
    from rulebreak.api.semantic import CauseInput, causes
    from rulebreak.contracts.review import review_contracts
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.board_types import BoardMove
    from rulebreak.verify.liveness import analyze_liveness
    from rulebreak.verify.resource_inference import analyze_resources
    from rulebreak.verify.semantic_types import SemanticRequest
    from rulebreak.verify.semantic_v2 import (
        replay_semantic_witness,
        semantic_trace_findings,
        verify_semantic,
    )
    from test_contract_review import arena
    from test_integrated_graph import board
    from test_resource_inference import source
    from test_semantic_v2 import game, req

    rows = []
    durations = {}

    def call(key, fn, *args, **kwargs):
        start = perf_counter_ns()
        out = fn(*args, **kwargs)
        durations[key] = (perf_counter_ns() - start) / 1e6
        return out

    profiler = cProfile.Profile() if instrument else None
    for name, text in (
        ("transfer", source()),
        ("siblings", json.dumps(arena(embedded=True))),
        ("junction", json.dumps(board())),
    ):
        durations = {}
        if profiler:
            profiler.enable()
        c = call("compile", compile_model, text)
        request = SemanticRequest(mode="rules", symmetry_inference=True)
        base = call("main", verify_semantic, c, request)
        resources = call("resource", analyze_resources, c, request.bounds)
        review = call("review", review_contracts, c, request, check_risks=True)
        graph = call("graph", analyze_liveness, c, request)
        if profiler:
            profiler.disable()
        public = [base.model_dump(), resources.model_dump(), review.model_dump(), graph]
        assert all(replay_semantic_witness(c, request, w) for w in base.findings)
        rows.append(
            {
                "case": name,
                "ms": durations,
                "semantic_sha256": digest(public),
                "findings": len(base.findings),
                "verified_replays": len(base.findings),
                "states": base.states,
                "transitions": base.transitions,
                "extent": base.search_extent,
            }
        )
    durations = {}
    c = game(
        [
            {"id": "write", "effects": [{"set": "x", "value": 1}]},
            {"id": "idle", "effects": []},
        ]
    )
    request = req({"id": "safety", "kind": "invariant", "expect": "x == 0"})
    moves = [
        BoardMove(actor="first", action=action) for action in ["write"] + ["idle"] * 15
    ]
    (w,) = semantic_trace_findings(c, request, moves, actor="first")
    # Recreate exactly the same public source bytes and revision for the API.
    import yaml

    text = yaml.safe_dump(
        c.model.model_dump(by_alias=True, exclude_unset=True), sort_keys=False
    )
    c = compile_model(text)
    (w,) = semantic_trace_findings(c, request, moves, actor="first")
    api = CauseInput(source=text, contract=request, witness=w, candidate_hash=c.digest)
    results = call(
        "replay_20", lambda: [replay_semantic_witness(c, request, w) for _ in range(20)]
    )
    assert all(results)
    proof = call("cause_api", causes, api)
    rows.append(
        {
            "case": "attribution",
            "ms": durations,
            "semantic_sha256": digest([w.model_dump(), proof.model_dump()]),
            "replayed": len(results),
            "first_violation": w.first_violation_step,
            "final_observation": len(w.moves),
        }
    )
    profile = []
    if profiler:
        keep = {
            "parse_expression",
            "_families",
            "hypotheses",
            "infer",
            "_effects",
            "_commit",
            "verify_semantic",
            "compile_model",
            "review_contracts",
            "ranked_causes",
            "replay_semantic_witness",
            "analyze_resources",
            "analyze_liveness",
        }
        for (file, _, fn), (_, calls, own, total, _) in pstats.Stats(
            profiler
        ).stats.items():
            if fn in keep:
                profile.append([Path(file).name, fn, calls, own * 1000, total * 1000])
    return {
        "rows": rows,
        "searches": probe.searches,
        "profile": profile,
        "rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
    }


def instrument(folder):
    path = folder / "backend/rulebreak/verify/semantic_v2.py"
    s = path.read_text()

    def change(old, new):
        nonlocal s
        assert old in s, old
        s = s.replace(old, new)

    change("import json", "import json\nimport probe")
    change("def verify_semantic(", "@probe.search\ndef verify_semantic(")
    change("    def attach(", "    @probe.attached\n    def attach(")
    change(
        "        inputs_bound = True",
        "        probe.stack[-1][1]['monitor'] = machine.checks\n        inputs_bound = True",
    )
    change(
        "        nstates = 1",
        "        probe.stack[-1][1]['insertions'] += 1\n        nstates = 1",
    )
    change(
        "                    nstates += 1",
        "                    nstates += 1\n                    probe.stack[-1][1]['insertions'] += 1\n                else:\n                    probe.stack[-1][1]['revisits'] += 1",
    )
    change(
        "for b in machine.checks.graph:",
        "for b in probe.duties(machine.checks, 'graph', machine.checks.graph):",
    )
    path.write_text(s)
    path = folder / "backend/rulebreak/verify/semantic_checks.py"
    s = path.read_text().replace(
        "from dataclasses import dataclass",
        "import probe\nfrom dataclasses import dataclass",
    )
    a = s.index("    def state(")
    b = s.index("    def edge(", a)

    def iterate(part, phase):
        assert "for b in self.checks:" in part
        return part.replace(
            "for b in self.checks:",
            f"for b in probe.duties(self, '{phase}', self.checks):",
        )

    path.write_text(s[:a] + iterate(s[a:b], "state") + iterate(s[b:], "edge"))


def stats(values):
    ordered = sorted(values)
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "p95": ordered[ceil(0.95 * len(values)) - 1],
        "p99": ordered[ceil(0.99 * len(values)) - 1],
        "min": min(values),
        "max": max(values),
        "stdev": statistics.stdev(values),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", choices=["plain", "probe"])
    parser.add_argument("--candidate", default="HEAD")
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(child(args.worker == "probe")))
        return
    arms = {**ARMS, "priority_final": [], "combined": None, "instrumented": None}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, patches in arms.items():
            folder = Path(tmp) / name
            folder.mkdir()
            archive = subprocess.check_output(
                [
                    "git",
                    "archive",
                    BASE if patches is not None else args.candidate,
                    "backend",
                ],
                cwd=ROOT,
            )
            subprocess.run(["tar", "xf", "-", "-C", folder], input=archive, check=True)
            for rev in patches or []:
                patch = subprocess.check_output(
                    ["git", "diff", rev + "^", rev, "--", "backend"], cwd=ROOT
                )
                # The priority patch only touches BFS, outside the replay edits.
                subprocess.run(
                    ["patch", "-p1", "--silent"], input=patch, cwd=folder, check=True
                )
            if name == "priority_final":
                # Isolate only retention/BFS methods of the candidate in the base engine.
                rel = "backend/rulebreak/verify/semantic_v2.py"
                path = folder / rel
                before = path.read_text()
                after = subprocess.check_output(
                    ["git", "show", args.candidate + ":" + rel], text=True, cwd=ROOT
                )

                def function(source, name):
                    node = next(
                        n
                        for n in ast.walk(ast.parse(source))
                        if isinstance(n, ast.FunctionDef) and n.name == name
                    )
                    return "".join(
                        source.splitlines(keepends=True)[
                            node.lineno - 1 : node.end_lineno
                        ]
                    )

                for name_ in ["_independent_entries", "verify_semantic"]:
                    before = before.replace(
                        function(before, name_), function(after, name_)
                    )
                before = before.replace(
                    "    def attach(",
                    function(after, "evidence_cost") + "\n    def attach(",
                )
                path.write_text(before)
            if name == "no_monitors":
                path = folder / "backend/rulebreak/verify/semantic_v2.py"
                marker = "        slots = list(world[1])"
                source = path.read_text()
                assert source.count(marker) == 1
                path.write_text(
                    source.replace(
                        marker,
                        "        if not self.checks.checks:\n            return ((cs.after, ()) if cs.allowed else None), []\n"
                        + marker,
                    )
                )
            if name == "syntax_cache":
                path = folder / "backend/rulebreak/dsl/expressions.py"
                source = path.read_text()
                path.write_text(
                    source.replace(
                        "import ast", "import ast\nfrom functools import lru_cache", 1
                    ).replace(
                        "def _syntax(", "@lru_cache(maxsize=256)\ndef _syntax(", 1
                    )
                )
            if name == "instrumented":
                instrument(folder)
        for i in range(args.runs):
            order = list(arms)
            order = order[i % len(order) :] + order[: i % len(order)]
            if i % 2:
                order.reverse()
            for name in order:
                path = os.pathsep.join(
                    map(str, (Path(tmp) / name / "backend", HERE, ROOT / "tests"))
                )
                result = subprocess.check_output(
                    [
                        sys.executable,
                        __file__,
                        "--worker",
                        "probe" if name == "instrumented" else "plain",
                    ],
                    cwd=tmp,
                    env={**os.environ, "PYTHONPATH": path, "PYTHONHASHSEED": "0"},
                )
                rows.append({"arm": name, "repeat": i, **json.loads(result)})
    summary = {}
    for name in arms:
        group = [r for r in rows if r["arm"] == name]
        summary[name] = {
            "suite_ms": stats(
                [sum(sum(c["ms"].values()) for c in r["rows"][:3]) for r in group]
            ),
            "rss_peak_mib": max(r["rss_bytes"] for r in group) / 2**20,
            "attribution_ms": {
                key: stats([r["rows"][3]["ms"][key] for r in group])
                for key in ("replay_20", "cause_api")
            },
        }
    out = {
        "base": BASE,
        "candidate": subprocess.check_output(
            ["git", "rev-parse", args.candidate], text=True
        ).strip(),
        "arms": arms,
        "summary": summary,
        "rows": rows,
    }
    args.out.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    reference = [r["semantic_sha256"] for r in rows[0]["rows"]]
    assert all([c["semantic_sha256"] for c in r["rows"]] == reference for r in rows)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

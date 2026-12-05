"""Exercise all eight combinations of the three opt-in operations on fixed development models."""

import cProfile
import gzip
import itertools
import json
import pstats
import resource
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]


def worker(flags):
    sys.path.insert(0, str(ROOT / "tests"))
    from rulebreak.contracts.review import review_contracts
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.liveness import analyze_liveness
    from rulebreak.verify.resource_inference import analyze_resources
    from rulebreak.verify.semantic_types import SemanticRequest
    from rulebreak.verify.semantic_v2 import verify_semantic
    from test_contract_review import arena
    from test_integrated_graph import board
    from test_resource_inference import source

    rows = []
    for key, text in [
        ("transfer", source()),
        ("siblings", json.dumps(arena(embedded=True))),
        ("junction", json.dumps(board())),
    ]:
        start = perf_counter()
        c = compile_model(text)
        req = SemanticRequest(mode="rules", symmetry_inference=True)
        base = verify_semantic(c, req)
        row = {
            "case": key,
            "findings": [w.model_dump(mode="json") for w in base.findings],
            "states": base.states,
            "transitions": base.transitions,
            "reason": base.reason,
        }
        if flags[0]:
            report = analyze_resources(c, req.bounds)
            row["resource"] = {
                "relations": len(report.relations),
                "properties": sum(len(r.checked_actions) for r in report.relations),
                "risks": [w.witness.property_id for w in report.warnings],
                "states": report.states,
                "attempts": report.transitions,
            }
            if key == "transfer":
                assert len(report.warnings) == 1
        if flags[1]:
            review = review_contracts(c, req, check_risks=True)
            row["contracts"] = {
                "suggestions": [s.token for s in review.suggestions],
                "risk_findings": len(review.risk_check.findings)
                if review.risk_check
                else 0,
                "states": review.risk_check.states if review.risk_check else 0,
            }
            if key == "siblings":
                assert len(review.suggestions) == 1
        if flags[2]:
            graph = analyze_liveness(c, req)
            row["graph"] = {
                "states": graph["states"],
                "attempts": graph["attempts"],
                "complete": graph["graph_complete"],
                "closed_scc": len(graph.get("closed_nonterminal_components", [])),
            }
            if key == "junction":
                assert len(graph["closed_nonterminal_components"]) == 1
        rows.append({**row, "elapsed_ms": (perf_counter() - start) * 1000})
    return {
        "rows": rows,
        "rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def main():
    if len(sys.argv) > 1:
        print(json.dumps(worker(tuple(int(c) for c in sys.argv[1]))))
        return
    runs = []
    arms = list(itertools.product("01", repeat=3))
    for rep in range(3):
        for bits in arms if rep % 2 == 0 else reversed(arms):
            arm = "".join(bits)
            out = subprocess.check_output([sys.executable, __file__, arm])
            runs.append({"repeat": rep, "arm": arm, **json.loads(out)})
    (HERE / "ablation-raw.json.gz").write_bytes(
        gzip.compress(json.dumps(runs).encode(), mtime=0)
    )
    reference = runs[7]["rows"]
    summary = {}
    for arm in sorted({r["arm"] for r in runs}):
        group = [r for r in runs if r["arm"] == arm]
        for run in group:
            for row, full in zip(run["rows"], reference, strict=True):
                assert all(v == full[k] for k, v in row.items() if k != "elapsed_ms")
        summary[arm] = {
            "models": len(reference),
            "repeats": len(group),
            "median_total_ms": statistics.median(
                sum(x["elapsed_ms"] for x in r["rows"]) for r in group
            ),
            "peak_rss_bytes": max(r["rss_bytes"] for r in group),
            "outcomes": [
                {k: v for k, v in row.items() if k not in {"elapsed_ms", "findings"}}
                | {"main_findings": len(row["findings"])}
                for row in group[0]["rows"]
            ],
        }
    (HERE / "ablation.json").write_text(json.dumps(summary, indent=2) + "\n")
    p = cProfile.Profile()
    p.runcall(worker, (1, 1, 1))
    names = {
        "compile_model",
        "_families",
        "analyze_resources",
        "infer",
        "review_contracts",
        "static_coverage",
        "analyze_liveness",
        "_describe",
        "ranked_causes",
        "verify_semantic",
        "build_contract_coverage",
        "action_role_pairs",
    }
    rows = [
        {
            "module": Path(f).name,
            "function": n,
            "calls": calls,
            "exclusive_ms": 1000 * own,
            "inclusive_ms": 1000 * total,
        }
        for (f, _, n), (_, calls, own, total, _) in pstats.Stats(p).stats.items()
        if n in names
    ]
    (HERE / "profile.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()

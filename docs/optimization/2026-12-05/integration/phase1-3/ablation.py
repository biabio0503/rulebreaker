"""Eight experimental configurations on the same two finite synthetic boards."""

import cProfile
import gzip
import itertools
import json
import pstats
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def sample(normal):
    counter = {"min": 0, "max": 2, "initial": 0}
    actions = [
        {
            "id": name,
            "guard": "fuel > 0" if normal or index < 2 else True,
            "effects": [{"set": "latched", "value": True}],
        }
        for index, name in enumerate(("lift", "press", "slide"))
    ]
    model = {
        "schema_version": 1,
        "id": "fixture",
        "actors": ["p"],
        "state": {
            "fuel": {"type": "int", **counter},
            "latched": {"type": "bool", "initial": False},
        },
        "contribution": {"score": counter},
        "reward": counter,
        "actions": actions,
        "normal_actions": [],
    }
    duties = [
        {"id": "safety", "kind": "invariant", "expect": "not latched"},
        {
            "id": "unused",
            "kind": "permission",
            "action": "lift",
            "when": "fuel > 1",
            "expect": True,
        },
    ]
    return json.dumps(model), duties


def collect(cause, symmetry, coverage):
    from contextlib import ExitStack

    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2 as verify
    from rulebreak.verify.cause_analysis import analyze_causes
    from rulebreak.verify.semantic_checks import Checks
    from rulebreak.verify.semantic_types import SemanticRequest

    rows = []
    with ExitStack() as scope:
        if not cause:
            scope.enter_context(
                patch.object(verify, "ranked_causes", verify.direct_causes)
            )
        if not coverage:
            scope.enter_context(
                patch.object(Checks, "observe_search", return_value=None)
            )
        for normal in (False, True):
            text, duties = sample(normal)
            request = SemanticRequest.model_validate(
                {"mode": "intent", "properties": duties, "symmetry_inference": symmetry}
            )
            start = time.perf_counter_ns()
            model = compile_model(text)
            result = verify.verify_semantic(model, request)
            found = time.perf_counter_ns()
            detail = (
                [
                    analyze_causes(model, request, w).model_dump(mode="json")
                    for w in result.findings
                ]
                if cause
                else []
            )
            end = time.perf_counter_ns()
            confirmed = [w for w in result.findings if w.certainty == "CONFIRMED"]
            risks = [w for w in result.findings if w.certainty == "POTENTIAL_RISK"]
            assert [w.property_id for w in confirmed] == ([] if normal else ["safety"])
            assert len(risks) == int(symmetry and not normal)
            assert all(w.moves[-1].action == "slide" for w in confirmed + risks)
            assert all(
                verify.replay_semantic_witness(model, request, w)
                for w in result.findings
            )
            if coverage:
                report = result.contract_coverage
                assert report.dynamic["unused"].status == "vacuous"
                assert report.dynamic["safety"].status == (
                    "exercised" if normal else "violated"
                )
            rows.append(
                {
                    "normal": normal,
                    "verify_ms": (found - start) / 1e6,
                    "detail_ms": (end - found) / 1e6,
                    "result": result.model_dump(mode="json"),
                    "details": detail,
                }
            )
    return {"rows": rows, "rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def main():
    if len(sys.argv) == 4:
        print(json.dumps(collect(*(bool(int(x)) for x in sys.argv[1:]))))
        return
    runs = []
    for rep in range(3):
        arms = list(itertools.product(range(2), repeat=3))
        for flags in arms if rep % 2 == 0 else reversed(arms):
            result = subprocess.check_output(
                [sys.executable, __file__, *map(str, flags)]
            )
            runs.append(
                {
                    "cause": flags[0],
                    "symmetry": flags[1],
                    "coverage": flags[2],
                    "repeat": rep + 1,
                    **json.loads(result),
                }
            )
    with gzip.open(HERE / "ablation-raw.json.gz", "wt") as stream:
        json.dump(runs, stream)
    summaries = []
    for flags in itertools.product(range(2), repeat=3):
        matched = [
            r
            for r in runs
            if tuple(r[k] for k in ("cause", "symmetry", "coverage")) == flags
        ]
        rows = [x for r in matched for x in r["rows"]]
        summaries.append(
            {
                "cause": flags[0],
                "symmetry": flags[1],
                "coverage": flags[2],
                "models": 2,
                "repeats": 3,
                "per_repeat_confirmed": 1,
                "per_repeat_risks": sum(
                    w["certainty"] == "POTENTIAL_RISK"
                    for x in matched[0]["rows"]
                    for w in x["result"]["findings"]
                ),
                "normal_confirmed": 0,
                "normal_risks": 0,
                "coverage_status_checks_per_repeat": 4 if flags[2] else None,
                "verification_median_ms": statistics.median(
                    x["verify_ms"] for x in rows
                ),
                "on_demand_median_ms": statistics.median(x["detail_ms"] for x in rows)
                if flags[0]
                else None,
                "max_rss_bytes": max(r["rss"] for r in matched),
            }
        )
    (HERE / "ablation.json").write_text(json.dumps(summaries, indent=2) + "\n")
    profiler = cProfile.Profile()
    profiler.runcall(collect, True, True, True)
    functions = {
        "compile_model",
        "_families",
        "build_contract_coverage",
        "static_coverage",
        "analyze_causes",
        "ranked_causes",
        "verify_semantic",
        "step",
    }
    result = [
        {
            "file": Path(file).name,
            "line": line,
            "name": name,
            "calls": calls,
            "exclusive_ms": 1000 * own,
            "inclusive_ms": 1000 * total,
        }
        for (file, line, name), (_, calls, own, total, _) in pstats.Stats(
            profiler
        ).stats.items()
        if name in functions
    ]
    (HERE / "profile.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()

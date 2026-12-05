"""Run a single anonymous synthetic model under the official worker read fence."""

import argparse
import importlib
import json
import resource
import runpy
import sys
import time
from pathlib import Path


def rss_bytes():
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024


def path_of(location):
    if location.side != "candidate":
        raise ValueError("non-candidate cause location")
    return list(location.path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, required=True)
    parser.add_argument("--fence", type=Path, required=True)
    parser.add_argument("--analyzer")
    args = parser.parse_args()
    backend = args.backend.resolve()
    restrict_reads = runpy.run_path(str(args.fence))["restrict_reads"]
    sys.path.insert(0, str(backend))
    restrict_reads(backend)
    import yaml
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine
    from rulebreak.patch.scenarios import GoldenCase, evaluate_goldens
    from rulebreak.verify.semantic_types import SemanticRequest
    from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic

    packet = json.load(sys.stdin)
    if set(packet) != {"model", "request", "goldens"}:
        raise ValueError("unexpected input fields")
    actor = packet["model"]["actors"][0]
    model = compile_model(yaml.safe_dump(packet["model"], sort_keys=False))
    request = SemanticRequest.model_validate(packet["request"])
    goldens = tuple(GoldenCase.from_data(g, actor) for g in packet["goldens"])
    protection = evaluate_goldens(Engine(model), goldens)
    if not all(g.passed for g in protection):
        raise ValueError("source model failed a supplied protection")
    result = verify_semantic(model, request)
    rows = []
    for witness in result.findings:
        data = {
            "target_id": witness.property_id,
            "certainty": witness.certainty,
            "basis": witness.basis,
            "moves": [m.model_dump() for m in witness.moves],
            "first_violation_step": witness.first_violation_step,
            "product_replay": replay_semantic_witness(model, request, witness),
            "baseline_candidates": [
                path_of(p) for p in witness.causes if p.side == "candidate"
            ],
            "minimal_sets": None,
        }
        if args.analyzer and witness.certainty == "CONFIRMED":
            before_rss = rss_bytes()
            started = time.perf_counter_ns()
            try:
                module, name = args.analyzer.split(":")
                analyzer = getattr(importlib.import_module(module), name)
                measured = analyzer(model, request, witness, goldens)
                data.update(
                    minimal_sets=[
                        [path_of(p) for p in group] for group in measured.minimal_sets
                    ],
                    candidates=[path_of(p) for p in measured.candidates],
                    complete=measured.complete,
                    scope=measured.scope,
                    interventions_tested=measured.interventions_tested,
                    protected_checked=measured.protected_checked,
                    interventions=[
                        group.model_dump(mode="json")
                        for group in measured.interventions
                    ],
                )
            except (
                ValueError,
                TypeError,
                AttributeError,
                ImportError,
                RuntimeError,
                KeyError,
            ) as exc:
                data["analyzer_error"] = f"{type(exc).__name__}: {exc}"
            data["analysis_ms"] = (time.perf_counter_ns() - started) / 1_000_000
            data["peak_rss_bytes"] = rss_bytes()
            data["peak_rss_growth_bytes"] = data["peak_rss_bytes"] - before_rss
        rows.append(data)
    print(
        json.dumps(
            {
                "model_digest": model.digest,
                "status": result.status,
                "extent": result.search_extent,
                "states": result.states,
                "transitions": result.transitions,
                "peak_rss_bytes": rss_bytes(),
                "supplied_goldens_pass": len(protection),
                "findings": rows,
            }
        )
    )


if __name__ == "__main__":
    main()

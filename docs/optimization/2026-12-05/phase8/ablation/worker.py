"""Run anonymous development models with the requested product operations."""

import json
import resource
import sys
from contextlib import ExitStack
from time import perf_counter_ns
from unittest.mock import patch


def run(enabled, inputs):
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2 as verify
    from rulebreak.verify.board_types import BoardMove
    from rulebreak.verify.semantic_checks import Checks
    from rulebreak.verify.semantic_types import SemanticRequest

    if "cause" in enabled:
        from rulebreak.verify.cause_analysis import analyze_causes
    if "resource" in enabled:
        from rulebreak.verify.resource_inference import analyze_resources
    if "review" in enabled:
        from rulebreak.contracts.review import adopt_contract, review_contracts
    if "graph" in enabled:
        from rulebreak.verify.liveness import analyze_liveness

    rows = {}
    times = {}

    def call(operation, func, *args, **kwargs):
        tick = perf_counter_ns()
        result = func(*args, **kwargs)
        times[operation] = times.get(operation, 0) + (perf_counter_ns() - tick) / 1e6
        return result

    def packet(c, request, witness):
        return {
            "id": witness.property_id,
            "certainty": witness.certainty,
            "moves": [m.model_dump() for m in witness.moves],
            "first": witness.first_violation_step,
            "expected": witness.expected,
            "actual": witness.actual,
            "sources": [s.path for s in witness.causes],
            "replayed": verify.replay_semantic_witness(c, request, witness),
        }

    with ExitStack() as stack:
        if "cause" not in enabled and hasattr(verify, "ranked_causes"):
            stack.enter_context(
                patch.object(verify, "ranked_causes", verify.direct_causes)
            )
        if "coverage" not in enabled and hasattr(Checks, "observe_search"):
            stack.enter_context(
                patch.object(Checks, "observe_search", return_value=None)
            )
        for name, entry in inputs.items():
            props = entry["properties"]
            req_data = {"mode": "intent" if props else "rules", "properties": props}
            if "symmetry" in enabled:
                req_data["symmetry_inference"] = True
            request = SemanticRequest.model_validate(req_data)
            model = call("compile", compile_model, json.dumps(entry["model"]))
            result = call("main", verify.verify_semantic, model, request)
            row = {
                "model": model.digest,
                "states": result.states,
                "transitions": result.transitions,
                "reason": result.reason,
                "extent": result.search_extent,
                "status": result.status,
                "witnesses": [packet(model, request, w) for w in result.findings],
            }
            if "coverage" in enabled and props:
                row["coverage"] = {
                    key: duty.model_dump()
                    for key, duty in result.contract_coverage.dynamic.items()
                }
            if name == "grounded":
                moves = [
                    BoardMove(actor="p", action="choose", params={"variant": b})
                    for b in (False, True)
                ]
                (w,) = call(
                    "trace", verify.semantic_trace_findings, model, request, moves
                )
                row["grounded"] = packet(model, request, w)
            if name == "writer" and "cause" in enabled:
                proof = call("cause", analyze_causes, model, request, result.witness)
                row["cause"] = proof.model_dump()
            if name == "exchange" and "resource" in enabled:
                report = call("resource", analyze_resources, model, request.bounds)
                row["resource"] = [
                    {
                        "weights": report.relations[w.relation].weights,
                        "difference": w.difference,
                        "support": report.relations[w.relation].reached_preserving,
                        "witness": packet(model, report.replay_request, w.witness),
                    }
                    for w in report.warnings
                ]
            if name == "family" and "review" in enabled:
                review = call(
                    "review", review_contracts, model, request, check_risks=True
                )
                suggestions = []
                for s in review.suggestions:
                    adopted = call(
                        "adopt",
                        adopt_contract,
                        model,
                        request,
                        s.token,
                        "Same unit in both actions.",
                    )
                    after = call(
                        "adopted_check", verify.verify_semantic, model, adopted.contract
                    )
                    suggestions.append(
                        {
                            "action": s.proposed.action,
                            "risks": [
                                packet(model, review.risk_check.request, w)
                                for w in review.risk_check.findings
                            ],
                            "adopted": [
                                packet(model, adopted.contract, w)
                                for w in after.findings
                                if w.property_id == s.proposed.id
                            ],
                        }
                    )
                row["review"] = suggestions
            if name == "junction" and "graph" in enabled:
                graph = call("graph", analyze_liveness, model, request, ["place == 2"])
                row["graph"] = {
                    "closed": [
                        s["enabled_actions"]
                        for s in graph["closed_nonterminal_components"]
                    ],
                    "targets": graph["targets"],
                    "complete": graph["graph_complete"],
                    "states": graph["states"],
                    "attempts": graph["attempts"],
                }
            rows[name] = row
    return {
        "rows": rows,
        "ms": times,
        "rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1048576 if sys.platform == "darwin" else 1024),
    }


if __name__ == "__main__":
    print(json.dumps(run(set(sys.argv[1:]), json.load(sys.stdin))))

"""Blind optional analyses. Only the anonymous candidate and its mode request enter stdin."""

import json
import resource
import runpy
import sys
from pathlib import Path
from time import perf_counter


def emit(key, value):
    # Complete messages survive a wall timeout on a later on-demand analysis.
    print(
        json.dumps([key, value], separators=(",", ":"), ensure_ascii=False), flush=True
    )


def main():
    backend, fence_path = (Path(p).resolve() for p in sys.argv[1:3])
    operation = sys.argv[3]
    restrict = runpy.run_path(str(fence_path))["restrict_reads"]
    sys.path.insert(0, str(backend))
    restrict(backend)
    payload = json.load(sys.stdin)
    if set(payload) != {"candidate", "request"}:
        raise ValueError("Unexpected worker input")
    start = perf_counter()

    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_types import SemanticRequest
    from rulebreak.verify.semantic_v2 import verify_semantic

    if not Path(sys.modules["rulebreak.dsl.compiler"].__file__).is_relative_to(backend):
        raise RuntimeError("Wrong product revision")
    model = compile_model(payload["candidate"])
    req = SemanticRequest.model_validate(payload["request"])
    if operation == "e1":
        from rulebreak.contracts.review import review_contracts
        from rulebreak.verify.liveness import analyze_liveness
        from rulebreak.verify.resource_inference import analyze_resources

        sym = req.model_copy(update={"symmetry_inference": True})
        emit("symmetry", verify_semantic(model, sym).model_dump(mode="json"))
        emit("resource", analyze_resources(model, req.bounds).model_dump(mode="json"))
        emit("graph", analyze_liveness(model, req))
        emit(
            "review",
            review_contracts(model, req, check_risks=True).model_dump(mode="json"),
        )
    elif operation == "cause":
        from rulebreak.verify.cause_analysis import analyze_causes

        base = verify_semantic(model, req)
        emit("recomputed_findings", [w.model_dump(mode="json") for w in base.findings])
        for i, finding in enumerate(base.findings):
            if finding.certainty == "CONFIRMED":
                proof = analyze_causes(model, req, finding)
                emit(
                    "analysis", {"index": i, "analysis": proof.model_dump(mode="json")}
                )
    else:
        raise ValueError("Unknown operation")
    emit("elapsed_ms", round(1000 * (perf_counter() - start), 3))
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    emit("rss_bytes", rss if sys.platform == "darwin" else rss * 1024)


if __name__ == "__main__":
    main()

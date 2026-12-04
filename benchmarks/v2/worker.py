"""Product process. Accept only anonymized inputs through stdin."""

import json
import resource
import runpy
import sys
import time
from dataclasses import asdict
from pathlib import Path


def main():
    backend = Path(sys.argv[1]).resolve()
    fence = runpy.run_path(str(Path(__file__).resolve().parents[1] / "worker.py"))[
        "restrict_reads"
    ]
    sys.path.insert(0, str(backend))
    fence(backend)
    payload = json.load(sys.stdin)
    started = time.monotonic()
    if set(payload) == {"text"}:
        from rulebreak.drafts.templates import draft_text

        print(json.dumps(asdict(draft_text(payload["text"])), ensure_ascii=False))
        return
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

    request = SemanticRequest.model_validate(payload["request"])
    keys = {"candidate", "request"} | (
        {"reference"} if request.mode == "reference" else set()
    )
    if "repair" in payload:
        keys.add("repair")
    if set(payload) != keys:
        raise ValueError("Unexpected worker input")
    model = compile_model(payload["candidate"])
    ref = compile_model(payload["reference"]) if request.mode == "reference" else None
    if payload.get("repair"):
        from rulebreak.patch.semantic_v2 import repair_semantic

        result = asdict(repair_semantic(model, request, reference=ref))
    else:
        result = verify_semantic(model, request, reference=ref).model_dump(mode="json")
    result["elapsed_ms"] = round(1000 * (time.monotonic() - started), 3)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result["rss_bytes"] = rss if sys.platform == "darwin" else rss * 1024
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()

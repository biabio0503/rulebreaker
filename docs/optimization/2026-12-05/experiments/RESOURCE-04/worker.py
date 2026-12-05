"""Read a single anonymous model and budgets over stdin after installing the product fence."""

import json
import resource
import runpy
import sys
import time
from pathlib import Path

backend = Path(sys.argv[1]).resolve()
fence = runpy.run_path(sys.argv[2])["restrict_reads"]
sys.path.insert(0, str(backend))
fence(backend)
payload = json.load(sys.stdin)
start = time.monotonic()
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.resource_inference import analyze_resources
from rulebreak.verify.semantic_types import SemanticBounds

report = analyze_resources(
    compile_model(payload["candidate"]),
    SemanticBounds(**payload["bounds"]),
    strategy=payload["strategy"],
)
result = report.model_dump(mode="json")
result["elapsed_ms"] = 1000 * (time.monotonic() - start)
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
result["rss_bytes"] = rss if sys.platform == "darwin" else rss * 1024
print(json.dumps(result, ensure_ascii=False))

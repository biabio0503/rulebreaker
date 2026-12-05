"""Anonymous model worker for the registered symmetry ablations."""

import json
import resource
import runpy
import sys
from pathlib import Path
from time import perf_counter

backend = Path(sys.argv[1]).resolve()
strategy = sys.argv[2]
fence = runpy.run_path(str(backend.parent / "benchmarks" / "worker.py"))["restrict_reads"]
sys.path.insert(0, str(backend))
fence(backend)
t0 = perf_counter()
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

model = compile_model(sys.stdin.read())
request = {"mode":"rules","bounds":{"depth":24,"states":12000,"transitions":1000000,"seconds":3}}
families = []
if strategy == "off":
    result = verify_semantic(model, SemanticRequest.model_validate(request))
else:
    from rulebreak.verify.symmetry import symmetry_families

    request["symmetry_inference"] = True
    result = verify_semantic(model, SemanticRequest.model_validate(request), symmetry_strategy=strategy)
    families = symmetry_families(model, strategy)
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps({"result":result.model_dump(mode="json"),"families":families,
                  "worker_ms":round((perf_counter()-t0)*1000,3),
                  "rss_mib":rss/(1024**2 if sys.platform=="darwin" else 1024)}))

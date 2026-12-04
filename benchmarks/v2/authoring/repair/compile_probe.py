"""Compiler compatibility only. Receives the same anonymous documents as the worker."""

import json
import runpy
import sys
from pathlib import Path

backend = Path(sys.argv[1]).resolve()
fence = runpy.run_path(str(Path(__file__).resolve().parents[3] / "worker.py"))[
    "restrict_reads"
]
sys.path.insert(0, str(backend))
fence(backend)

from rulebreak.dsl.compiler import CompileError, compile_model

out = []
for source in json.load(sys.stdin):
    try:
        compile_model(source)
    except CompileError as exc:
        out.append(type(exc).__name__)
    else:
        out.append("compiled")
print(json.dumps(out))

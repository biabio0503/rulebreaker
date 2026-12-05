"""Measure the same local family classification with and without duplicate model copies."""

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

from ablation import sample

HERE = Path(__file__).resolve().parent


def worker():
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.symmetry import symmetry_families

    model = compile_model(sample(False)[0])
    start = time.perf_counter_ns()
    for _ in range(100):
        groups = symmetry_families(model)
    print(
        json.dumps(
            {
                "groups": groups,
                "ms_per_classification": (time.perf_counter_ns() - start) / 1e8,
            }
        )
    )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        worker()
    else:
        rows = []
        for rep in range(5):
            for tree in sys.argv[1:] if rep % 2 == 0 else sys.argv[:0:-1]:
                env = os.environ | {"PYTHONPATH": str(Path(tree).resolve() / "backend")}
                result = json.loads(
                    subprocess.check_output([sys.executable, __file__], env=env)
                )
                assert result["groups"] == [["lift", "press", "slide"]]
                rows.append(
                    {"repeat": rep + 1, "tree": Path(tree).resolve().name, **result}
                )
        print(
            json.dumps(
                {
                    "rows": rows,
                    "median_ms": {
                        k: statistics.median(
                            r["ms_per_classification"] for r in rows if r["tree"] == k
                        )
                        for k in sorted({r["tree"] for r in rows})
                    },
                },
                indent=2,
            )
        )

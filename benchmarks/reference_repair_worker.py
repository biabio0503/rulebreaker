"""Measure actual reference-guided repair with anonymous rules and public initial snapshots."""

import json
import runpy
import sys
import time
from dataclasses import asdict
from pathlib import Path


def main():
    fence = runpy.run_path(str(Path(__file__).with_name("worker.py")))["restrict_reads"]
    backend = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(backend))
    fence(backend)
    data = json.load(sys.stdin)
    if set(data) != {"candidate", "reference"} or any(
        type(x) is not str for x in data.values()
    ):
        raise ValueError("Expected two anonymous YAML documents")
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine
    from rulebreak.patch import GoldenCase
    from rulebreak.patch.compared import repair_against
    from rulebreak.verify.board import BoardRequest, verify_board

    start = time.perf_counter()
    c, r = compile_model(data["candidate"]), compile_model(data["reference"])
    engine = Engine(c)
    goldens = []
    for a in engine.actors:
        s = engine.snapshot(engine.initial, a)
        goldens.append(
            GoldenCase(
                "initial_" + a,
                a,
                (),
                (),
                s["reward"],
                tuple(sorted(s["contribution"].items())),
                tuple(sorted(s["state"].items())),
            )
        )
    req = BoardRequest.model_validate(
        {"mode": "reference", "bounds": {"depth": 8, "states": 12000, "seconds": 3.0}}
    )
    before = verify_board(c, req, reference=r)
    result = repair_against(c, r, req, tuple(goldens))
    out = {
        "baseline": before.model_dump(),
        "digest": c.digest,
        "reference_hash": r.digest,
        "status": result.status,
        "attempted": result.attempted,
        "initial_goldens": len(goldens),
        "elapsed_ms": round((time.perf_counter() - start) * 1000, 3),
        "candidates": [
            {
                "source": p.source,
                "digest": p.digest,
                "edits": [asdict(e) for e in p.edits],
                "progress_moves": p.progress_moves,
                "protected_steps": p.protected_steps,
                "states": p.visited,
            }
            for p in result.candidates
        ],
    }
    print(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()

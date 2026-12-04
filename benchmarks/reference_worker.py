"""Read exactly two anonymous YAML strings, then execute the RuleBreak reference verifier."""

import json
import resource
import runpy
import sys
import time
from pathlib import Path


def main():
    # Load only the capability fence, before importing any product code.
    fence = runpy.run_path(str(Path(__file__).with_name("worker.py")))["restrict_reads"]
    backend = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(backend))
    fence(backend)
    payload = json.load(sys.stdin)
    if set(payload) != {"reference", "candidate"} or any(
        type(v) is not str for v in payload.values()
    ):
        raise ValueError("Exactly two anonymous YAML inputs are required.")
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine, Move
    from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board

    started = time.perf_counter()
    c, r = (compile_model(payload[k]) for k in ("candidate", "reference"))
    req = BoardRequest.model_validate(
        {"mode": "reference", "bounds": {"depth": 8, "states": 12000, "seconds": 3.0}}
    )
    result = verify_board(c, req, reference=r)
    out = result.model_dump(mode="json")
    out["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
    if result.witness:
        out["replayed"] = replay_board_witness(c, req, result.witness, reference=r)
        out["traces"] = {}
        for key, compiled, moves in (
            ("candidate", c, result.witness.moves),
            ("reference", r, result.witness.reference_moves),
        ):
            engine = Engine(compiled)
            trace = engine.replay(
                Move(m.actor, m.action, tuple(m.params.items())) for m in moves
            )
            frames = []
            for state in (engine.initial, *(s.after for s in trace.steps)):
                positions = {}
                for a in engine.actors:
                    s = engine.snapshot(state, a)
                    positions[a] = {
                        **s["state"],
                        **s["contribution"],
                        "reward": s["reward"],
                    }
                frames.append(
                    {
                        "positions": positions,
                        "terminal": {
                            a: engine.terminal(state, a) for a in engine.actors
                        },
                    }
                )
            out["traces"][key] = {
                "frames": frames,
                "allowed": [s.allowed for s in trace.steps],
            }
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    out["rss_bytes"] = rss if sys.platform == "darwin" else rss * 1024
    print(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()

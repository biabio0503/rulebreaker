"""One anonymous YAML policy on stdin, actual product results on stdout.

The driver runs this file in a new isolated interpreter and an empty working
directory. Keep this adapter free of benchmark imports, identifiers and answers.
"""

import json
import resource
import sys
import time
from pathlib import Path


def restrict_reads(backend):
    """Permit only engine and interpreter/library reads after startup."""
    roots = (backend, Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve())

    def audit(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)):
            p = Path(args[0]).resolve()
            if not any(p.is_relative_to(root) for root in roots):
                raise PermissionError("Worker input boundary")
        if event in {
            "subprocess.Popen",
            "socket.connect",
            "os.system",
            "os.listdir",
            "os.scandir",
        }:
            if event.startswith("os.") and event != "os.system":
                if not args or not isinstance(args[0], str):
                    raise PermissionError("Directory boundary")
                p = Path(args[0]).resolve()
                if any(p.is_relative_to(root) for root in roots):
                    return
            raise PermissionError("Worker capability boundary")

    sys.addaudithook(audit)


def analyze(source, backend):
    # The fence precedes all product imports.
    sys.path.insert(0, str(backend))
    restrict_reads(backend)
    from rulebreak.dsl.compiler import CompileError, compile_model
    from rulebreak.engine import Engine
    from rulebreak.patch import GoldenCase, synthesize
    from rulebreak.search import Bounds, run_hunt
    from rulebreak.worker.manager import ENGINE_VERSION

    def wire(moves):
        return [
            {"action": m.action, "actor": m.actor, "params": dict(m.params)}
            for m in moves
        ]

    started = time.perf_counter()
    try:
        compiled = compile_model(source)
    except CompileError as exc:
        return {
            "status": "UNSUPPORTED",
            "error": exc.diagnostic(),
            "elapsed_ms": (time.perf_counter() - started) * 1000,
        }
    engine = Engine(compiled)
    bounds = Bounds(depth=8, max_states=12000, timeout_s=3)
    hunt = run_hunt(engine, bounds)
    elapsed = (time.perf_counter() - started) * 1000
    reports = []
    for rule, word in hunt.violations.items():
        reports.append({"kind": "invariant", "rule": rule, "moves": wire(word)})
    for pair in hunt.pairs:
        reports.append(
            {
                "kind": "reward_gap",
                "rule": "reward",
                "moves": wire(pair.alternative),
                "actor": pair.actor,
                "normal": wire(pair.normal),
                "gap": pair.gap,
            }
        )
    # New fields, when available, are emitted by the product. Both revisions
    # receive exactly the same YAML and bounded search call.
    for problem in getattr(hunt, "progress_findings", ()):
        reports.append(
            {
                "kind": problem.kind,
                "rule": problem.rule,
                "category": {"deadlock": "E", "closed_cycle": "A"}[problem.kind],
                "locations": list(problem.locations),
                "loop_start": problem.loop_start,
                "moves": wire(problem.moves),
            }
        )
    for row in reports:
        from rulebreak.engine import Move

        path = tuple(
            Move(m["actor"], m["action"], tuple(m["params"].items()))
            for m in row["moves"]
        )
        trace = engine.replay(path)

        def snapshots(state):
            return {a: engine.snapshot(state, a) for a in engine.actors}

        row["allowed"] = [s.allowed for s in trace.steps]
        row["states"] = [
            snapshots(engine.initial),
            *(snapshots(s.after) for s in trace.steps),
        ]
    # Preserve the public declared starting position for each actor; domain
    # goldens and defect labels remain exclusively in the offline scorer.
    goldens = []
    for actor in engine.actors:
        initial = engine.snapshot(engine.initial, actor)
        goldens.append(
            GoldenCase(
                "initial_" + actor,
                actor,
                (),
                (),
                initial["reward"],
                tuple(sorted(initial["contribution"].items())),
                tuple(sorted(initial["state"].items())),
            )
        )
    repairs = synthesize(
        compiled, hunt, tuple(goldens), max_candidates=16, edit_budget=4, timeout_s=3
    )
    candidates = [
        {"source": c.source, "digest": c.sha256, "eligible": c.eligible}
        for c in repairs.candidates
    ]
    repair_status, repair_reason = repairs.status, repairs.cutoff
    # Historic engines predate invariant-directed synthesis. Both receive the
    # same public model, budget and starting-position goldens.
    if not candidates and not hunt.comparable and hunt.violations:
        from importlib.util import find_spec

        if find_spec("rulebreak.patch.board") is not None:
            from rulebreak.patch.board import repair_board

            board = repair_board(compiled, hunt, goldens=tuple(goldens))
            repair_status, repair_reason = board.status, None
            candidates = [
                {"source": c.source, "digest": c.digest, "eligible": True}
                for c in board.candidates
            ]
    return {
        "status": hunt.status,
        "cutoff": hunt.cutoff,
        "visited": hunt.visited,
        "engine_version": ENGINE_VERSION,
        "digest": compiled.digest,
        "elapsed_ms": round(elapsed, 3),
        "reports": reports,
        "repair_status": repair_status,
        "repair_reason": repair_reason,
        "candidates": candidates,
    }


if __name__ == "__main__":
    result = analyze(sys.stdin.read(), Path(sys.argv[1]).resolve())
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result["peak_rss_bytes"] = peak if sys.platform == "darwin" else peak * 1024
    print(json.dumps(result, separators=(",", ":")))

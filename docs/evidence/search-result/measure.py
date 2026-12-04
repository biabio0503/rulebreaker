"""Measure public searches in a worker with no access to the evaluator corpus."""

import argparse
import cProfile
import gzip
import hashlib
import json
import os
import pstats
import resource
import runpy
import subprocess
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def historical(source):
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine
    from rulebreak.search.hunt import Bounds, Exploration

    class CountingEngine(Engine):
        attempts = legal = 0

        def step(self, state, move):
            self.attempts += 1
            step = super().step(state, move)
            self.legal += step.allowed
            return step

    class CountHunt(Exploration):
        def observe(self, node):
            arrivals[node.moves] = engine.attempts
            super().observe(node)

        def expand(self, node):
            super().expand(node)
            if "deadlock" in self.progress:
                costs.setdefault("deadlock", engine.attempts)

    engine = CountingEngine(compile_model(source))
    arrivals, costs = {}, {}
    hunt = CountHunt(engine, Bounds(depth=8, max_states=12000, timeout_s=3), None).run()
    # All public V1 cases complete the depth-bounded enumeration.
    assert hunt.cutoff is None
    proofs = []

    def add(kind, rule, moves, cost):
        proofs.append(
            {
                "kind": kind,
                "rule": rule,
                "moves": [
                    {"actor": m.actor, "action": m.action, "params": dict(m.params)}
                    for m in moves
                ],
                "attempts": cost,
            }
        )

    for rule, moves in hunt.violations.items():
        add("invariant", rule, moves, arrivals[moves])
    for pair in hunt.pairs:
        add("reward_gap", "reward", pair.alternative, engine.attempts)
    for finding in hunt.progress_findings:
        add(
            finding.kind,
            finding.rule,
            finding.moves,
            costs.get(finding.kind, engine.attempts),
        )
    return {
        "states": hunt.visited,
        "legal": engine.legal,
        "duplicates": engine.legal - (hunt.visited - 1),
        "transitions": engine.attempts,
        "max_depth": hunt.depth_reached,
        "proofs": proofs,
    }


def worker(backend, operation):
    sys.path.insert(0, str(backend))
    fence = runpy.run_path(str(ROOT / "benchmarks/worker.py"))["restrict_reads"]
    fence(backend)
    if operation == "historical":
        for line in sys.stdin:
            print(canonical(historical(json.loads(line))), flush=True)
        return
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2 as verifier

    if operation == "diagnose":

        class CountingMachine(verifier._Machine):
            def initial(self):
                world, obs = super().initial()
                depths[world] = 0
                return world, obs

            def step(self, world, choice):
                nonlocal attempts, legal, duplicates
                attempts += 1
                after, matches = super().step(world, choice)
                if after is not None:
                    legal += 1
                    if after in depths:
                        duplicates += 1
                    elif len(depths) < request.bounds.states:
                        depths[after] = depths[world] + 1
                return after, matches

            def attach(self, witness, history, context=None):
                w = super().attach(witness, history, context)
                # Supplemental and graph proofs can be retained after BFS ends.
                costs[id(w)] = attempts
                return w

        verifier._Machine = CountingMachine

    for line in sys.stdin:
        payload = json.loads(line)
        c = compile_model(payload["candidate"])
        r = compile_model(payload["reference"]) if "reference" in payload else None
        request = verifier.SemanticRequest.model_validate(payload["request"])
        depths, costs = {}, {}
        attempts = legal = duplicates = 0
        if operation == "profile":
            prof = cProfile.Profile()
            prof.enable()
        start = perf_counter()
        result = verifier.verify_semantic(c, request, reference=r)
        elapsed = (perf_counter() - start) * 1000
        if operation == "profile":
            prof.disable()
            pstats.Stats(prof, stream=sys.stderr).strip_dirs().sort_stats(
                "cumtime"
            ).print_stats(30)
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        values = {"packet_sha256": digest(result.model_dump(mode="json"))}
        if operation == "diagnose":
            assert (len(depths), attempts) == (result.states, result.transitions)
            values.update(
                legal=legal,
                duplicates=duplicates,
                max_depth=max(depths.values()),
                finding_attempts=[costs[id(w)] for w in result.findings],
            )
        else:
            values.update(
                search_ms=elapsed,
                peak_rss_bytes=rss if sys.platform == "darwin" else rss * 1024,
            )
        print(canonical(values), flush=True)


def run(backend, operation, entries):
    return subprocess.run(
        [sys.executable, "-I", "-B", __file__, "worker", str(backend), operation],
        input="".join(canonical(p) + "\n" for p in entries),
        text=True,
        stdout=subprocess.PIPE,
        check=True,
        env={"PATH": os.defpath, "LANG": "C"},
    ).stdout.splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["diagnose", "paired", "profile"])
    parser.add_argument("capture", type=Path, help="Frozen public V2 panel directory")
    parser.add_argument("backends", type=Path, nargs="+")
    args = parser.parse_args()
    name, split = args.capture.name.split("-")
    assert split in {"dev", "validation"} and name in {"crosswalk", "v2", "v1"}
    if name == "v1":
        assert args.operation == "diagnose" and len(args.backends) == 1
        packets = json.loads(
            gzip.decompress((args.capture / "evidence.json.gz").read_bytes())
        )
        sources = [
            (ROOT / "benchmarks/mutations" / (k + ".yaml")).read_text() for k in packets
        ]
        for (key, packet), line in zip(
            packets.items(),
            run(args.backends[0].resolve(), "historical", sources),
            strict=True,
        ):
            d = json.loads(line)
            assert d["states"] == packet["visited"]
            costs = []
            for proof, w in zip(d.pop("proofs"), packet["reports"], strict=True):
                costs.append(proof.pop("attempts"))
                assert proof == {f: w[f] for f in ("kind", "rule", "moves")}
            print(canonical({"id": key, **d, "finding_attempts": costs}))
        return
    sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
    import reference_run
    from inputs import payloads

    reference_run.SPLITS = {split: reference_run.SPLITS[split]}
    inputs = payloads("legacy" if name == "crosswalk" else "new", False, split)
    freeze = json.loads((args.capture / "freeze.json").read_bytes())
    packed = (args.capture / "raw.json.gz").read_bytes()
    assert digest(inputs) == freeze["input_sha256"]
    assert hashlib.sha256(packed).hexdigest() == freeze["raw_sha256"]
    packets = json.loads(gzip.decompress(packed))
    expected = {
        k: digest(
            {f: v for f, v in row.items() if f not in {"elapsed_ms", "rss_bytes"}}
        )
        for k, row in packets.items()
    }
    backends = [b.resolve() for b in args.backends]
    if args.operation == "diagnose":
        assert len(backends) == 1
        for key, line in zip(
            inputs, run(backends[0], "diagnose", inputs.values()), strict=True
        ):
            row = json.loads(line)
            assert row["packet_sha256"] == expected[key], key
            print(canonical({"id": key, **row}))
        return
    # Select using cost on baseline inputs only. Interleave both isolated
    # workers in AB / BA order to avoid consistently privileging the second run.
    for mode in ("rules", "intent", "reference"):
        key = max(
            sorted(k for k in inputs if k.endswith("/" + mode)),
            key=lambda k: packets[k]["transitions"],
        )
        for repeat in range(4 if args.operation == "paired" else 1):
            order = list(enumerate(backends))
            for version, backend in reversed(order) if repeat % 2 else order:
                payload = inputs[key]
                expected_hash = expected[key]
                if args.operation == "profile":
                    # The profiler changes the cost of each call. Only this
                    # call-count diagnostic receives a longer wall deadline.
                    bounds = payload["request"]["bounds"] | {"seconds": 30.0}
                    payload = payload | {
                        "request": payload["request"] | {"bounds": bounds}
                    }
                    packet = {
                        k: v
                        for k, v in packets[key].items()
                        if k not in {"elapsed_ms", "rss_bytes"}
                    }
                    expected_hash = digest(packet | {"bounds": bounds})
                row = json.loads(run(backend, args.operation, [payload])[0])
                assert row["packet_sha256"] == expected_hash, key
                print(
                    canonical({"id": key, "version": version, "repeat": repeat, **row}),
                    flush=True,
                )


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        worker(Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        main()

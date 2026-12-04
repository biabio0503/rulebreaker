"""Compare frozen V2 engine outputs with Studio's current result packet and first violating prefix."""

import argparse
import gzip
import hashlib
import inspect
import json
import runpy
import subprocess
import sys
from collections import Counter
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path

import yaml


def studio_input(payload):
    body = {"source": payload["candidate"], "contract": payload["request"]}
    if "reference" in payload:
        body["reference"] = payload["reference"]
    return body


def product(backend, fence_path):
    fence = runpy.run_path(str(fence_path))["restrict_reads"]
    sys.path.insert(0, str(backend))
    fence(backend)
    from rulebreak.api.detection_result import analysis_packet
    from rulebreak.api.semantic import SemanticInput

    # The historical backend has a single explanation format. On newer
    # revisions request exactly the format selected by the Studio client.
    options = {"include_violation_step": True}
    if "explanation_version" in inspect.signature(analysis_packet).parameters:
        options["explanation_version"] = 2
    for line in sys.stdin:
        body = studio_input(json.loads(line))
        response = analysis_packet(
            (SemanticInput.model_validate(body), body), **options
        )
        packet = json.loads(response.body)
        print(
            json.dumps(
                {"analysis": packet["analysis"], "details": packet["finding_details"]},
                separators=(",", ":"),
            ),
            flush=True,
        )


def first_violation(trial, w, candidate, reference, mode):
    from adjudicate import observation, typed
    from oracle import expression
    from reference_score import key

    # Permission findings are keyed by attempted action, actor and direction.
    # Earlier breaches of another action's permission are a separate finding.
    word = w["moves"]
    if w["kind"] == "deadlock":
        choices = list(candidate.grounded())
        states, _ = candidate.replay(word)
        for i, state in enumerate(states):
            terminal = all(
                expression(candidate.model.get("terminal", False), row)
                for row in state.values()
            )
            if not terminal and not any(candidate.step(state, m)[1] for m in choices):
                return i
        return -1
    if mode == "reference" and w["certainty"] == "NEEDS_INTENT":
        # Check when this observed difference first occurred. Its normative
        # status remains NEEDS_INTENT and it earns no confirmed defect credit.
        trial = replace(trial, policy={"required": [w["property_id"]]})
    last = word[-1] if word else None
    for step in range(len(word) + 1):
        if w["kind"] == "permission" and (
            not step
            or word[step - 1]["action"] != last["action"]
            or word[step - 1]["actor"] != last["actor"]
        ):
            continue
        if w.get("condition") and w["condition"].get("action"):
            params = w["condition"].get("params", {})
            if (
                not step
                or word[step - 1]["actor"] != w["actor"]
                or any(
                    key(word[step - 1]["params"].get(k)) != key(v)
                    for k, v in params.items()
                )
            ):
                continue
        shortened = w | {
            "moves": word[:step],
            "reference_moves": w["reference_moves"][:step],
        }
        observed = observation(trial, shortened, candidate, reference, mode)
        if observed is None or typed(observed[0], observed[1]):
            continue
        if w["kind"] == "permission" and not typed(observed[1], w["actual"]):
            continue
        return step
    return -1


def verify(root, out, packets=None):
    bench = root / "benchmarks"
    sys.path[:0] = [str(bench / "v2"), str(bench)]
    import reference_run
    from oracle import Reference
    from panels import panel_trials

    stats = {}
    backend = root / "backend"
    fingerprint = hashlib.sha256()
    for path in sorted((backend / "rulebreak").rglob("*.py")):
        fingerprint.update(
            str(path.relative_to(backend)).encode() + b"\0" + path.read_bytes()
        )
    for split, count in (("dev", 90), ("validation", 30)):
        reference_run.SPLITS = {split: count}
        for name, panel in (("v2", "new"), ("crosswalk", "legacy")):
            folder = out / f"{name}-{split}"
            tally = Counter()
            trials = [t for t in panel_trials(panel) if t.split == split]
            context = [(t, m) for t in trials for m in ("rules", "intent", "reference")]
            packed = (folder / "raw.json.gz").read_bytes()
            proof = json.loads((folder / "freeze.json").read_text())
            if proof["backend_sha256"] != fingerprint.hexdigest():
                raise ValueError(
                    "Check out the captured backend before verifying Studio parity."
                )
            if proof["raw_sha256"] != hashlib.sha256(packed).hexdigest():
                raise ValueError("Raw prediction fingerprint mismatch.")
            raw = json.loads(gzip.decompress(packed))
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-I",
                    str(Path(__file__).resolve()),
                    "--worker",
                    "--root",
                    str(root),
                ],
                check=True,
                capture_output=True,
                text=True,
                input="".join(json.dumps(t.input(m)) + "\n" for t, m in context),
            )
            for (trial, mode), response in zip(
                context, proc.stdout.splitlines(), strict=True
            ):
                packet = json.loads(response)
                if packets is not None:
                    print(
                        json.dumps(
                            {
                                "input": studio_input(trial.input(mode)),
                                "analysis": packet["analysis"],
                                "finding_details": packet["details"],
                            },
                            separators=(",", ":"),
                        ),
                        file=packets,
                    )
                official = raw[trial.key + "/" + mode]
                tally["requests"] += 1
                comparable = {
                    k: v
                    for k, v in official.items()
                    if k not in {"rss_bytes", "elapsed_ms"}
                }
                equal = all(
                    packet["analysis"].get(k) == v for k, v in comparable.items()
                )
                tally["semantic_result_matches"] += equal
                candidate = Reference(yaml.safe_load(trial.candidate))
                reference = Reference(yaml.safe_load(trial.reference))
                for w, detail in zip(
                    packet["analysis"]["findings"], packet["details"], strict=True
                ):
                    if w["kind"] in {"closed_cycle", "reachability"}:
                        tally["graph_decisions"] += 1
                        tally["graph_decisions_match"] += (
                            detail["violation_step"] is None
                        )
                        continue
                    first = first_violation(trial, w, candidate, reference, mode)
                    matches = detail["violation_step"] == first
                    tally["all_trace_prefix_checks"] += 1
                    tally["all_trace_prefix_matches"] += matches
                    if w["certainty"] == "CONFIRMED":
                        tally["confirmed_prefix_checks"] += 1
                        tally["first_prefix_matches"] += matches
            stats[folder.name] = dict(tally)
    (out / "studio-parity.json").write_text(
        json.dumps(stats, indent=2, sort_keys=True) + "\n"
    )
    for panel, tally in stats.items():
        for measured, expected in (
            ("semantic_result_matches", "requests"),
            ("all_trace_prefix_matches", "all_trace_prefix_checks"),
            ("graph_decisions_match", "graph_decisions"),
        ):
            if tally.get(measured, 0) != tally.get(expected, 0):
                raise ValueError(f"{panel}: {measured} differs from {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--packets-out",
        type=Path,
        help="Save the public Studio inputs, analysis, and replay details as gzip JSONL.",
    )
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.worker:
        product(root / "backend", root / "benchmarks/worker.py")
    else:
        if not args.out:
            parser.error("--out is required")
        with (
            gzip.open(args.packets_out, "xt", encoding="utf-8")
            if args.packets_out
            else nullcontext(None)
        ) as packets:
            verify(root, args.out, packets)


if __name__ == "__main__":
    main()

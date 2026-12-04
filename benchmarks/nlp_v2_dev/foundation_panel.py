"""Blind auxiliary run on published free-prose texts, isolated from the grading process."""

import argparse
import gzip
import hashlib
import json
import subprocess
import time
from collections import Counter
from pathlib import Path

import canonical_draft
import foundation_draft

ROOT = Path(__file__).resolve().parents[2]
PROSE = ROOT / "benchmarks/experiments/prose-paraphrases"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frozen-templates", type=Path, required=True)
    parser.add_argument(
        "--architecture", choices=("direct", "rewrite"), default="direct"
    )
    args = parser.parse_args()
    if args.architecture == "rewrite":
        predict = canonical_draft.predict
        bridge, validator = "canonical_rewrite.swift", "canonical_draft.py"
    else:
        predict = foundation_draft.predict
        bridge, validator = "finite_position.swift", "foundation_draft.py"
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    # Frozen template outputs contain one anonymous input per HTTP response.
    # No scorer, scenario roles, classifications or intended state values enter the predictor.
    data = json.loads(gzip.decompress(args.frozen_templates.read_bytes()))
    counts = Counter()
    timing, records = [], {}
    for key, entry in data["outputs"].items():
        if entry.get("http") != 200:
            counts["template_failure"] += 1
            continue
        body = entry["response"]
        if body["candidates"]:
            counts["prior_template"] += 1
            continue
        start = time.monotonic()
        decision = predict(body["text"], args.binary)
        timing.append(time.monotonic() - start)
        if timing[-1] > 18:
            decision = {"reason": "timeout"}
        reason = decision["reason"]
        counts[reason] += 1
        records[key] = {"reason": reason, "seconds": round(timing[-1], 3)}
        if reason == "candidate":
            body["candidates"] = [
                {
                    "source": decision["source"],
                    "sha256": decision["sha256"],
                    "mapping": [],
                    "example_actions": [],
                }
            ]
            entry["compiled"] = [{"ok": True, "digest": decision["sha256"]}]
        elif decision.get("questions"):
            body["questions"] = decision["questions"]
    packed = gzip.compress(
        json.dumps(
            data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode(),
        mtime=0,
    )
    (out / "responses.json.gz").write_bytes(packed)
    (out / "decisions.json").write_text(json.dumps(records, indent=2) + "\n")
    run = {
        "architecture": args.architecture,
        "template_product": data["revision"],
        "input_sha256": hashlib.sha256(args.frozen_templates.read_bytes()).hexdigest(),
        "prototype_sha256": hashlib.sha256(
            (Path(__file__).parent / bridge).read_bytes()
        ).hexdigest(),
        "validator_sha256": hashlib.sha256(
            (Path(__file__).parent / validator).read_bytes()
        ).hexdigest(),
        "binary_sha256": hashlib.sha256(args.binary.read_bytes()).hexdigest(),
        "predictions_sha256": hashlib.sha256(packed).hexdigest(),
        "macOS": subprocess.check_output(
            ["sw_vers", "-productVersion"], text=True
        ).strip(),
        "counts": dict(counts),
        "seconds": sum(timing),
    }
    (out / "collection-summary.json").write_text(json.dumps(run, indent=2) + "\n")
    print(json.dumps(run), flush=True)


if __name__ == "__main__":
    main()

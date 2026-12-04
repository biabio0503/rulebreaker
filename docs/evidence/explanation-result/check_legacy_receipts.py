"""Compare the default Studio response and replay receipts from frozen v1 Studio packets."""

import gzip
import hashlib
import json
import runpy
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def digest(data):
    encoded = json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode()).hexdigest()


def product():
    backend = ROOT / "backend"
    sys.path.insert(0, str(backend))
    runpy.run_path(str(ROOT / "benchmarks/worker.py"))["restrict_reads"](backend)
    from rulebreak.api.detection_result import analysis_packet
    from rulebreak.api.semantic import ReplayInput, SemanticInput, replay

    for line in sys.stdin:
        task = json.loads(line)
        payload = task["input"]
        packet = json.loads(
            analysis_packet((SemanticInput.model_validate(payload), payload)).body
        )
        analysis = packet["analysis"]
        subject = {k: analysis[k] for k in ("candidate_hash", "reference_hash")}
        replays = [
            replay(
                ReplayInput.model_validate(payload | subject | {"receipt": receipt})
            ).matched
            for receipt in task["receipts"]
        ]
        print(
            json.dumps(
                {
                    "analysis": digest(analysis),
                    "findings": [digest(w) for w in analysis["findings"]],
                    "receipts": analysis["evidence_hashes"],
                    "details": digest(packet["finding_details"]),
                    "replays": replays,
                }
            ),
            flush=True,
        )


def check(source):
    with gzip.open(source, "rt") as stream:
        packets = [json.loads(line) for line in stream]
    calls = []
    for packet in packets:
        analysis = packet["analysis"]
        receipts = []
        for w, sha in zip(
            analysis["findings"], analysis["evidence_hashes"], strict=True
        ):
            assert digest(w) == sha
            receipts.append(
                {k: w[k] for k in ("kind", "property_id", "actor", "moves")}
                | {"sha256": sha}
            )
        calls.append(json.dumps({"input": packet["input"], "receipts": receipts}))
    results = subprocess.run(
        [sys.executable, "-B", "-I", str(Path(__file__).resolve()), "--worker"],
        text=True,
        input="\n".join(calls),
        capture_output=True,
        check=True,
    )
    counts = Counter()
    for packet, line in zip(packets, results.stdout.splitlines(), strict=True):
        data = json.loads(line)
        expected = packet["analysis"]
        # The archived parity run requested optional first-violation markers.
        # The default response omits that opt-in field on both revisions.
        details = [
            {k: v for k, v in d.items() if k != "violation_step"}
            for d in packet["finding_details"]
        ]
        counts["packets"] += 1
        counts["identical_analysis"] += digest(expected) == data["analysis"]
        counts["identical_details"] += digest(details) == data["details"]
        for original_sha, new_sha, receipt, matched in zip(
            expected["evidence_hashes"],
            data["findings"],
            data["receipts"],
            data["replays"],
            strict=True,
        ):
            counts["witnesses"] += 1
            counts["identical_witness"] += original_sha == new_sha
            counts["identical_receipt"] += original_sha == receipt
            counts["archived_receipt_replayed"] += matched
    print(json.dumps(counts, indent=2, sort_keys=True))
    assert (
        counts["identical_analysis"] == counts["identical_details"] == counts["packets"]
    )
    assert (
        counts["archived_receipt_replayed"]
        == counts["identical_receipt"]
        == counts["identical_witness"]
        == counts["witnesses"]
    )


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        product()
    else:
        check(sys.argv[1])

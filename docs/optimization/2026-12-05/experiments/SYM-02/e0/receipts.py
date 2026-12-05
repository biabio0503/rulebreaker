"""Replay compact v2 receipts from a previous freeze through the current HTTP route."""

import argparse
import gzip
import hashlib
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from fastapi.testclient import TestClient
from rulebreak.api.main import create_app

parser = argparse.ArgumentParser(description=__doc__)
for arg in ("root", "capture", "out"):
    parser.add_argument(arg, type=Path)
args = parser.parse_args()
sys.path[:0] = [str(args.root / "benchmarks/v2"), str(args.root / "benchmarks")]
from inputs import payloads

rows = []
counts = Counter()
with (
    tempfile.TemporaryDirectory() as folder,
    TestClient(
        create_app(Path(folder) / "audit.db"), base_url="http://127.0.0.1:8000"
    ) as client,
):
    for panel, suite, splits in (
        ("crosswalk", "legacy", ("dev", "validation", "final")),
        ("v2", "new", ("dev", "validation")),
    ):
        for split in splits:
            source = args.capture / f"{panel}-{split}"
            data = (source / "raw.json.gz").read_bytes()
            assert (
                hashlib.sha256(data).hexdigest()
                == json.loads((source / "freeze.json").read_bytes())["raw_sha256"]
            )
            inputs = payloads(suite, False, split)
            outputs = json.loads(gzip.decompress(data))
            assert set(outputs) == set(inputs)
            for key, raw in outputs.items():
                for witness in raw.get("findings", []):
                    request = inputs[key]
                    digest = hashlib.sha256(
                        json.dumps(
                            witness,
                            sort_keys=True,
                            ensure_ascii=False,
                            separators=(",", ":"),
                        ).encode()
                    ).hexdigest()
                    receipt = {
                        k: witness[k] for k in ("kind", "property_id", "actor", "moves")
                    }
                    receipt["sha256"] = digest
                    body = {
                        "source": request["candidate"],
                        "contract": request["request"],
                        "candidate_hash": raw["candidate_hash"],
                        "receipt": receipt,
                    }
                    result = client.post("/api/v1/semantic/replay", json=body)
                    matched = result.status_code == 200 and result.json() == {
                        "matched": True
                    }
                    counts["receipts"] += 1
                    counts["matched"] += int(matched)
                    rows.append(
                        {
                            "panel": panel,
                            "split": split,
                            "key": key,
                            "sha256": digest,
                            "matched": matched,
                            "code": result.status_code,
                        }
                    )
                    if counts["receipts"] == 1:
                        receipt["sha256"] = "1" * 64 if digest != "1" * 64 else "2" * 64
                        challenge = client.post("/api/v1/semantic/replay", json=body)
                        counts["tampered_rejected"] = int(
                            challenge.status_code == 200
                            and challenge.json() == {"matched": False}
                        )
with args.out.open("x") as dest:
    json.dump({"counts": dict(counts), "rows": rows}, dest, indent=2)
    dest.write("\n")
print(json.dumps(counts))
assert counts["matched"] == counts["receipts"] > 0 and counts["tampered_rejected"] == 1

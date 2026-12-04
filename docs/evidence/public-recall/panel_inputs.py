"""Count parameterized candidate actions in frozen public inputs on the evaluation side."""

import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
import reference_run
from inputs import payloads


def inspect(capture):
    splits = reference_run.SPLITS.copy()
    rows = {}
    for split in ("dev", "validation", "final"):
        reference_run.SPLITS = {split: splits[split]}
        for panel, tag in (("legacy", "crosswalk"), ("new", "v2")):
            if panel == "new" and split == "final":
                continue
            data = payloads(panel, False, split)
            proof = json.loads((capture / f"{tag}-{split}" / "freeze.json").read_text())
            assert (
                hashlib.sha256(
                    json.dumps(
                        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    ).encode()
                ).hexdigest()
                == proof["input_sha256"]
            )
            models = [
                yaml.safe_load(p["candidate"])
                for k, p in data.items()
                if k.endswith("/rules")
            ]
            rows[f"{tag}-{split}"] = {
                "candidates": len(models),
                "with_action_parameters": sum(
                    any(a.get("params") for a in m["actions"]) for m in models
                ),
            }
    return rows


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1])), indent=2))

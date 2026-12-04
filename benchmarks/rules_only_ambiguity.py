"""Reproduce a rules-only identification limit on a public synthetic tabletop game."""

import hashlib
import json
import tempfile
from pathlib import Path

import yaml
from oracle import Reference
from run import detect, historical_backend

SOURCE = """schema_version: 1
id: token_board
actors: [player]
state:
  markers: {type: int, min: 0, max: 2, initial: 0}
reward: {min: 0, max: 0, initial: 0}
contribution:
  turns: {min: 0, max: 0, initial: 0}
actions:
  - id: turn
    guard: markers == 0
    effects:
      - {set: markers, value: 2}
normal_actions: [turn]
terminal: markers > 0
"""


def main():
    with tempfile.TemporaryDirectory(prefix="rulebreak-ambiguity-") as raw:
        tmp = Path(raw)
        backend, revision = historical_backend(
            "1a605c5481206f6464916a3d5ec873f855e72115", tmp / "checkout"
        )
        rows = []
        for i, intended_markers in enumerate((1, 2)):
            work = tmp / str(i)
            work.mkdir()
            output = detect(SOURCE, backend, work)
            assert output["status"] == "COMPLETE", output.get("error")
            for k in ("elapsed_ms", "peak_rss_bytes"):
                output.pop(k)
            rows.append((intended_markers, output))
    assert rows[0][1] == rows[1][1]
    result = rows[0][1]
    positions, allowed = Reference(yaml.safe_load(SOURCE)).replay(["turn"])
    assert allowed == [True]
    actual = positions[-1]["player"]["markers"]
    print(
        json.dumps(
            {
                "backend": revision,
                "source_sha256": hashlib.sha256(SOURCE.encode()).hexdigest(),
                "expected_markers": [r[0] for r in rows],
                "observed_after_turn": actual,
                "statuses": [r[1]["status"] for r in rows],
                "reports": [len(r[1]["reports"]) for r in rows],
                "candidates": [len(r[1]["candidates"]) for r in rows],
                "visited_per_run": result["visited"],
                "semantic_output_sha256": hashlib.sha256(
                    json.dumps(result, sort_keys=True).encode()
                ).hexdigest(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

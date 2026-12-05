"""The file CLI and Studio's versioned output share one coverage result."""

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml


def test_file_cli_matches_studio_contract_coverage(tmp_path, lab):
    model_path = tmp_path / "counter.yaml"
    model_path.write_text(
        """schema_version: 1
id: counter
actors: [P]
state:
  current: {type: bool, initial: false}
contribution: {work: {min: 0, max: 1, initial: 0}}
reward: {min: 0, max: 1, initial: 0}
actions:
- {id: start, effects: [{set: current, value: true}]}
normal_actions: [start]
""",
        encoding="utf-8",
    )
    contract_path = tmp_path / "intent.yaml"
    prop = {
        "id": "keeps_idle",
        "kind": "transition",
        "action": "start",
        "expect": "not post_current",
    }
    document = {"properties": [prop]}
    contract_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "rulebreak.verify",
            str(model_path),
            "--contract",
            str(contract_path),
        ],
        cwd=tmp_path,
        env=os.environ | {"PYTHONPATH": str(root / "backend")},
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(result.stdout)
    assert report["contract_coverage"]["dynamic"]["keeps_idle"]["status"] == "violated"
    client, _ = lab
    payload = {
        "source": model_path.read_text(),
        "contract": {"mode": "intent", **document},
    }
    analyze = client.post("/api/v1/semantic/analyze", json=payload)
    assert analyze.status_code == 200
    packet = client.post("/api/v1/semantic/result?explanation_version=2", json=payload)
    assert packet.status_code == 200
    assert report["contract_coverage"] == analyze.json()["contract_coverage"]
    assert report["contract_coverage"] == packet.json()["analysis"]["contract_coverage"]

"""Emit live contract samples for the consumer's offline JSON Schema test."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app
from scenarios import TYPES, scenario


def packet_inputs():
    for kind in TYPES:
        model, props = scenario(kind, defect=True)
        if kind == "interaction":
            action = model["actions"][1]
            action["params"] = {
                "slot": {"type": "enum", "values": ["left", "right"], "initial": "left"}
            }
            action["target_bindings"] = {"destination": "slot"}
            model["actions"][0]["target_bindings"] = {}
        yield (
            kind,
            {
                "source": yaml.safe_dump(model, sort_keys=False),
                "contract": {"mode": "intent", "properties": props},
            },
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs-only", action="store_true")
    if parser.parse_args().inputs_only:
        print(json.dumps(dict(packet_inputs()), ensure_ascii=False))
        return
    with (
        TemporaryDirectory() as tmp,
        TestClient(
            create_app(Path(tmp) / "schema.db"), base_url="http://127.0.0.1:8000"
        ) as client,
    ):
        for kind, data in packet_inputs():
            response = client.post(
                "/api/v1/semantic/result?include_violation_step=true", json=data
            )
            response.raise_for_status()
            print(
                json.dumps(
                    {"kind": kind, "packet": response.json()}, ensure_ascii=False
                )
            )


if __name__ == "__main__":
    main()

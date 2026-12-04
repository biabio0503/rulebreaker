"""Cross-check the browser's YAML edits against the offline Python compiler (Node 24)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import yaml
from rulebreak.api.examples import CATALOG, load_example
from rulebreak.dsl.compiler import compile_model
from rulebreak.dsl.schema import Model

ROOT = Path(__file__).resolve().parents[1]
BROWSER_EDIT = """
import { readFileSync } from 'node:fs';
import { formYaml } from './src/formYaml.ts';
const requests = JSON.parse(readFileSync(0, 'utf8'));
const sources = requests.map(({source, before, after}) => formYaml(source, before, after));
process.stdout.write(JSON.stringify(sources));
"""


def model_bytes(model: Model) -> bytes:
    """Include metadata and JSON scalar types, independent of mapping key order."""
    return json.dumps(
        model.model_dump(mode="json", by_alias=True),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def check() -> dict:
    """Test a scalar edit and a structural edit for each public, bundled game."""
    requests = []
    cases = []
    for example in CATALOG:
        source, _ = load_example(example.id)
        before = compile_model(source).model.model_dump(mode="json", by_alias=True)
        for edit, after in (
            ("rename", {**before, "id": "roundtrip-" + before["id"]}),
            (
                "components",
                {
                    **before,
                    "game": {
                        **(before.get("game") or {}),
                        "components": ["<<", "=", "a\u0085b", "a\u007fb", "🎲"],
                    },
                },
            ),
        ):
            requests.append({"source": source, "before": before, "after": after})
            cases.append({"example": example.id, "edit": edit})

    result = subprocess.run(
        ["node", "--input-type=module", "-e", BROWSER_EDIT],
        input=json.dumps(requests),
        cwd=ROOT / "frontend",
        text=True,
        capture_output=True,
        check=True,
    )
    for case, request, source in zip(
        cases, requests, json.loads(result.stdout), strict=True
    ):
        expected_model = Model.model_validate(request["after"])
        expected = compile_model(yaml.safe_dump(request["after"], allow_unicode=False))
        actual = compile_model(source)
        if expected.digest != actual.digest:
            raise ValueError(f"Compiled game changed during {case}")
        payload = model_bytes(actual.model)
        if model_bytes(expected_model) != payload:
            raise ValueError(f"Typed model changed during {case}")
        case["execution_sha256"] = actual.digest
        case["model_sha256"] = hashlib.sha256(payload).hexdigest()
    return {"passed": len(cases), "cases": cases}


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))

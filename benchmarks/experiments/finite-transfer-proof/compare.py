"""Replay four independently specified rules-only controls against archived product code."""

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REVISIONS = ("d33cf65", "ed42483", "2d30410", "360a671")
PROBE = """
import json
import sys
from pathlib import Path
from test_semantic_progress_evidence import transfer_game
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_types import SemanticRequest
import rulebreak.patch.semantic_v2 as product

assert Path(product.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve())
rows = {}
for control, options in (
    ("shared", {}), ("actor-local", {"shared": False}),
    ("receipt", {"receipt": True}), ("unmarked", {"normal": False}),
):
    result = repair_semantic(transfer_game(**options), SemanticRequest(mode="rules"))
    patch = result.candidates[0] if result.candidates else None
    rows[control] = {
        "status": result.status,
        "protected_steps": patch.protected_steps if patch else None,
        "original_steps": getattr(patch, "original_steps", None),
        "contract_steps": getattr(patch, "contract_steps", None),
    }
print(json.dumps(rows))
"""


def capture(revision):
    version = subprocess.check_output(
        ["git", "rev-parse", "--verify", revision + "^{commit}"], cwd=ROOT, text=True
    ).strip()
    archive = subprocess.check_output(
        ["git", "archive", version, "backend/rulebreak"], cwd=ROOT
    )
    with tempfile.TemporaryDirectory(prefix="rb-transfer-") as directory:
        with tarfile.open(fileobj=io.BytesIO(archive)) as product:
            product.extractall(directory, filter="data")
        backend = Path(directory) / "backend"
        env = os.environ | {
            "PYTHONPATH": os.pathsep.join(map(str, [backend, ROOT / "tests"]))
        }
        out = subprocess.check_output(
            [sys.executable, "-B", "-c", PROBE, backend],
            cwd=directory,
            env=env,
            text=True,
        )
        return {"product": version, "controls": json.loads(out)}


if __name__ == "__main__":
    print(json.dumps([capture(revision) for revision in REVISIONS], indent=2))

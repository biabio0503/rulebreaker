"""Run the same independent small regression suite on each retained immutable revision."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def main():
    rows = {}
    for rev in ("885dd6f", "ca6194e", "38fb9d3", "4bbfde0"):
        with tempfile.TemporaryDirectory() as tmp:
            archive = subprocess.check_output(
                ["git", "archive", rev, "backend"], cwd=ROOT
            )
            subprocess.run(["tar", "xf", "-", "-C", tmp], check=True, input=archive)
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=line",
                    str(ROOT / "tests/test_phase7_precision.py"),
                ],
                check=False,
                cwd=tmp,
                env={**os.environ, "PYTHONPATH": str(Path(tmp) / "backend")},
                text=True,
                capture_output=True,
            )
            rows[rev] = {
                "exit": result.returncode,
                "summary": result.stdout.strip().splitlines()[-1],
                "failures": [
                    x.partition(" - ")[0].split("::", 1)[-1]
                    for x in result.stdout.splitlines()
                    if x.startswith("FAILED ")
                ],
            }
            assert result.returncode == (0 if rev == "4bbfde0" else 1)
    (HERE / "regression-history.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()

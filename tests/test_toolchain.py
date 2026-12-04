"""Installation smoke check for the locally built distribution."""

import json
import subprocess
import sys
from importlib.metadata import packages_distributions
from pathlib import Path


def test_local_distribution_exposes_rulebreak() -> None:
    assert "rulebreak" in packages_distributions()["rulebreak"]


def test_core_gate_counts_branches_and_excludes_adapters(tmp_path: Path) -> None:
    report = tmp_path / "coverage.json"
    gate = Path(__file__).resolve().parents[1] / "scripts/check_core_coverage.py"
    for hits, count, exit_code in ((17, 20, 0), (16, 20, 1), (0, 0, 1)):
        report.write_text(
            json.dumps(
                {
                    "files": {
                        "backend/rulebreak/engine/step.py": {
                            "summary": {"covered_branches": hits, "num_branches": count}
                        },
                        "backend/rulebreak/api/main.py": {
                            "summary": {"covered_branches": 100, "num_branches": 100}
                        },
                    }
                }
            )
        )
        result = subprocess.run([sys.executable, str(gate), str(report)], check=False)
        assert result.returncode == exit_code

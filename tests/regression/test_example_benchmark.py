import json
import subprocess
import sys
from pathlib import Path


def test_readme_benchmark_replays_its_three_reward_contracts(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    output = tmp_path / "result.json"
    subprocess.run(
        [sys.executable, "scripts/benchmark.py", "--output", str(output)],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    result = json.loads(output.read_text())
    assert [fixture["id"] for fixture in result["fixtures"]] == [
        "club-attendance",
        "quest-receipt",
        "volunteer-points",
    ]
    for fixture in result["fixtures"]:
        assert [row["verdict"] for row in fixture["samples"]] == ["PASS"] * 5
    assert result["cancellation"]["status"] == "CANCELLED"
    assert result["cancellation"]["worker_slot_released"] is True

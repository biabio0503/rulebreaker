"""A replayable unrelated warning or an incomplete run must not earn a detection."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))
from score import grade, summarize


def test_incomplete_no_alarm_is_a_missed_defect():
    case = next(
        c
        for c in json.loads(
            (ROOT / "benchmarks/ground_truth/dev/othello.json").read_text()
        )
        if c["role"] == "mutant"
    )
    row = grade(case, {"status": "PARTIAL", "cutoff": "STATE_LIMIT"})
    summary = summarize([row])
    assert not row["detected"] and summary["recall"]["d"] == 1
    assert summary["new_defects_after_repair"]["rate"] is None
    assert summary["counterexample_replay"]["rate"] is None


def test_wrong_cause_on_positive_case_does_not_count_as_correct():
    positives = [
        {
            "role": "mutant",
            "detected": ok,
            "claims": [{"matched": ok, "replayed": True}],
            "status": "COMPLETE",
            "level": 3,
            "category": "G",
            "game": "table",
            "split": "dev",
            "candidates": 0,
            "repair_status": "INCONCLUSIVE",
            "repair_reason": "NO_COMPARISON",
            "visited": 1,
            "elapsed_ms": 1,
            "peak_rss_bytes": 1,
        }
        for ok in (True, False)
    ]
    scores = summarize(positives)
    assert (
        scores["precision"]["rate"] == scores["recall"]["rate"] == scores["f1"] == 0.5
    )


def test_worker_cannot_read_answer_file(tmp_path):
    # Start a separate interpreter because an audit hook cannot be uninstalled.
    test = """
import runpy, sys
from pathlib import Path
fence = runpy.run_path(sys.argv[1])['restrict_reads']
fence(Path(sys.argv[2]))
try:
    Path(sys.argv[3]).read_bytes()
except PermissionError:
    sys.exit(0)
sys.exit(1)
"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            test,
            str(ROOT / "benchmarks/worker.py"),
            str(ROOT / "backend"),
            str(ROOT / "benchmarks/ground_truth/dev/othello.json"),
        ],
        cwd=tmp_path,
        check=True,
    )

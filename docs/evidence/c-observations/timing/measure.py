"""Measure paired off/focused searches near the wall-clock deadline on a synthetic game.

Each raw row preserves the order of the two calls. Its five values are registered
permission hit, stop reason, transition attempts, optional timeout, and wall ms.
Times and cutoff outcomes depend on machine load.
"""

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import yaml

ROOT = Path(__file__).resolve().parents[4]
REVISIONS = ("5965058", "7011a80")
BUDGETS_MS = (8, 10, 12, 13, 16, 20, 45)
MODES = ("off", "focused")
REPETITIONS = 10
FULL_TRANSITIONS = 384


class Sample(NamedTuple):
    hit: bool
    reason: str
    attempts: int
    optional_timeout: bool
    wall_ms: float


def documents():
    def state(maximum):
        return {"type": "int", "min": 0, "max": maximum, "initial": 0}

    def assign(action, guard, field, value):
        return {
            "id": action,
            "guard": guard,
            "effects": [{"set": field, "value": value}],
        }

    game = {
        "schema_version": 1,
        "id": "pos",
        "actors": ["alice"],
        "state": {"clock": state(24)} | {f"x{i}": state(1) for i in range(24)},
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"visit": {"min": 0, "max": 0, "initial": 0}},
        "actions": [
            assign("advance", "clock < 24", "clock", "clock + 1"),
            *(assign(f"keep{i}", True, "x0", "x0") for i in range(14)),
            assign("claim", "clock == 23", "x0", "x0"),
        ],
        "normal_actions": [],
    }
    reference = yaml.safe_dump(game)
    game["actions"][-1]["guard"] = False
    return yaml.safe_dump(game), reference


def summarize(rows):
    pairs = Counter("".join("+" if row[m].hit else "-" for m in MODES) for row in rows)
    measures = {}
    both_hit_optional_timeout = sum(
        row["off"].hit and row["focused"].hit and row["focused"].optional_timeout
        for row in rows
    )
    for mode in MODES:
        samples = [row[mode] for row in rows]
        attempts = [item.attempts for item in samples]
        times = [item.wall_ms for item in samples]
        measures[mode] = {
            "hits": sum(item.hit for item in samples),
            "full": sum(
                item.attempts == FULL_TRANSITIONS and item.reason == "depth_limit"
                for item in samples
            ),
            "attempt_range": [min(attempts), max(attempts)],
            "wall_median": statistics.median(times),
            "wall_range": [min(times), max(times)],
            "optional_timeouts": sum(item.optional_timeout for item in samples),
            "both_primary_pass_optional_timeout": both_hit_optional_timeout,
        }
    return {"pair_off_focused": pairs, "modes": measures, "raw": rows}


def measure(backend):
    sys.path.insert(0, str(backend))
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify import semantic_v2 as api

    candidate_text, reference_text = documents()
    reference = compile_model(reference_text)
    candidate = compile_model(candidate_text)

    def sample(budget, mode):
        request = api.SemanticRequest.model_validate(
            {
                "mode": "reference",
                "state_observation_mode": mode,
                "reference_policy": {"required": ["permission"]},
                "bounds": {"depth": 24, "seconds": budget / 1000},
            }
        )
        start = time.perf_counter()
        result = api.verify_semantic(candidate, request, reference=reference)
        elapsed = (time.perf_counter() - start) * 1000
        hit = any(
            w.property_id == "permission"
            and w.certainty == "CONFIRMED"
            and len(w.moves) == 24
            for w in result.findings
        )
        return Sample(
            hit,
            result.reason,
            result.transitions,
            "timeout" in getattr(result, "state_observation_limits", []),
            round(elapsed, 3),
        )

    for mode in ("off", "focused", "focused", "off"):
        sample(50, mode)
    cases = {budget: [] for budget in BUDGETS_MS}
    for i in range(REPETITIONS):
        start = i % len(BUDGETS_MS)
        modes = MODES if i % 2 == 0 else tuple(reversed(MODES))
        for budget in BUDGETS_MS[start:] + BUDGETS_MS[:start]:
            cases[budget].append({mode: sample(budget, mode) for mode in modes})
    return {budget: summarize(rows) for budget, rows in cases.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="stage", required=True)
    collect = commands.add_parser("collect", help="measure both frozen commits")
    collect.add_argument("out", type=Path, help="output directory")
    worker = commands.add_parser("worker", help="measure one exported backend")
    worker.add_argument("backend", type=Path)
    args = parser.parse_args()
    if args.stage == "worker":
        print(json.dumps(measure(args.backend)))
        return

    sys.path.insert(0, str(ROOT / "benchmarks"))
    from run import historical_backend

    args.out.mkdir(parents=True, exist_ok=True)
    for rev in REVISIONS:
        with tempfile.TemporaryDirectory() as tmp:
            backend, _ = historical_backend(rev, Path(tmp))
            data = subprocess.check_output(
                [sys.executable, __file__, "worker", str(backend)]
            )
        output = args.out / f"{rev}.json"
        output.write_bytes(data)
        print(output)


if __name__ == "__main__":
    main()

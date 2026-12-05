"""Measure bounded searches, replay fixed examples and time real worker cancellation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app
from rulebreak.api.wire import hunt_wire
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.patch import GoldenCase, synthesize
from rulebreak.search import Bounds, run_hunt
from rulebreak.verify import verify
from rulebreak.worker.manager import ENGINE_VERSION

ROOT = Path(__file__).resolve().parents[1]
REWARD_FIXTURES = ("club-attendance", "quest-receipt", "volunteer-points")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_digest() -> str:
    h = hashlib.sha256()
    files = (
        sorted((ROOT / "backend/rulebreak").rglob("*.py"))
        + sorted((ROOT / "examples").glob("*/*"))
        + [Path(__file__).resolve()]
    )
    for path in files:
        h.update(
            path.relative_to(ROOT).as_posix().encode()
            + b"\0"
            + hashlib.sha256(path.read_bytes()).digest()
        )
    return h.hexdigest()


def hardware() -> dict[str, str]:
    info = {
        "os": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
    }
    if sys.platform == "darwin":
        result = subprocess.run(
            ["system_profiler", "SPHardwareDataType", "-json"],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        system = json.loads(result.stdout)["SPHardwareDataType"][0]
        info.update(
            cpu=system["chip_type"],
            memory=system["physical_memory"],
            cores=system["number_processors"],
        )
    elif sys.platform.startswith("linux"):
        details = Path("/proc/cpuinfo").read_text().splitlines()
        info["cpu"] = next(
            (
                l.partition(":")[2].strip()
                for l in details
                if l.startswith(("model name", "Hardware"))
            ),
            platform.machine(),
        )
        info["memory"] = (
            Path("/proc/meminfo").read_text().splitlines()[0].partition(":")[2].strip()
        )
    return info


def run_fixture(directory: Path) -> dict[str, Any]:
    model = (directory / "model.yaml").read_bytes()
    oracle_file = (directory / "contract.json").read_bytes()
    oracle = json.loads(oracle_file)
    if digest(model) != oracle["model_sha256"]:
        raise ValueError(f"Stale fixture oracle in {directory.name}")
    bounds = Bounds(depth=oracle["depth"])
    cases = tuple(GoldenCase.from_data(g, oracle["actor"]) for g in oracle["goldens"])
    rows: list[dict[str, Any]] = []
    for repeat in range(1, 6):
        compiled = compile_model(model.decode())
        engine = Engine(compiled)
        start = time.perf_counter_ns()
        hunt = run_hunt(engine, bounds)
        elapsed = time.perf_counter_ns() - start
        observed_gap = max((p.gap for p in hunt.pairs), default=0)
        if hunt.status != "COMPLETE" or observed_gap != oracle["expected_max_gap"]:
            raise ValueError(
                f"Benchmark expectation failed in {directory.name}: {hunt.status} {observed_gap}"
            )
        start = time.perf_counter_ns()
        patches = synthesize(compiled, hunt, cases)
        patch_ns = time.perf_counter_ns() - start
        repair = compiled
        if target := oracle["patch"]:
            choices = [
                candidate
                for candidate in patches.candidates
                if len(candidate.edits) == 1
                and list(candidate.edits[0].path) == target["path"]
                and candidate.edits[0].after == target["after"]
            ]
            if len(choices) != 1:
                raise ValueError("Expected hand-specified one-edit repair was missing")
            repair = compile_model(choices[0].source)
        start = time.perf_counter_ns()
        decision = verify(compiled, repair, hunt, cases)
        verify_ns = time.perf_counter_ns() - start
        if (
            patches.status != "COMPLETE"
            or decision.verdict != "PASS"
            or decision.fresh is None
            or decision.fresh.pairs
        ):
            raise ValueError(
                "Expected bounded synthesis and verification to finish with preserved goldens"
            )
        evidence = hunt_wire(hunt, engine)
        rows.append(
            {
                "repeat": repeat,
                "elapsed_ns": elapsed,
                "synthesis_ns": patch_ns,
                "verification_ns": verify_ns,
                "candidate_count": len(patches.candidates),
                "frontier_count": len(patches.frontier),
                "verified_model_sha256": repair.digest,
                "fresh_visited": decision.fresh.visited,
                "goldens_passed": sum(row.passed for row in decision.goldens),
                "verdict": decision.verdict,
                "visited": hunt.visited,
                "depth_reached": hunt.depth_reached,
                "status": hunt.status,
                "cutoff": hunt.cutoff,
                "max_gap": observed_gap,
                "pairs": len(hunt.pairs),
                "comparable": hunt.comparable,
                "missing_baselines": hunt.missing_baseline,
                "result_sha256": digest(
                    json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
                ),
            }
        )
    if len({r["result_sha256"] for r in rows}) != 1:
        raise ValueError("Search result changed across the five repetitions")
    p95 = sorted(r["elapsed_ns"] for r in rows)[math.ceil(0.95 * len(rows)) - 1]
    if p95 > 10_000_000_000:
        raise ValueError("Search p95 exceeded 10 seconds")
    engine = Engine(compile_model(model.decode()))
    cutoff = run_hunt(engine, Bounds(depth=8, max_states=1))
    timeout = run_hunt(engine, Bounds(depth=8, timeout_s=1e-12))
    if (cutoff.status, cutoff.cutoff, timeout.status, timeout.cutoff) != (
        "PARTIAL",
        "STATE_LIMIT",
        "PARTIAL",
        "TIMEOUT",
    ):
        raise ValueError("Bounded budget cases did not report their incomplete scopes")
    return {
        "id": directory.name,
        "model_sha256": digest(model),
        "contract_sha256": digest(oracle_file),
        "canonical_sha256": engine.compiled.digest,
        "bounds": asdict(bounds),
        "seed": 0,
        "samples": rows,
        "nearest_rank_p95_ms": p95 / 1e6,
        "synthesis_p95_ms": max(r["synthesis_ns"] for r in rows) / 1e6,
        "verification_p95_ms": max(r["verification_ns"] for r in rows) / 1e6,
        "state_cap_probe": cutoff.cutoff,
        "time_cap_probe": timeout.cutoff,
    }


def cancel_worker() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as temp:
        app = create_app(Path(temp) / "bench.sqlite3")
        raw = yaml.safe_load((ROOT / "examples/club-attendance/model.yaml").read_text())
        raw["actors"] = ["one", "two", "three", "four"]
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            project = client.post(
                "/api/v1/projects",
                json={"name": "Cancellation benchmark", "source": yaml.safe_dump(raw)},
            )
            project.raise_for_status()
            settings = {"depth": 16, "max_states": 50000, "timeout_s": 10}
            job = client.post(
                "/api/v1/runs/hunt",
                json={"revision_id": project.json()["head_id"], "bounds": settings},
            )
            job.raise_for_status()
            ident = job.json()["id"]
            until = time.monotonic() + 8
            url = f"/api/v1/runs/{ident}"
            while client.get(url).json()["status"] != "RUNNING":
                if time.monotonic() > until:
                    raise RuntimeError("Benchmark worker failed to start")
                time.sleep(0.003)
            active = app.state.jobs.active[ident].process
            pid = active.pid
            start = time.perf_counter_ns()
            result = client.post(url + "/cancel")
            elapsed = time.perf_counter_ns() - start
            result.raise_for_status()
            terminal = result.json()
            if (
                terminal["status"] != "CANCELLED"
                or terminal["cutoff"] != "USER_CANCELLED"
                or ident in app.state.jobs.active
            ):
                raise ValueError("Cancellation did not remove the active worker")
            if elapsed >= 2_000_000_000 or pid is None:
                raise ValueError("Cancellation deadline exceeded")
            return {
                "model_sha256": compile_model(yaml.safe_dump(raw)).digest,
                "actors": len(raw["actors"]),
                "bounds": settings,
                "start_state": "RUNNING",
                "status": terminal["status"],
                "cutoff": terminal["cutoff"],
                "elapsed_ms": elapsed / 1e6,
                "worker_slot_released": True,
                "result_sha256": terminal["result_sha256"],
            }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    start_hash = source_digest()
    version = None
    if (ROOT / ".git").exists():
        version = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    results = {
        "git_commit": version,
        "engine_version": ENGINE_VERSION,
        "working_source_sha256": start_hash,
        "environment": hardware(),
        "fixtures": [run_fixture(ROOT / "examples" / name) for name in REWARD_FIXTURES],
        "cancellation": cancel_worker(),
    }
    if start_hash != source_digest():
        raise RuntimeError("Benchmark source changed during measurement; rerun.")
    encoded = json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

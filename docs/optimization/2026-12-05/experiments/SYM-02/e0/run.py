"""Capture and independently compare a frozen Phase 2 revision in a private checkout."""

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "stage",
    choices=(
        "setup",
        "capture",
        "quality",
        "api",
        "browser",
        "summarize",
        "packages",
        "smoke",
        "receipts",
    ),
)
parser.add_argument("source", type=Path)
parser.add_argument("revision")
parser.add_argument("destination", type=Path)
parser.add_argument("--before", type=Path)
args = parser.parse_args()
root = args.destination / "checkout"
out = args.destination / "evidence"
out.mkdir(parents=True, exist_ok=True)
logs = out / "logs"
logs.mkdir(exist_ok=True)
python = root / ".venv/bin/python"
env = os.environ | {
    "PYTHONPATH": str(root / "backend"),
    "PATH": str(root / ".venv/bin") + ":" + os.environ["PATH"],
    "UV_OFFLINE": "1",
    "UV_CACHE_DIR": str(args.destination / "uv-cache"),
    "RULEBREAK_PYTHON": str(python),
}
results = []


def check(label, cmd, *, cwd=root, allowed=(0,)):
    start = time.monotonic()
    path = logs / (label + ".log")
    with path.open("xb") as log:
        proc = subprocess.run(
            list(map(str, cmd)),
            check=False,
            cwd=cwd,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    rec = {
        "check": label,
        "code": proc.returncode,
        "seconds": round(time.monotonic() - start, 3),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    results.append(rec)
    print(json.dumps(rec), flush=True)
    (out / (args.stage + "-checks.json")).write_text(
        json.dumps(results, indent=2) + "\n"
    )
    if proc.returncode not in allowed:
        raise SystemExit(proc.returncode)


if args.stage == "setup":
    check(
        "clone",
        ["git", "clone", "--quiet", "--shared", "--no-checkout", args.source, root],
        cwd=out,
    )
    check("checkout", ["git", "checkout", "--quiet", "--detach", args.revision])
    # Copy matching, locally installed locked dependencies and rebind the
    # editable installation to this frozen checkout, including -I subprocesses.
    for relative in (
        ".venv",
        "frontend/node_modules",
        "frontend/scripts/contracts/node_modules",
    ):
        check(
            relative.replace("/", "-").lstrip("."),
            ["cp", "-cR", args.source / relative, root / relative],
        )
    (
        next(
            (root / ".venv/lib").glob(
                "python*/site-packages/__editable__.rulebreak-*.pth"
            )
        )
    ).write_text(str(root / "backend") + "\n")
    check(
        "installed-path",
        [
            python,
            "-I",
            "-c",
            "from pathlib import Path; import rulebreak; assert Path(rulebreak.__file__).resolve().is_relative_to(Path.cwd()/'backend'),rulebreak.__file__",
        ],
    )
    check(
        "locks",
        [
            "git",
            "diff",
            "--exit-code",
            "958d1fe",
            args.revision,
            "--",
            "pyproject.toml",
            "uv.lock",
            "frontend/package-lock.json",
            "frontend/scripts/contracts/package-lock.json",
        ],
    )
    check(
        "frozen-e0",
        [
            "git",
            "diff",
            "--exit-code",
            "958d1fe",
            args.revision,
            "--",
            "BENCHMARK_V2.md",
            "benchmarks/score.py",
            "benchmarks/run.py",
            "benchmarks/worker.py",
            "benchmarks/oracle.py",
            "benchmarks/v2/run.py",
            "benchmarks/v2/adjudicate.py",
            "benchmarks/v2/worker.py",
            "benchmarks/v2/eligibility.json",
            "benchmarks/mutations",
            "benchmarks/ground_truth",
        ],
    )
    raise SystemExit

assert (
    subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    == args.revision
)
assert (
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", "66bf2c8", args.revision],
        check=False,
        cwd=root,
    ).returncode
    == 0
)
if args.stage == "capture":
    check(
        "official",
        [
            python,
            "scripts/run_public_baseline.py",
            "all",
            "--revision",
            args.revision,
            "--jobs",
            "1",
            "--out",
            out / "capture",
        ],
    )
    print("Frozen all 506 public raw outputs.", flush=True)
elif args.stage == "summarize":
    check(
        "metrics",
        [
            python,
            "scripts/summarize_public_baseline.py",
            "--out",
            out / "capture",
            "--metrics",
            out / "metrics.json",
        ],
    )
    before = args.before or root / "docs/optimization/2026-12-05/capture"
    check(
        "strict-byte-comparison",
        [python, "scripts/compare_ab_baseline.py", "--before", before, out / "capture"],
        allowed=(0, 1),
    )
    check(
        "row-preservation",
        [
            python,
            here / "preservation.py",
            root,
            before,
            out / "capture",
            out / "preservation.json",
        ],
    )
    check(
        "explanations",
        [
            python,
            "scripts/audit_public_explanations.py",
            out / "capture",
            out / "explanations.json",
        ],
    )
elif args.stage == "quality":
    check(
        "pytest",
        [
            python,
            "-m",
            "pytest",
            "-q",
            "--cov=rulebreak",
            "--cov-branch",
            "--cov-report=json:" + str(out / "coverage.json"),
            "tests",
            "benchmarks/v2/test_scoring.py",
        ],
        allowed=tuple(range(256)),
    )
    check(
        "core-coverage",
        [python, "scripts/check_core_coverage.py", out / "coverage.json"],
        allowed=tuple(range(256)),
    )
    for label, cmd in (
        ("whole-tree-lint", ["-m", "ruff", "check", ".", "--output-format", "concise"]),
        (
            "whole-tree-format",
            ["-m", "ruff", "format", "--check", ".", "--output-format", "concise"],
        ),
        ("lint", ["-m", "ruff", "check", "backend", "tests"]),
        ("format", ["-m", "ruff", "format", "--check", "backend", "tests"]),
        ("mypy", ["-m", "mypy", "backend/rulebreak"]),
        ("oss", ["scripts/oss_inventory.py", "--check"]),
        ("tree", ["scripts/audit_tree.py"]),
    ):
        check(label, [python, *cmd], allowed=tuple(range(256)))
    for label, cmd in (
        ("ui-schema", ["run", "api:check"]),
        ("ui-format", ["run", "format:check"]),
        ("ui-lint", ["run", "lint"]),
        ("ui-types", ["run", "typecheck"]),
        ("vitest", ["test", "--", "--run", "--maxWorkers=1"]),
        ("vite", ["run", "build"]),
    ):
        check(label, ["npm", *cmd], cwd=root / "frontend", allowed=tuple(range(256)))
    raise SystemExit(any(x["code"] for x in results))
elif args.stage == "packages":
    uv = args.source.parent / "rulebreaker/.venv-bootstrap/bin/uv"
    check(
        "copy-offline-build-cache",
        [
            "cp",
            "-cR",
            args.source.parent / "rulebreaker/.uv-cache",
            args.destination / "uv-cache",
        ],
    )
    check(
        "offline-package-build",
        [
            uv,
            "build",
            "--offline",
            "--python",
            python,
            "--out-dir",
            args.destination / "dist",
        ],
    )
    check(
        "package-notices",
        [
            python,
            "scripts/check_license_artifacts.py",
            "--python-dist",
            args.destination / "dist",
            "--frontend",
            root / "frontend/dist",
        ],
    )
elif args.stage == "smoke":
    check(
        "legacy-cli",
        [python, "scripts/benchmark.py", "--output", out / "legacy-cli.json"],
    )
    check("form-roundtrip", [python, "scripts/check_form_roundtrip.py"])
    check(
        "studio-parity",
        [
            python,
            "scripts/check_public_packets.py",
            "--out",
            out / "capture",
            "--packets-out",
            args.destination / "studio.jsonl.gz",
        ],
    )
    check(
        "studio-render",
        [
            "node",
            "frontend/scripts/check-explanation.mjs",
            args.destination / "studio.jsonl.gz",
        ],
    )
elif args.stage == "receipts":
    before = args.before or root / "docs/optimization/2026-12-05/capture"
    check(
        "archived-receipts",
        [python, here / "receipts.py", root, before, out / "archived-receipts.json"],
    )
elif args.stage == "api":
    check("live-api", [python, "scripts/audit_offline_api.py"])
elif args.stage == "browser":
    check(
        "playwright",
        ["npm", "run", "e2e", "--", "--reporter=line"],
        cwd=root / "frontend",
    )

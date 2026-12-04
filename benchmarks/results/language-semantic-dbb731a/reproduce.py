"""Grade only the twenty original public clauses using archived product and scorer code."""

import argparse
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
COMMIT = "dbb731a42da173d75561933e4381b2dcb2d0b681"
PRIMARY = (
    "catan",
    "connect-four",
    "coup",
    "lost-cities",
    "love-letter",
    "monopoly",
    "othello",
    "six-nimmt",
    "splendor",
    "uno",
)
PROGRAMS = (
    "benchmarks/language_semantic.py",
    "benchmarks/language_semantic_worker.py",
    "benchmarks/language_clause_checks.py",
    "benchmarks/oracle.py",
    "benchmarks/worker.py",
    "benchmarks/results/language-semantic/clause-criteria.json",
)


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def run(folder: Path) -> None:
    paths = [
        "backend",
        *PROGRAMS,
        *(f"benchmarks/games/{g}/reference.json" for g in PRIMARY),
    ]
    old = ROOT / "benchmarks/results/language-semantic"
    folder = folder.resolve()
    with tempfile.TemporaryDirectory(prefix="rb-frozen-language-") as directory:
        tree = Path(directory).resolve()
        files = git("archive", "--format=tar", COMMIT, "--", *paths)
        with tarfile.open(fileobj=io.BytesIO(files)) as archive:
            archive.extractall(tree, filter="data")
        env = dict(
            os.environ, PYTHONPATH=str(tree / "backend"), PYTHONDONTWRITEBYTECODE="1"
        )
        imported = subprocess.check_output(
            [
                sys.executable,
                "-c",
                "from pathlib import Path; from rulebreak.dsl import compiler; print(Path(compiler.__file__).resolve())",
            ],
            cwd=tree,
            env=env,
            text=True,
        ).strip()
        if not Path(imported).is_relative_to(tree / "backend"):
            raise RuntimeError("The scorer did not import the archived engine")
        command = [
            sys.executable,
            "benchmarks/language_semantic.py",
            "--out",
            str(folder),
        ]
        subprocess.run(command, cwd=tree, env=env, check=True)
        before = {
            p: (folder / p).read_bytes() for p in ("summary.json", "grades.json.gz")
        }
        subprocess.run(
            [*command, "--regrade"], cwd=tree, env=env, check=True, capture_output=True
        )
        if any((folder / p).read_bytes() != data for p, data in before.items()):
            raise RuntimeError("Regrading changed the results")
        for filename, fields in (
            ("summary.json", ("n", "criteria_sha256", "scorer_sha256", "probe_sha256")),
            ("freeze.json", ("cases", "input_hashes", "worker_sha256")),
        ):
            previous = json.loads((old / filename).read_bytes())
            current = json.loads((folder / filename).read_bytes())
            if any(previous[k] != current[k] for k in fields):
                raise RuntimeError(
                    "Inputs, evaluator or criteria differ from the original run"
                )
        commit = {
            "commit": COMMIT,
            "tree": git("rev-parse", COMMIT + "^{tree}").decode().strip(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "frozen_code_import_verified": True,
            "regrade_identical": True,
            "same_original_input_sha256": len(PRIMARY) * 2,
            "evaluator_files_sha256": {
                p: hashlib.sha256((tree / p).read_bytes()).hexdigest() for p in PROGRAMS
            },
        }
        (folder / "commit.json").write_text(json.dumps(commit, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)

"""Repeat the preregistered 27-input Phase 7 crossover against its adopted product."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "phase7"))
import paired


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a fresh output file.")
    with tempfile.TemporaryDirectory() as tmp:
        paired.HERE = Path(tmp)
        keys = paired.HERE / "e0/v1-dev"
        keys.mkdir(parents=True)
        shutil.copyfile(
            HERE.parent / "phase7/e0/v1-dev/evidence.json.gz", keys / "evidence.json.gz"
        )
        paired.BASE = subprocess.check_output(
            ["git", "rev-parse", "4bbfde0"], text=True
        ).strip()
        sys.argv[1] = subprocess.check_output(
            ["git", "rev-parse", args.candidate], text=True
        ).strip()
        paired.main()
        shutil.copyfile(paired.HERE / "paired.json", args.output)


if __name__ == "__main__":
    main()

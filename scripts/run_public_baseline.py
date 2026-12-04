"""Capture and independently grade public development and validation panels only."""

import argparse
import runpy
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=("v1", "crosswalk", "v2"))
    parser.add_argument("split", choices=("dev", "validation"))
    parser.add_argument("stage", choices=("collect", "grade"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument(
        "--revision", help="Git revision; defaults to working-tree backend"
    )
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=2)
    args = parser.parse_args()
    bench = args.root.resolve() / "benchmarks"
    destination = args.out.resolve() / f"{args.panel}-{args.split}"
    shared = ["--split", args.split, "--out", str(destination)]
    revision = ["--revision", args.revision] if args.revision else []
    if args.panel == "v1":
        if args.stage != "collect":
            parser.error(
                "The frozen V1 collector grades after it freezes all predictions."
            )
        if destination.exists():
            parser.error("V1 requires a fresh destination.")
        subprocess.run(
            [sys.executable, str(bench / "run.py"), *shared, *revision], check=True
        )
        return

    # The original V2 crosswalk's --split filter runs after loading every legacy
    # split. Narrow the evaluator's input selection before it opens any corpus.
    sys.path[:0] = [str(bench / "v2"), str(bench)]
    import reference_run

    reference_run.SPLITS = {args.split: reference_run.SPLITS[args.split]}
    runner = bench / "v2" / "run.py"
    sys.argv = [
        str(runner),
        args.stage,
        "--panel",
        "new" if args.panel == "v2" else "legacy",
        *shared,
        "--jobs",
        str(args.jobs),
        *revision,
    ]
    runpy.run_path(str(runner), run_name="__main__")


if __name__ == "__main__":
    main()

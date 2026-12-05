"""Capture the fixed 506 public predictions with isolated workers, then grade them."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Committed at 717a163, before the original V2 predictions.
CERT_HASH = "588ffba7908e959ebc0043ee55f1bff1c0d7108e7adbeaffe2aa37bf4e1cb2ac"
V1_SPLITS = ("dev", "validation", "final", "first-final", "archive-validation")
PUBLIC_PANELS = {
    "v1": V1_SPLITS,
    "crosswalk": V1_SPLITS[:3],
    "v2": V1_SPLITS[:2],
}


def run_panel(args, panel, split, stage):
    destination = args.out.resolve() / f"{panel}-{split}"
    bench = args.root.resolve() / "benchmarks"
    shared = ["--split", split, "--out", str(destination)]
    revision = ["--revision", args.revision] if args.revision else []
    if panel == "v1":
        if stage != "collect" or destination.exists():
            raise ValueError("V1 freezes and grades into a fresh destination.")
        command = [str(bench / "run.py"), *shared, *revision]
    else:
        suite = "new" if panel == "v2" else "legacy"
        command = [
            str(bench / "v2" / "run.py"),
            stage,
            "--panel",
            suite,
            *shared,
            "--jobs",
            str(args.jobs),
            *revision,
        ]
    print(json.dumps([sys.executable, *command], ensure_ascii=False), flush=True)
    subprocess.run([sys.executable, *command], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=(*PUBLIC_PANELS, "all"))
    parser.add_argument("split", choices=V1_SPLITS, nargs="?")
    parser.add_argument("stage", choices=("collect", "grade"), nargs="?")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--revision", help="Local Git backend revision")
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=2)
    args = parser.parse_args()
    cert = args.root / "benchmarks/v2/eligibility.json"
    if hashlib.sha256(cert.read_bytes()).hexdigest() != CERT_HASH:
        raise ValueError("The preregistered A certificates have changed.")
    if args.panel != "all":
        if args.split not in PUBLIC_PANELS[args.panel] or args.stage is None:
            parser.error("Select an available split and stage for this panel.")
        run_panel(args, args.panel, args.split, args.stage)
        return
    if args.split or args.stage:
        parser.error("The complete run includes all public splits and both stages.")
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("Use a fresh capture directory.")
    for panel, splits in PUBLIC_PANELS.items():
        for split in splits:
            run_panel(args, panel, split, "collect")
    for panel in ("crosswalk", "v2"):
        for split in PUBLIC_PANELS[panel]:
            run_panel(args, panel, split, "grade")


if __name__ == "__main__":
    main()

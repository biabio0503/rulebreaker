"""Diagnostic only: change one input policy on the six legacy development games."""

import argparse
import gzip
import importlib.util
import json
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
BENCH = ROOT / "benchmarks"
sys.path[:0] = [str(BENCH / "v2"), str(BENCH)]
import reference_run
from adjudicate import grade_trial, summarize
from panels import legacy_trials
from run import historical_backend

# Both historical runners have the filename run.py.
spec = importlib.util.spec_from_file_location("v2_capture", BENCH / "v2/run.py")
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)

BASE = "92a1eb4"


def inputs():
    reference_run.SPLITS = {"dev": 90}
    for trial in legacy_trials():
        # Keep the published opening-position rule and all its exceptions.
        # Only editions with an existing preservation policy get extra fields.
        required = trial.policy.get("required", [])
        if required:
            fields = yaml.safe_load(trial.reference)["state"]
            policy = trial.policy | {
                "required": required + ["state." + f for f in fields]
            }
            trial = replace(trial, policy=policy)
        yield trial


def collect(folder):
    folder.mkdir(parents=True, exist_ok=False)
    cases = {t.key: t.input("reference") for t in inputs()}
    with tempfile.TemporaryDirectory() as tmp:
        backend, rev = historical_backend(BASE, Path(tmp))
        empty = Path(tmp) / "empty"
        empty.mkdir()
        results = dict(capture.worker((k, p, backend, empty)) for k, p in cases.items())
    raw = gzip.compress(capture.canonical(results), mtime=0)
    (folder / "raw.json.gz").write_bytes(raw)
    meta = {
        "revision": rev,
        "mode": "reference",
        "split": "legacy-dev",
        "count": len(cases),
        "input_sha256": capture.sha(capture.canonical(cases)),
        "raw_sha256": capture.sha(raw),
    }
    (folder / "freeze.json").write_text(json.dumps(meta, indent=2) + "\n")


def grade(folder, baseline):
    raw = (folder / "raw.json.gz").read_bytes()
    assert (
        capture.sha(raw)
        == json.loads((folder / "freeze.json").read_bytes())["raw_sha256"]
    )
    observed = json.loads(gzip.decompress(raw))
    old = {
        r["id"]: r
        for r in json.loads(
            gzip.decompress((baseline / "crosswalk-dev/rows.json.gz").read_bytes())
        )
        if r["mode"] == "reference"
    }
    rows = [
        grade_trial(
            t,
            "reference",
            observed[t.key],
            {},
            {"status": old[t.key]["eligibility"]},
            {},
        )
        for t in inputs()
    ]
    assert len(rows) == len(old) == len(observed) == 90
    totals = {}
    for name, data in (("original", old.values()), ("supplemented", rows)):
        stats = summarize(list(data), False)
        totals[name] = {
            k: stats[k]
            for k in ("all_recall", "normal_fpr", "finding_precision", "replay")
        }
    diff = {k: [] for k in ("new", "lost", "new_normal_fp")}
    for row in rows:
        key = row["id"]
        if row["detected"] != old[key]["detected"]:
            diff["new" if row["detected"] else "lost"].append(key)
        if not row["positive"] and row["claims"] and not old[key]["claims"]:
            diff["new_normal_fp"].append(key)
    (folder / "grades.json.gz").write_bytes(
        gzip.compress(capture.canonical(rows), mtime=0)
    )
    (folder / "result.json").write_text(
        json.dumps({"totals": totals, "changes": diff}, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["collect", "grade"])
    parser.add_argument("out", type=Path)
    parser.add_argument("baseline", type=Path, nargs="?")
    args = parser.parse_args()
    if args.stage == "collect":
        collect(args.out)
    else:
        if not args.baseline:
            parser.error("grade needs the frozen baseline output directory")
        grade(args.out, args.baseline)

"""Paired rules-only ablation; detector workers see a single anonymous YAML each."""

import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
ROOT = BENCH.parent
sys.path.insert(0, str(BENCH))
from score import grade, summarize


def sha(data):
    return hashlib.sha256(data).hexdigest()


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(
            "Experiment adapter does not match this version of the product."
        )
    return text.replace(old, new)


def instrument(backend, worker):
    file = backend / "rulebreak/search/hunt.py"
    body = file.read_text()
    body = change(
        body,
        "from .progress import ForcedEdge",
        "from .boundary_experiment import BoundaryCollector\nfrom .progress import ForcedEdge",
    )
    body = change(
        body,
        "    progress_findings: tuple[ProgressFinding, ...] = ()",
        "    progress_findings: tuple[ProgressFinding, ...] = ()\n    boundary_words: tuple = ()",
    )
    body = change(
        body,
        "        self.engine, self.bounds, self.cancelled = engine, bounds, cancelled",
        "        self.engine, self.bounds, self.cancelled = engine, bounds, cancelled\n        self.boundaries = None",
    )
    body = change(
        body,
        "            accepted = True",
        """            accepted = True
            if self.boundaries is not None:
                self.boundaries.record(node.state, step, node.moves)
                if self.boundaries.truncated:
                    self.cutoff = "BOUNDARY_LIMIT"
                    return""",
    )
    body = change(
        body,
        "            tuple(self.progress.values()),",
        "            tuple(self.progress.values()),\n            self.boundaries.extra(self.violations) if self.boundaries is not None else (),",
    )
    body = change(
        body,
        "    *,\n    cancelled: Callable[[], bool] | None = None,",
        "    *,\n    cancelled: Callable[[], bool] | None = None,\n    record_boundaries: bool = False,",
    )
    body = change(
        body,
        "    return Exploration(engine, bounds, cancelled).run()",
        """    run = Exploration(engine,bounds,cancelled)
    if record_boundaries and engine.model.invariants:
        run.boundaries=BoundaryCollector(engine,bounds.max_states)
    return run.run()""",
    )
    file.write_text(body)
    shutil.copyfile(HERE / "collector.py", file.with_name("boundary_experiment.py"))
    w = change(
        worker.read_text(),
        "    hunt = run_hunt(engine, bounds)",
        "    hunt = run_hunt(engine, bounds, record_boundaries=True)",
    )
    worker.write_text(
        change(
            w,
            "for rule, word in hunt.violations.items():",
            "for rule, word in (*hunt.violations.items(), *hunt.boundary_words):",
        )
    )


def freeze_backend(destination):
    content = hashlib.sha256()
    for f in sorted((ROOT / "backend/rulebreak").rglob("*.py")):
        path = f.relative_to(ROOT / "backend")
        data = f.read_bytes()
        out = destination / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        content.update(str(path).encode() + b"\0" + data)
    return content.hexdigest()


def detect(backend, worker, cwd, source):
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(worker), str(backend)],
            input=source,
            text=True,
            check=False,
            capture_output=True,
            cwd=cwd,
            env={"PATH": os.defpath, "LANG": "C"},
            timeout=18,
        )
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT"}
    if proc.returncode:
        return {
            "status": "CRASH",
            "exit_code": proc.returncode,
            "error": proc.stderr[-1000:],
        }
    return json.loads(proc.stdout)


def archive(file, value):
    file.write_bytes(
        gzip.compress(
            json.dumps(
                value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode(),
            mtime=0,
        )
    )
    return sha(file.read_bytes())


def synthetic():
    import yaml

    data = {
        "schema_version": 1,
        "id": "signal-switch",
        "actors": ["operator"],
        "state": {"lamp": {"type": "bool", "initial": False}},
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"ticks": {"min": 0, "max": 0, "initial": 0}},
        "actions": [
            {"id": k, "effects": [{"set": "lamp", "value": True}]}
            for k in ("first", "second")
        ],
        "normal_actions": [],
        "invariants": ["not lamp"],
    }
    return yaml.safe_dump(data)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", choices=["dev", "validation", "primary"], default="dev")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    splits = ["dev", "validation", "final"] if args.split == "primary" else [args.split]
    cases = sorted(
        [
            c
            for split in splits
            for p in (BENCH / "ground_truth" / split).glob("*.json")
            for c in json.loads(p.read_bytes())
            if c["split"] == split
        ],
        key=lambda c: c["id"],
    )
    if len(cases) != {"dev": 90, "validation": 30, "primary": 150}[args.split]:
        raise ValueError("Unexpected corpus denominator")
    raw = {"baseline": {}, "boundaries": {}}
    corpus = hashlib.sha256()
    with tempfile.TemporaryDirectory(prefix="rulebreak-invariant-ablation-") as temp:
        scratch = Path(temp)
        cwd = scratch / "empty"
        cwd.mkdir()
        base = scratch / "baseline/backend"
        alt = scratch / "boundaries/backend"
        base_hash = freeze_backend(base)
        shutil.copytree(base, alt)
        workers = {}
        for tag, folder in (("baseline", base), ("boundaries", alt)):
            w = folder.parent / "worker.py"
            shutil.copyfile(BENCH / "worker.py", w)
            workers[tag] = w
        instrument(alt, workers["boundaries"])
        synthetic_counts = []
        for tag, folder in (("baseline", base), ("boundaries", alt)):
            demo = detect(folder, workers[tag], cwd, synthetic())
            synthetic_counts.append(
                len([r for r in demo["reports"] if r["kind"] == "invariant"])
            )
        if synthetic_counts != [1, 2]:
            raise ValueError(f"Synthetic acceptance failed: {synthetic_counts}")
        for i, case in enumerate(cases):
            cid = case["id"]
            source = (BENCH / "mutations" / (cid + ".yaml")).read_text()
            digest = sha(source.encode())
            if digest != case["sha256"]:
                raise ValueError("Input archive digest mismatch")
            corpus.update(cid.encode() + digest.encode())
            # Alternate order to reduce systematic warm-cache/order effects.
            tags = (
                ("baseline", "boundaries") if i % 2 == 0 else ("boundaries", "baseline")
            )
            for tag in tags:
                raw[tag][cid] = detect(
                    base if tag == "baseline" else alt, workers[tag], cwd, source
                )
        versions = {
            "base_backend_sha256": base_hash,
            "baseline_hunt_sha256": sha(
                (base / "rulebreak/search/hunt.py").read_bytes()
            ),
            "experimental_hunt_sha256": sha(
                (alt / "rulebreak/search/hunt.py").read_bytes()
            ),
            "workers": {tag: sha(w.read_bytes()) for tag, w in workers.items()},
        }
    hashes = {
        tag: archive(args.out / (tag + "-outputs.json.gz"), outputs)
        for tag, outputs in raw.items()
    }
    print(
        f"Frozen both outputs for {len(cases)} anonymous cases; starting unchanged scoring.",
        flush=True,
    )
    rows = {
        tag: [grade(c, outputs[c["id"]]) for c in cases] for tag, outputs in raw.items()
    }
    old, new = rows["baseline"], rows["boundaries"]
    extra = matched = missing = 0
    for a, b in zip(old, new, strict=True):
        # Frozen worker retains legacy list order except that new invariant reports
        # precede pairs/progress; preserve multiplicities when checking inclusion.
        key = lambda r: (r["kind"], r["rule"], json.dumps(r["moves"], sort_keys=True))
        ar = raw["baseline"][a["id"]].get("reports", [])
        br = raw["boundaries"][b["id"]].get("reports", [])
        seen = {key(r) for r in ar}
        missing += len(seen - {key(r) for r in br})
        for report, claim in zip(br, b["claims"], strict=True):
            if key(report) not in seen:
                extra += 1
                matched += int(claim["matched"])
    metrics = {
        "split": args.split,
        "cases": len(cases),
        "source_input_sha256": corpus.hexdigest(),
        "code": versions,
        "experiment_files": {
            name: sha((HERE / name).read_bytes()) for name in ("collector.py", "run.py")
        },
        "scorer_sha256": sha((BENCH / "score.py").read_bytes()),
        "example_warnings": synthetic_counts,
        "outputs_sha256": hashes,
        "grades_sha256": {
            tag: archive(args.out / (tag + "-grades.json.gz"), r)
            for tag, r in rows.items()
        },
        "extra_warnings": extra,
        "matched_extra_warnings": matched,
        "missing_baseline_warnings": missing,
        "newly_detected": sum(
            not a["detected"] and b["detected"] for a, b in zip(old, new, strict=True)
        ),
        "lost_detections": sum(
            a["detected"] and not b["detected"] for a, b in zip(old, new, strict=True)
        ),
        "cutoffs": {
            tag: {
                v: sum(r.get("cutoff") == v for r in records.values())
                for v in sorted(
                    {r.get("cutoff") for r in records.values() if r.get("cutoff")}
                )
            }
            for tag, records in raw.items()
        },
        "summaries": {tag: summarize(r) for tag, r in rows.items()},
    }
    (args.out / "summary.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                k: metrics[k]
                for k in (
                    "extra_warnings",
                    "matched_extra_warnings",
                    "missing_baseline_warnings",
                    "newly_detected",
                    "lost_detections",
                    "cutoffs",
                )
            }
        )
    )
    for tag, m in metrics["summaries"].items():
        print(
            tag,
            json.dumps(
                {
                    k: m[k]
                    for k in (
                        "precision",
                        "claim_precision",
                        "recall",
                        "f1",
                        "status",
                        "false_positive_rate",
                        "analysis_ms",
                        "max_rss_bytes",
                    )
                },
                ensure_ascii=False,
            ),
        )


if __name__ == "__main__":
    main()

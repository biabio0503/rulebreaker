"""Aggregate frozen public scores without changing their case or warning denominators."""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("scripts", "benchmarks/v2", "benchmarks")]
import reference_run
from adjudicate import typed
from oracle import Reference, expression
from panels import panel_trials
from score import flat
from summarize_public_baseline import audit_witnesses, graph_claim

MODES = {"rules": "A", "intent": "B", "reference": "C"}
UNCERTAIN = {
    "NEEDS_INTENT",
    "POTENTIAL_RISK",
    "INCONCLUSIVE",
    "UNSUPPORTED",
    "BOUNDED_NO_FINDING",
}


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def audit_v1(case, raw):
    engine = Reference(
        yaml.safe_load(
            (ROOT / "benchmarks/mutations" / (case["id"] + ".yaml")).read_bytes()
        )
    )
    valid = 0
    for report in raw.get("reports", []):
        states, allowed = engine.replay(report["moves"])
        replay = typed(allowed, report["allowed"]) and typed(
            states, flat(report["states"])
        )
        if report["kind"] == "invariant":
            actor, _, index = report["rule"].rsplit(".", 2)
            violated = not expression(
                engine.model["invariants"][int(index)], states[-1][actor]
            )
        elif report["kind"] in {"deadlock", "closed_cycle"}:
            violated = graph_claim(engine, report)
        else:
            raise ValueError("Unexpected V1 claim kind " + report["kind"])
        valid += bool(replay and all(allowed) and violated)
    return valid


def panels(folder):
    records = []
    meta = {}
    for split in ("dev", "validation", "final", "first-final", "archive-validation"):
        tag = "v1-" + split
        path = folder / tag
        raw = read(path / "evidence.json.gz")
        for row in read(path / "cases.json"):
            meta[row["id"]] = row["category"], row["level"]
            records.append(
                row
                | {
                    "panel": tag,
                    "mode": "V1",
                    "positive": row["role"] == "mutant",
                    "cause": row["identified"],
                    "rss": row["peak_rss_bytes"],
                    "valid": audit_v1(row, raw[row["id"]]),
                    "explained": None,
                }
            )
    for split, count in (("dev", 90), ("validation", 30), ("final", 30)):
        reference_run.SPLITS = {split: count}
        panels_for_split = [("crosswalk", "legacy")]
        if split != "final":
            panels_for_split.append(("v2", "new"))
        for prefix, panel in panels_for_split:
            tag = prefix + "-" + split
            path = folder / tag
            assert (
                hashlib.sha256((path / "raw.json.gz").read_bytes()).hexdigest()
                == read(path / "freeze.json")["raw_sha256"]
            )
            raw = read(path / "raw.json.gz")
            trials = {t.key: t for t in panel_trials(panel) if t.split == split}
            rows = read(path / "rows.json.gz")
            assert len(trials) * 3 == len(raw) == len(rows)
            for row in rows:
                trial = trials[row["id"]]
                mode = row["mode"]
                tally = audit_witnesses(trial, mode, raw[trial.key + "/" + mode])
                assert tally["confirmed_explanations"] == len(row["claims"])
                category, level = meta.get(trial.key, ("unrated", "unrated"))
                records.append(
                    row
                    | {
                        "mode": MODES[mode],
                        "panel": tag,
                        "category": category,
                        "level": level,
                        "rss": row["rss_bytes"],
                        "valid": tally["explained"],
                        "explained": tally["explained"],
                    }
                )
    return records


def summary(rows):
    v1 = rows[0]["mode"] == "V1"
    positives = [r for r in rows if r["positive"]]
    hits = sum(r["detected"] for r in positives)
    claims = [c for row in rows for c in row["claims"]]
    wrong = sum(
        bool(r["claims"]) and not r["detected"]
        if v1
        else any(not c["matched"] for c in r["claims"])
        for r in rows
    )
    times = sorted(r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None)
    alarm_den = hits + wrong
    cause = sum(r["cause"] for r in positives)
    out = {
        "rows": len(rows),
        "warning_precision": [
            sum(
                bool(c["matched"])
                for r in rows
                if not v1 or r["status"] == "COMPLETE"
                for c in r["claims"]
            ),
            len(claims),
        ],
        "valid_warning": [sum(r["valid"] for r in rows), len(claims)],
        "case_precision": [hits, alarm_den],
        "recall": [hits, len(positives)],
        "f1": 2 * hits / (alarm_den + len(positives))
        if alarm_den + len(positives)
        else None,
        "normal_fpr": [
            sum(not r["positive"] and bool(r["claims"]) for r in rows),
            len(rows) - len(positives),
        ],
        "cause": [cause, len(positives)],
        "exact_cause_among_hits": [cause, hits],
        "structured_explanation": None
        if v1
        else [sum(r["explained"] for r in rows), len(claims)],
        "confirmed_replay": [sum(c["replayed"] for c in claims), len(claims)],
        "median_ms": median(times) if times else None,
        "p95_ms": times[math.ceil(len(times) * 0.95) - 1] if times else None,
        "max_rss_mib": max(r["rss"] or 0 for r in rows) / 2**20,
        "timed_rows": len(times),
        "uncertain": [
            sum(
                r["status"] != "COMPLETE" if v1 else r["status"] in UNCERTAIN
                for r in rows
            ),
            len(rows),
        ],
        "inconclusive": [sum(r["status"] == "INCONCLUSIVE" for r in rows), len(rows)],
        "unsupported": [
            sum(
                r["status"] == "UNSUPPORTED"
                or str(r.get("reason")).startswith("unsupported")
                for r in rows
            ),
            len(rows),
        ],
        "statuses": dict(Counter(r["status"] for r in rows)),
    }
    if not v1:
        eligible = [r for r in positives if r["eligibility"] == "eligible"]
        out["eligible"] = [sum(r["detected"] for r in eligible), len(eligible)]
        out["unadjudicated"] = sum(
            r["eligibility"] == "unadjudicated" for r in positives
        )
    for field in ("category", "game", "level"):
        strata = defaultdict(list)
        for r in positives:
            strata[str(r[field])].append(r)
        out["by_" + field] = {
            k: [sum(r["detected"] for r in group), len(group)]
            for k, group in sorted(strata.items())
        }
    return out


def integrate(folder):
    groups = defaultdict(lambda: defaultdict(list))
    for r in panels(folder):
        mode, panel = r["mode"], r["panel"]
        groups[panel][mode].append(r)
        if r["split"] in {"dev", "validation"}:
            groups["development-validation"][mode].append(r)
        if r["split"] in {"dev", "validation", "final"}:
            groups["primary-public"][mode].append(r)
            if not panel.startswith("v2-"):
                groups["legacy-150"][mode].append(r)
        if panel.startswith("v1-"):
            groups["v1-including-archives"][mode].append(r)
    return {
        k: {m: summary(rs) for m, rs in modes.items()} for k, modes in groups.items()
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    print(json.dumps(integrate(folder), indent=2, sort_keys=True))

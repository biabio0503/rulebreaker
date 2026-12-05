"""Offline independent resource grading. Product package is never imported."""

import argparse
import gzip
import hashlib
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

import yaml

from panel import cases

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
from adjudicate import replay
from oracle import Reference


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def sums(model, state, weights):
    return {
        k: sum(
            row[k]
            for row in (
                list(state.values())[:1]
                if model["state"].get(k, {}).get("scope") == "shared"
                else state.values()
            )
        )
        for k in weights
    }


def same(a, b):
    return canonical(a) == canonical(b)


def check(warning, relation, c):
    w = warning["witness"]
    word = w["moves"]
    weights = relation["weights"]
    if not word or c.model.get("outcomes") or c.model.get("setup"):
        return False
    frames_ok = replay(c, word, w["trace"], w["initial"])
    states, accepted = c.replay(word)
    values = [sums(c.model, state, weights) for state in states]
    totals = [sum(row[k] * v for k, v in weights.items()) for row in values]
    action = word[-1]["action"]
    return bool(
        frames_ok
        and all(accepted)
        and w["certainty"] == "POTENTIAL_RISK"
        and w["basis"] == "inferred"
        and w["actor"] == word[-1]["actor"]
        and action in relation["checked_actions"]
        and w["condition"]["action"] == action
        and w["condition"]["weights"] == weights
        and w["first_violation_step"] == len(word)
        and all(
            a["action"] != action or totals[i] == totals[i + 1]
            for i, a in enumerate(word[:-1])
        )
        and same(values[-2:], [warning["before"], warning["after"]])
        and same(totals[-2:], [w["expected"], w["actual"]])
        and warning["difference"] == totals[-1] - totals[-2] != 0
    )


def stats(values):
    if not values:
        return {}
    return {
        "n": len(values),
        "median": statistics.median(values),
        "p95": sorted(values)[math.ceil(0.95 * len(values)) - 1],
        "max": max(values),
    }


def grade(capture):
    proof = json.loads((capture / "freeze.json").read_bytes())
    blob = (capture / "raw.json.gz").read_bytes()
    assert hashlib.sha256(blob).hexdigest() == proof["raw_sha256"]
    assert (
        proof["tools"]["grade.py"]
        == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    )
    from capture import inputs

    sources = inputs(proof["panel"])
    assert proof["source_sha256"] == {
        k: hashlib.sha256(v.encode()).hexdigest() for k, v in sources.items()
    }
    data = json.loads(gzip.decompress(blob))
    assert (
        len(data)
        == len(sources) * len(proof["arms"])
        == len({(r["arm"], r["id"]) for r in data})
    )
    labels = (
        {c.identifier: c for c in cases(proof["panel"])}
        if proof["panel"] in ("dev", "validation")
        else {}
    )
    marks = []
    for row in data:
        ident = row["id"]
        out = row["product"]
        case = labels.get(ident)
        targets = {case.target: case.cause} if case and case.target else {}
        if case and case.scenario == "two_outliers":
            targets["spill"] = ("actions", 4, "effects", 1, "value")
        model = yaml.safe_load(sources[ident])
        oracle = Reference(model)
        for actor, pos in oracle.initial.items():
            pos.setdefault("active_player", actor)
        rels = out.get("relations", [])
        warnings = out.get("warnings", [])
        keys = [canonical(r["weights"]) for r in rels]
        ok = []
        hit = []
        correct_causes = []
        actions = []
        for warning in warnings:
            rel = rels[warning["relation"]]
            w = warning["witness"]
            action = w["moves"][-1]["action"]
            verified = check(warning, rel, oracle)
            actions.append(action)
            ok.append(verified)
            correct = bool(
                case
                and verified
                and action in targets
                and rel["weights"] == case.weights
            )
            hit.append(action if correct else None)
            paths = {tuple(p["path"]) for p in warning["cause_candidates"]}
            if correct and paths == {targets[action]}:
                correct_causes.append(action)
        control_events = []
        confirmed_events = []
        prior_resource = []
        for w in out.get("findings", []):
            if not w["moves"]:
                continue
            m = w["moves"][-1]
            action = m["action"]
            if action not in targets or not replay(
                oracle, w["moves"], w["trace"], w["initial"]
            ):
                continue
            states, allowed = oracle.replay(w["moves"])
            if not all(allowed):
                continue
            before, after = [sums(model, s, case.weights) for s in states[-2:]]
            if sum((after[k] - before[k]) * v for k, v in case.weights.items()) == 0:
                continue
            control_events.append(action)
            if w["certainty"] == "CONFIRMED":
                confirmed_events.append(action)
            if (
                w["kind"] == "resource_conservation"
                and w["condition"]["weights"] == case.weights
            ):
                prior_resource.append(action)
        marks.append(
            dict(
                id=ident,
                arm=row["arm"],
                available=("warnings" in out or "findings" in out),
                warnings=len(warnings),
                actions=actions,
                replayed=sum(ok),
                targets=sorted(targets),
                hits=sorted(set(x for x in hit if x)),
                hit_warnings=sum(x is not None for x in hit),
                causes=sorted(set(correct_causes)),
                relations=len(keys),
                correct_relations=sum(
                    case is not None and r["weights"] == case.weights for r in rels
                ),
                duplicate_relations=len(keys) - len(set(keys)),
                control_events=control_events,
                confirmed_events=confirmed_events,
                prior_resource=prior_resource,
                confirmed=sum(
                    w["certainty"] == "CONFIRMED" for w in out.get("findings", [])
                ),
                other_risk=sum(
                    w["certainty"] == "POTENTIAL_RISK" for w in out.get("findings", [])
                ),
                scoped_actions=sum(len(r["checked_actions"]) for r in rels),
                reason=out.get("reason"),
                limits=out.get("limits", []),
                elapsed_ms=out.get("elapsed_ms"),
                wall_ms=row["process_wall_ms"],
                rss_bytes=out.get("rss_bytes"),
            )
        )
    summary = {}
    for arm in proof["arms"]:
        rows = [r for r in marks if r["arm"] == arm]
        sums_ = {
            k: sum(r[k] for r in rows)
            for k in [
                "available",
                "warnings",
                "replayed",
                "hit_warnings",
                "relations",
                "correct_relations",
                "duplicate_relations",
                "confirmed",
                "other_risk",
            ]
        }
        positive = [r for r in rows if r["targets"]]
        negative = [r for r in rows if not r["targets"]]
        found = {(r["id"], k) for r in rows for k in r["hits"]}
        overlap = lambda arms, key: {
            (r["id"], k) for r in marks if r["arm"] in arms for k in r[key]
        }
        previous = overlap(["first", "integrated", "off"], "confirmed_events")
        sym = overlap(["symmetry"], "control_events")
        summary[arm] = {
            **sums_,
            "models": len(rows),
            "positive": len(positive) if labels else None,
            "targets": sum(len(r["targets"]) for r in rows) if labels else None,
            "hits": len(found) if labels else None,
            "all_targets": sum(r["targets"] == r["hits"] for r in positive),
            "exact_cause_models": sum(r["targets"] == r["causes"] for r in positive),
            "exact_cause_targets": sum(len(r["causes"]) for r in rows),
            "normal_models": len(negative) if labels else None,
            "normal_warned": sum(r["warnings"] > 0 for r in negative)
            if labels
            else None,
            "symmetry_same_target_edge": len(found & sym)
            if "symmetry" in proof["arms"]
            else None,
            "new_vs_prior_even_if_any_warning_on_same_edge": len(found - previous - sym)
            if {"first", "integrated", "off", "symmetry"} <= set(proof["arms"])
            else None,
            "elapsed_ms": stats(
                [r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None]
            ),
            "process_wall_ms": stats([r["wall_ms"] for r in rows]),
            "rss_mib": stats(
                [r["rss_bytes"] / 1024**2 for r in rows if r["rss_bytes"]]
            ),
            "reasons": dict(Counter(r["reason"] for r in rows)),
        }
    (capture / "grades.json.gz").write_bytes(
        gzip.compress(canonical(marks).encode(), mtime=0)
    )
    (capture / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("capture", type=Path)
    grade(p.parse_args().capture)

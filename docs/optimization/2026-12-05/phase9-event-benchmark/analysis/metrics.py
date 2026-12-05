"""Aggregate frozen independent grades, never derive labels from product predictions."""

import gzip
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from statistics import median

from board import board, contract_scope, length_band, site_group, spread, stratum

BASE = Path(__file__).resolve().parents[1]
SEED = 20261205


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def rate(n, d):
    return {"n": n, "d": d, "rate": n / d if d else None}


def group(rows, key):
    buckets = defaultdict(list)
    for row in rows:
        buckets[str(row[key])].append(row)
    return dict(sorted(buckets.items()))


def costs(values):
    sample = sorted(v for v in values if isinstance(v, (int, float)))
    return {
        "measured": len(sample),
        "p50": median(sample) if sample else None,
        **{
            f"p{q}": sample[math.ceil(len(sample) * q / 100) - 1] if sample else None
            for q in (95, 99)
        },
    }


def counts(rows):
    pos = [r for r in rows if r["positive"]]
    neg = [r for r in rows if not r["positive"]]
    cert = [r for r in pos if r["a_eligible"]]
    claims = [c for r in rows for c in r["claims"]]
    risks = [c for r in rows for c in r["risks"]]
    coverage = [c for r in rows for c in r["coverage"]]
    tp = sum(bool(r["detected"]) for r in pos)
    wrong = sum(any(not c["matched"] for c in r["claims"]) for r in rows)
    fp = sum(bool(r["claims"]) for r in neg)
    bin_tp = sum(bool(r["claims"]) for r in pos)
    tn = len(neg) - fp
    hits_with_cause = sum(bool(r["cause"]) for r in pos)
    explained = [c for c in claims if c["explanation"] is not None]
    vac = [c for c in coverage if c["expected_vacuous"] is not None]
    compared = [c for c in vac if c["predicted_vacuous"] is not None]
    actual_vacuous = [c for c in vac if c["expected_vacuous"]]
    rms = [r["rss_bytes"] for r in rows if r["rss_bytes"] is not None]
    return {
        "cases": len(rows),
        "positive": len(pos),
        "normal": len(neg),
        "alerts_with_wrong_confirmation": wrong,
        "recall": rate(tp, len(pos)),
        "eligible_recall": rate(sum(bool(r["detected"]) for r in cert), len(cert))
        if rows and rows[0]["mode"] == "A"
        else rate(0, 0),
        "precision": rate(tp, tp + wrong),
        "warning_precision": rate(sum(bool(c["matched"]) for c in claims), len(claims)),
        "f1": rate(2 * tp, tp + wrong + len(pos)) if tp + wrong and pos else rate(0, 0),
        "normal_fpr": rate(fp, len(neg)),
        "cause_all": rate(hits_with_cause, len(pos)),
        "cause_hit": rate(hits_with_cause, tp),
        "replay": rate(sum(bool(c["replayed"]) for c in claims), len(claims)),
        "explanation": rate(
            sum(bool(c["explanation"]) for c in explained), len(explained)
        ),
        "explanation_graph": rate(
            sum(c.get("graph_explanation") is True for c in claims),
            sum(c.get("graph_explanation") is not None for c in claims),
        ),
        "explanation_all": rate(
            sum(bool(c["explanation"] or c.get("graph_explanation")) for c in claims),
            len(claims),
        ),
        "binary": {
            "TP": bin_tp,
            "FP": fp,
            "FN": len(pos) - bin_tp,
            "TN": tn,
            "precision": rate(bin_tp, bin_tp + fp),
            "sensitivity": rate(bin_tp, len(pos)),
            "specificity": rate(tn, len(neg)),
            "accuracy": rate(bin_tp + tn, len(rows)),
            "balanced_accuracy": rate(
                bin_tp * len(neg) + tn * len(pos), 2 * len(pos) * len(neg)
            ),
        },
        "risk_recall": rate(sum(bool(r["risk_detected"]) for r in pos), len(pos)),
        "risk_precision": rate(sum(bool(c["matched"]) for c in risks), len(risks)),
        "risk_normal": rate(sum(bool(r["risks"]) for r in neg), len(neg)),
        "risk_replay": rate(sum(bool(c["replayed"]) for c in risks), len(risks)),
        "supplemental_minimal_cause": rate(
            sum(any(a["exact"] for a in r["cause_analysis"]) for r in pos), len(pos)
        ),
        "coverage_dynamic_applications_exact": rate(
            sum(c["applications"] == c["expected_opportunities"] for c in coverage),
            len(coverage),
        ),
        "risk_count_by_lane": dict(Counter(c["lane"] for c in risks)),
        "risk_hit_by_lane": dict(Counter(c["lane"] for c in risks if c["matched"])),
        "contract_applied": rate(
            sum(bool(c["applied"]) for c in coverage), len(coverage)
        ),
        "vacuity_accuracy": rate(
            sum(c["vacuity_correct"] is True for c in vac), len(vac)
        ),
        "vacuity_graded": rate(len(compared), len(vac)),
        "vacuity_recall": rate(
            sum(c["predicted_vacuous"] is True for c in actual_vacuous),
            len(actual_vacuous),
        ),
        "runtime_ms": costs(r["elapsed_ms"] for r in rows),
        "wall_ms": costs(r["wall_ms"] for r in rows),
        "max_rss_bytes": max(rms, default=None),
        "rss_measured": len(rms),
        "timeout": rate(
            sum(
                r["status"] == "TIMEOUT"
                or r["reason"] in {"timeout", "process_timeout", "time_limit"}
                for r in rows
            ),
            len(rows),
        ),
        "incomplete": rate(
            sum(r["search_extent"] != "exhaustive" for r in rows), len(rows)
        ),
        "extent": dict(Counter(r["search_extent"] for r in rows)),
        "status": dict(Counter(r["status"] for r in rows)),
    }


def bootstrap(rows):
    """Resample family clusters inside domain, using equal family-selection probability."""
    blocks = []
    for members in group(rows, "domain").values():
        block = []
        for fam in group(members, "family").values():
            m = counts(fam)
            block.append(
                (
                    m["recall"]["n"],
                    m["positive"],
                    m["alerts_with_wrong_confirmation"],
                    m["normal_fpr"]["n"],
                    m["normal"],
                )
            )
        blocks.append(block)
    rng = Random(SEED)
    samples = defaultdict(list)
    for _ in range(4000):
        clusters = [rng.choice(block) for block in blocks for _ in block]
        tp, p, wrong, fp, n = map(sum, zip(*clusters))
        for key, num, den in (
            ("recall", tp, p),
            ("precision", tp, tp + wrong),
            ("f1", 2 * tp, p + tp + wrong),
            ("normal_fpr", fp, n),
        ):
            if den and (key != "f1" or tp + wrong):
                samples[key].append(num / den)
    return {
        "families": sum(map(len, blocks)),
        "method": "within-domain family cluster percentile; 4000 draws",
        "seed": SEED,
        **{
            k: {
                "low": sorted(v)[math.ceil(0.025 * len(v)) - 1],
                "high": sorted(v)[math.ceil(0.975 * len(v)) - 1],
                "valid_draws": len(v),
            }
            for k, v in samples.items()
        },
    }


def collect():
    rows = read(BASE / "grades/first.json.gz")
    raw = read(BASE / "raw/first/predictions.json.gz")
    modes = group(rows, "mode")
    assert set(modes) == {"A", "B"} and len(raw) == len(rows) == 150
    assert len({(r["id"], r["mode"]) for r in rows}) == 150
    configurations = {}
    for r in rows:
        i = r["id"]
        if i not in configurations:
            model = read(BASE / "inputs/models" / (i + ".json"))
            props = read(BASE / "inputs/contracts" / (i + ".json"))
            scope = contract_scope(model, props)
            configurations[i] = {
                "actions": len(model["actions"]),
                "variables": len(model["state"]),
                "actors": len(model["actors"]),
                "obligations": len(props),
                "model_assertions": len(model.get("invariants", []))
                + len(model.get("obligations", [])),
                **scope,
            }
        pkt = raw[i + "/" + r["mode"]]["e0"]
        r["product_states"] = pkt.get("states")
    event = {}
    for mode, members in modes.items():
        assert len(members) == 75 and sum(r["positive"] for r in members) == 50
        event[mode] = {"overall": counts(members)}
        for field in ("domain", "split", "difficulty", "defect_type", "family"):
            event[mode][field] = {
                k: counts(v) for k, v in group(members, field).items()
            }
        event[mode]["domain_split"] = {
            k: {s: counts(ss) for s, ss in group(v, "split").items()}
            for k, v in group(members, "domain").items()
        }
        event[mode]["feature_tags"] = {
            str(tag): counts([r for r in members if tag in r["tags"]])
            for tag in sorted({t for r in members for t in r["tags"]})
        }
        event[mode]["confidence_intervals"] = {
            k: bootstrap(v)
            for k, v in {"overall": members, **group(members, "split")}.items()
        }
    b = modes["B"]
    oracle = {c["id"]: c for c in read(BASE / "oracle/cases.json")}
    matched = defaultdict(list)
    for r in b:
        if r["positive"] and r["product_states"] is not None:
            s, d = stratum(r["product_states"], configurations[r["id"]]["obligations"])
            c = oracle[r["id"]]
            for key in (
                s,
                d,
                s + "/" + d,
                site_group(c["causes"]),
                length_band(len(c["witness"])),
            ):
                matched[key].append(r)
    complexity = {
        k: spread(c[k] for c in configurations.values())
        for k in (
            "actions",
            "variables",
            "actors",
            "model_assertions",
            "obligations",
            "fields_named",
        )
    }
    complexity["states"] = spread(r["product_states"] for r in b)
    complexity["reachable_states"] = spread(
        r["complexity"]["reachable_states"] for r in b
    )
    complexity["witness"] = spread(
        r["complexity"]["witness_length"] for r in b if r["positive"]
    )
    duty_kinds = Counter()
    for c in configurations.values():
        duty_kinds.update(c["kinds"])
    return {
        "product": "4dd5ba2b830bafd845a8d8c4d591f9ea8a77836a",
        "primary_runs": 150,
        "repeat_runs": 150,
        "event": event,
        "complexity_B": complexity,
        "B_static_field_exposure": rate(
            sum(c["fields_named"] for c in configurations.values()),
            sum(c["variables"] for c in configurations.values()),
        ),
        "B_duty_kind_instances": dict(duty_kinds),
        "event_strata_B_positive": {k: counts(v)["recall"] for k, v in matched.items()},
        "board": board(),
        "E2": {
            "status": "unverified",
            "independently_approved_additional_contracts": 0,
        },
    }


if __name__ == "__main__":
    print(json.dumps(collect(), sort_keys=True, ensure_ascii=False, indent=2))

"""Evaluate frozen E0 prediction/grade pairs without exposing validation case labels.

Run from the repository root with the project's Python environment. The two
capture directories must have been collected and graded by the official CLI.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median


def rate(numerator, denominator):
    return {"n": numerator, "d": denominator}


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def without(mapping, excluded):
    return {name: value for name, value in mapping.items() if name not in excluded}


def detection_payload(output, legacy, cause_fields):
    normalized = without(output, {"elapsed_ms", "rss_bytes", "peak_rss_bytes"})
    if not legacy:
        if normalized.get("witness"):
            normalized["witness"] = without(normalized["witness"], cause_fields)
        if "findings" in normalized:
            normalized["findings"] = [
                without(w, cause_fields) for w in normalized["findings"]
            ]
    return normalized


def detection_grade(row, legacy):
    normalized = without(row, {"elapsed_ms", "rss_bytes", "peak_rss_bytes"})
    if not legacy:
        normalized.pop("cause")
        normalized["claims"] = [without(c, {"locations"}) for c in row["claims"]]
    return normalized


def path_kind(path):
    parts = path.split(".")
    if len(parts) < 3 or parts[0] != "actions":
        return parts[0]
    if parts[2] == "effects" and len(parts) > 3:
        return "effect_" + parts[-1] if not parts[-1].isdigit() else "effect_node"
    return parts[2]


def score_locations(row, trial, counters):
    expected = set(trial.edits)
    submitted = {
        location
        for claim in row["claims"]
        if claim["matched"]
        for location in claim["locations"]
    }
    check(
        row["cause"] == (row["detected"] and submitted == expected),
        "Official cause grade mismatch",
    )
    if row["positive"] and len(expected) >= 2:
        counters["multi_site_positives"] += 1
    if not row["detected"]:
        return
    extras = submitted - expected
    missing = expected - submitted
    overlap = submitted & expected
    counters.update(
        v2_detections=1,
        exact=int(row["cause"]),
        extra_rows=int(bool(extras)),
        missing_rows=int(bool(missing)),
        only_extras=int(bool(extras) and not missing),
        disjoint=int(not overlap),
        matched_sites=len(overlap),
        extra_sites=len(extras),
        missing_sites=len(missing),
        predicted_sites=len(submitted),
        registered_sites=len(expected),
        multi_site_detected=int(len(expected) >= 2),
        multi_site_exact=int(len(expected) >= 2 and row["cause"]),
    )
    for label, sites in (("extra", extras), ("missing", missing)):
        for location in sites:
            counters[label + "/" + path_kind(location)] += 1


def score_adapter(row, output, counters):
    if not row["detected"]:
        return
    matched = [
        report
        for claim, report in zip(row["claims"], output["reports"], strict=True)
        if claim["matched"]
    ]
    fields_present = any(r.get("category") and r.get("locations") for r in matched)
    counters.update(
        v1_detections=1,
        v1_with_family_and_locations=int(fields_present),
        v1_missing_family_or_locations=int(not fields_present),
        v1_official_source_matches=int(row["identified"]),
    )


def normalize_for_summary(row, output, trial):
    from summarize_public_baseline import audit_v1, audit_witnesses

    if trial is None:
        return row | {
            "mode": "V1",
            "positive": row["role"] == "mutant",
            "cause": row["identified"],
            "states": row["visited"],
            "transitions": None,
            "reason": output.get("cutoff"),
            "rss_bytes": row.get("peak_rss_bytes"),
            "explained": None,
            "explanation_claims": 0,
            "witness_audit": audit_v1(row["id"], output),
        }
    audit = audit_witnesses(trial, row["mode"], output)
    return row | {
        "mode": {"rules": "A", "intent": "B"}[row["mode"]],
        "witness_audit": audit,
        "explained": audit["explained"],
        "explanation_claims": audit["confirmed_explanations"],
    }


def profile(rows, locations):
    from summarize_public_baseline import summary

    metrics = summary(rows)
    keep = (
        "predictions",
        "positives",
        "controls",
        "recall",
        "source_accuracy",
        "source_accuracy_among_detections",
        "case_precision",
        "warning_precision",
        "normal_fpr",
        "confirmed_replay",
        "all_raw_strict_replay",
        "independent_graph_proofs",
        "structured_explanation_accuracy",
        "timeout_fraction",
        "runtime_ms",
        "max_rss_bytes",
        "states",
        "transitions",
    )
    out = {name: metrics[name] for name in keep}
    c = locations
    if c["v2_detections"]:
        out.update(
            excessive_rows_per_detection=rate(c["extra_rows"], c["v2_detections"]),
            missing_rows_per_detection=rate(c["missing_rows"], c["v2_detections"]),
            excessive_sites_per_prediction=rate(c["extra_sites"], c["predicted_sites"]),
            missing_sites_per_registered=rate(
                c["missing_sites"], c["registered_sites"]
            ),
            multi_site_exact_per_positive=rate(
                c["multi_site_exact"], c["multi_site_positives"]
            ),
            multi_site_exact_per_detection=rate(
                c["multi_site_exact"], c["multi_site_detected"]
            ),
        )
    out["source_counts"] = dict(sorted(c.items()))
    return out


def collect_pair(before, after, panel, groups, cause_fields):
    from compare_ab_baseline import canonical, read, snapshot
    from panels import panel_trials

    base_name, split = panel.split("-", 1)
    legacy = base_name == "v1"
    raw_file = "evidence.json.gz" if legacy else "raw.json.gz"
    grade_file = "cases.json" if legacy else "rows.json.gz"
    proof_file = "summary.json" if legacy else "freeze.json"
    dirs = (before / panel, after / panel)
    lhs, rhs = [snapshot(folder, legacy) for folder in dirs]
    check(lhs[0].keys() == rhs[0].keys(), panel + " case set changed")
    proofs = [read(folder / proof_file) for folder in dirs]
    fixed = (
        ("corpus_sha256", "limits")
        if legacy
        else (
            "panel",
            "split",
            "count",
            "input_sha256",
            "worker_sha256",
            "contract_sha256",
            "eligibility_sha256",
            "workers",
            "repair_requested",
        )
    )
    for key in fixed:
        check(proofs[0][key] == proofs[1][key], panel + " changed evaluation " + key)
    inputs = (
        {}
        if legacy
        else {
            t.key: t
            for t in panel_trials("new" if base_name == "v2" else "legacy", split)
        }
    )
    provenance = []
    for folder, proof in zip(dirs, proofs, strict=True):
        provenance.append(
            {
                "backend_sha256": proof["backend_sha256"],
                "revision": proof["revision" if legacy else "requested_revision"],
                "raw_sha256": fingerprint(folder / raw_file),
                "grade_sha256": fingerprint(folder / grade_file),
            }
        )
    for key in sorted(lhs[0]):
        old_raw, new_raw = lhs[0][key], rhs[0][key]
        old_grade, new_grade = lhs[1][key], rhs[1][key]
        trial = None if legacy else inputs[old_grade["id"]]
        scores = []
        for evidence, grade in ((old_raw, old_grade), (new_raw, new_grade)):
            row = normalize_for_summary(grade, evidence, trial)
            location_counts = Counter()
            if legacy:
                score_adapter(grade, evidence, location_counts)
            else:
                score_locations(grade, trial, location_counts)
            scores.append((row, location_counts))
        before_row, after_row = (s[0] for s in scores)
        unchanged_raw = canonical(
            detection_payload(old_raw, legacy, cause_fields)
        ) == canonical(detection_payload(new_raw, legacy, cause_fields))
        unchanged_grade = canonical(detection_grade(old_grade, legacy)) == canonical(
            detection_grade(new_grade, legacy)
        )
        paired = Counter(
            rows=1,
            old_hits=int(before_row["detected"]),
            old_exact=int(before_row["cause"]),
            lost_hits=int(before_row["detected"] and not after_row["detected"]),
            gained_hits=int(after_row["detected"] and not before_row["detected"]),
            lost_exact=int(before_row["cause"] and not after_row["cause"]),
            gained_exact=int(after_row["cause"] and not before_row["cause"]),
            changed_noncausal_prediction=int(not unchanged_raw),
            changed_noncausal_grade=int(not unchanged_grade),
            newly_alarmed_control=int(
                not before_row["positive"]
                and not before_row["claims"]
                and bool(after_row["claims"])
            ),
        )
        elapsed_delta = None
        if (
            old_grade.get("elapsed_ms") is not None
            and new_grade.get("elapsed_ms") is not None
        ):
            elapsed_delta = new_grade["elapsed_ms"] - old_grade["elapsed_ms"]
        for group in ("total", before_row["mode"], panel):
            values = groups[group]
            for label, (row, counts) in zip(("before", "after"), scores, strict=True):
                values[label].append(row)
                values[label + "_locations"].update(counts)
            values["paired"].update(paired)
            if elapsed_delta is not None:
                values["elapsed_delta"].append(elapsed_delta)
    return dict(zip(("before", "after"), provenance, strict=True))


def initial_group():
    return {
        "before": [],
        "after": [],
        "before_locations": Counter(),
        "after_locations": Counter(),
        "paired": Counter(),
        "elapsed_delta": [],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--scope", choices=("dev-ab", "dev", "all"), default="dev-ab")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for folder in ("scripts", "benchmarks", "benchmarks/v2"):
        sys.path.insert(0, str(args.repo.resolve() / folder))
    from compare_ab_baseline import PANELS

    if args.out.exists():
        parser.error("Output already exists; choose a new file")
    selected = [
        panel
        for panel in PANELS
        if args.scope == "all"
        or panel.endswith("-dev")
        and (args.scope == "dev" or not panel.startswith("v1-"))
    ]
    groups = defaultdict(initial_group)
    provenance = {}
    cause_fields = {"causes", "cause_analysis"}
    for panel in selected:
        provenance[panel] = collect_pair(
            args.before, args.after, panel, groups, cause_fields
        )
    check(
        groups["total"]["paired"]["rows"]
        == {"all": 506, "dev": 284, "dev-ab": 194}[args.scope],
        "Wrong denominator",
    )
    metrics = {}
    for name, g in groups.items():
        deltas = g["elapsed_delta"]
        metrics[name] = {
            "before": profile(g["before"], g["before_locations"]),
            "after": profile(g["after"], g["after_locations"]),
            "paired": dict(g["paired"]),
            "paired_elapsed_ms": {
                "n": len(deltas),
                "median_difference": median(deltas) if deltas else None,
            },
        }
    output = {"scope": args.scope, "fingerprints": provenance, "groups": metrics}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf8") as file:
        json.dump(output, file, sort_keys=True, indent=2, ensure_ascii=False)
        file.write("\n")
    print(json.dumps(metrics["total"]["paired"], sort_keys=True))


if __name__ == "__main__":
    main()

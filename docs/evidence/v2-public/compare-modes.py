"""Compare frozen V2 public panels and independently replay changed findings."""

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [
    str(HERE.parent / "public-recall"),
    str(ROOT / "scripts"),
    str(ROOT / "benchmarks/v2"),
    str(ROOT / "benchmarks"),
]
import reference_run
from adjudicate import grade_trial
from compare import capture, metrics
from oracle import Reference
from panels import panel_trials
from reference_score import key
from summarize_public_baseline import graph_claim, scalar_replay

MODES = {"rules": "A", "intent": "B", "reference": "C"}
PATTERNS = ("none", "A", "B", "C", "AB", "AC", "BC", "ABC")
PANELS = (
    "crosswalk-dev",
    "v2-dev",
    "crosswalk-validation",
    "v2-validation",
    "crosswalk-final",
)
LEVELS = ("CONFIRMED", "POTENTIAL_RISK", "NEEDS_INTENT")


def findings(packet):
    return packet.get("findings") or (
        [packet["witness"]] if packet.get("witness") else []
    )


def public_trials(panel):
    name, split = panel.split("-")
    # Select only the public legacy split under examination before opening its inputs.
    with patch.dict(
        reference_run.SPLITS, {split: reference_run.SPLITS[split]}, clear=True
    ):
        return {
            trial.key: trial
            for trial in panel_trials("legacy" if name == "crosswalk" else "new")
            if trial.split == split
        }


def scopes(panel):
    return (
        ("selected", "development", panel)
        if panel.endswith("-dev")
        else ("selected", panel)
    )


def summarize(captures):
    groups = {}
    for panel, (packets, rows) in captures.items():
        for scope in scopes(panel):
            patterns, by_mode, certainty = groups.setdefault(
                scope,
                ({k: [] for k in PATTERNS}, defaultdict(list), defaultdict(Counter)),
            )
            for ident in sorted({case for case, _ in rows}):
                case_rows = {m: rows[ident, m] for m in MODES}
                case = case_rows["rules"]
                assert all(
                    (r["game"], r["positive"], r["split"])
                    == (case["game"], case["positive"], case["split"])
                    for r in case_rows.values()
                )
                if case["positive"]:
                    pattern = (
                        "".join(MODES[m] for m, r in case_rows.items() if r["detected"])
                        or "none"
                    )
                    patterns[pattern].append(
                        {"panel": panel, "id": ident, "game": case["game"]}
                    )
                for mode, row in case_rows.items():
                    letter = MODES[mode]
                    by_mode[letter].append(row)
                    certainty[letter].update(
                        w["certainty"] for w in findings(packets[f"{ident}/{mode}"])
                    )
    summaries = {}
    for scope, (patterns, by_mode, certainty) in groups.items():
        mode_stats = {}
        counts = Counter()
        matched = 0
        confirmed = 0
        for letter, rows in by_mode.items():
            stats = metrics(rows)
            mode_stats[letter] = stats | {
                "raw_findings_total": certainty[letter].total(),
                "raw_findings_by_certainty": dict.fromkeys(LEVELS, 0)
                | certainty[letter],
            }
            counts.update(certainty[letter])
            matched += stats["target_warnings"][0]
            confirmed += stats["target_warnings"][1]
        summaries[scope] = {
            "positive_cases": sum(map(len, patterns.values())),
            "patterns": {k: {"count": len(v), "cases": v} for k, v in patterns.items()},
            "raw_findings_total": counts.total(),
            "raw_findings_by_certainty": dict.fromkeys(LEVELS, 0) | counts,
            "target_warnings_over_graded_confirmations": [matched, confirmed],
            "modes": mode_stats,
        }
    return summaries


def graded_claims(witnesses, row):
    # The frozen grader de-duplicates confirmations by property, locations and word.
    unique = dict.fromkeys(
        key([w["property_id"], w["locations"], w["moves"]])
        for w in witnesses
        if w["certainty"] == "CONFIRMED"
    )
    return dict(zip(unique, row["claims"], strict=True))


def summary_for_witness(index, w, claim, changed):
    return {
        "raw_index": index,
        "changed": changed,
        "sha256": hashlib.sha256(key(w).encode()).hexdigest(),
        "certainty": w["certainty"],
        "moves": w["moves"],
        "reference_moves": w["reference_moves"],
        "expected": w["expected"],
        "actual": w["actual"],
        "matched_targets": claim["matched"] if claim is not None else None,
    }


def check_witness(trial, mode, w, claim, eligibility):
    def check_side(source, prefix):
        engine = Reference(yaml.safe_load(source))
        sequence, initial, correct, total = scalar_replay(
            engine, w[prefix + "moves"], w[prefix + "trace"], w[prefix + "initial"]
        )
        return {
            "decisions_match": sequence,
            "initial_matches": initial,
            "frames_match": [correct, total],
            "pass": bool(sequence and initial and correct == total),
        }

    result = {"candidate": check_side(trial.candidate, "")}
    if mode == "reference":
        result["reference"] = check_side(trial.reference, "reference_")
    if w["kind"] in ("deadlock", "closed_cycle"):
        result["graph_verified"] = graph_claim(
            Reference(yaml.safe_load(trial.candidate)), w
        )
    if claim is not None:
        single = grade_trial(
            trial,
            mode,
            {"status": "CONFIRMED", "findings": [w]},
            {},
            {"status": eligibility},
            {},
        )["claims"][0]
        result["replayed_and_valid"] = single["replayed"]
        result["independent_matched_targets"] = single["matched"]
        result["agrees_with_frozen_claim"] = key(single) == key(claim)
    return result


def witness_groups(witnesses):
    grouped = defaultdict(list)
    for index, w in enumerate(witnesses):
        grouped[w["property_id"], w["kind"], w["actor"]].append((index, w))
    return grouped


def changed_groups(panel, case, mode, packets, rows, trials):
    sides = [findings(packet) for packet in packets]
    if key(sides[0]) == key(sides[1]):
        return []
    grouped = [witness_groups(s) for s in sides]
    claims = [graded_claims(ws, r) for ws, r in zip(sides, rows, strict=True)]
    groups = []
    for family in sorted(grouped[0].keys() | grouped[1].keys()):
        members = [g[family] for g in grouped]
        counts = [Counter(key(w) for _, w in items) for items in members]
        if counts[0] == counts[1]:
            continue
        group = dict(zip(("property", "kind", "actor"), family, strict=True))
        group.update(panel=panel, id=case, game=rows[0]["game"], mode=MODES[mode])
        for side, label in enumerate(("before", "after")):
            common = counts[0] & counts[1]
            group[label] = []
            for index, w in members[side]:
                digest = key(w)
                changed = common[digest] == 0
                if not changed:
                    common[digest] -= 1
                claim = (
                    claims[side][key([w["property_id"], w["locations"], w["moves"]])]
                    if w["certainty"] == "CONFIRMED"
                    else None
                )
                item = summary_for_witness(index, w, claim, changed)
                if changed:
                    if panel not in trials:
                        trials[panel] = public_trials(panel)
                    item["independent_replay"] = check_witness(
                        trials[panel][case], mode, w, claim, rows[side]["eligibility"]
                    )
                group[label].append(item)
        groups.append(group)
    return groups


def compare(before, after, panels):
    captures = [{}, {}]
    proofs, trials = {}, {}
    changes = {
        letter: {k: [] for k in ("new", "lost", "new_normal_fp", "lost_normal_fp")}
        for letter in MODES.values()
    }
    witness_changes = []
    for panel in panels:
        left, right = (capture(folder, panel) for folder in (before, after))
        assert (
            left[0] == right[0]
            and left[1].keys() == right[1].keys()
            and left[2].keys() == right[2].keys()
        ), panel
        proofs[panel] = left[0]
        for i, (_, packets, rows) in enumerate((left, right)):
            assert {f"{case}/{mode}" for case, mode in rows} == packets.keys(), panel
            captures[i][panel] = (packets, rows)
        for ident, mode in sorted(left[2]):
            row_pair = [side[2][ident, mode] for side in (left, right)]
            a, b = row_pair
            assert all(
                a[k] == b[k] for k in ("game", "split", "positive", "eligibility")
            )
            case = {"panel": panel, "game": a["game"], "id": ident}
            delta = changes[MODES[mode]]
            if a["detected"] != b["detected"]:
                delta["new" if b["detected"] else "lost"].append(case)
            if not a["positive"] and bool(a["claims"]) != bool(b["claims"]):
                delta["new_normal_fp" if b["claims"] else "lost_normal_fp"].append(case)
            packets = [side[1][f"{ident}/{mode}"] for side in (left, right)]
            witness_changes.extend(
                changed_groups(panel, ident, mode, packets, row_pair, trials)
            )
    return {
        "inputs": proofs,
        "before": summarize(captures[0]),
        "after": summarize(captures[1]),
        "changes_by_mode": changes,
        "changed_witness_groups": witness_changes,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--panels", nargs="+", choices=PANELS, default=PANELS)
    parser.add_argument(
        "--out", type=Path, help="Write JSON to file; default prints to stdout."
    )
    args = parser.parse_args()
    if len(set(args.panels)) != len(args.panels):
        parser.error("Duplicate panel names.")
    report = json.dumps(
        compare(args.before, args.after, args.panels), indent=2, ensure_ascii=False
    )
    if args.out:
        args.out.write_text(report + "\n")
    else:
        print(report)

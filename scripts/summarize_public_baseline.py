"""Independently check frozen public claims and produce stratified audit metrics."""

import argparse
import gzip
import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MODES = {"rules": "A", "intent": "B"}


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def rate(n, d):
    return {"n": n, "d": d, "rate": n / d if d else None}


def scalar_replay(engine, moves, frames, initial):
    from adjudicate import reason, typed, views

    positions, allowed = engine.replay(moves)
    decisions = len(frames) == len(moves) and all(allowed[:-1])
    initial_ok = typed(initial, views(engine, positions[0]))
    frames_ok = 0
    for i, (action, success) in enumerate(zip(moves, allowed, strict=True)):
        if i >= len(frames):
            decisions = False
            continue
        f = frames[i]
        decisions &= typed(f["allowed"], success) and f["reason"] == reason(
            engine, positions[i], action, success
        )
        frames_ok += typed(f["before"], views(engine, positions[i])) and typed(
            f["after"], views(engine, positions[i + 1])
        )
    return decisions, initial_ok, frames_ok, max(len(frames), len(moves))


def explicit_spans(source):
    found = {}

    def walk(node, path):
        found[path] = (node.start_mark.line + 1, node.start_mark.column + 1)
        if isinstance(node, yaml.MappingNode):
            for key, child in node.value:
                walk(child, path + (key.value,))
        if isinstance(node, yaml.SequenceNode):
            for i, child in enumerate(node.value):
                walk(child, path + (i,))

    walk(yaml.compose(source, Loader=yaml.SafeLoader), ())
    return found


def graph_claim(oracle, w, budget=12000):
    """Enumerate every outgoing choice from the reported dead end or cycle entry."""
    from evaluation_common import key
    from oracle import expression

    states, allowed = oracle.replay(w["moves"])
    if not all(allowed):
        return False
    choices = list(oracle.grounded())

    def terminal(state):
        return all(
            expression(oracle.model.get("terminal", False), row)
            for row in state.values()
        )

    if w["kind"] == "deadlock":
        return not terminal(states[-1]) and not any(
            oracle.step(states[-1], m)[1] for m in choices
        )
    anchor = w["loop_start"]
    if type(anchor) is not int or not 0 <= anchor < len(allowed):
        return False
    start = states[anchor]
    if key(start) != key(states[-1]):
        return False
    pending = deque([start])
    reachable = {key(start)}
    predecessors = defaultdict(set)
    edges = 0
    while pending:
        state = pending.popleft()
        parent = key(state)
        if terminal(state):
            return False
        for move in choices:
            following, ok = oracle.step(state, move)
            if not ok:
                continue
            edges += 1
            child = key(following)
            predecessors[child].add(parent)
            if child not in reachable:
                reachable.add(child)
                if len(reachable) > budget:
                    return False
                pending.append(following)
    # A sink downstream of the stated SCC cannot be credited as part of it.
    reverse = [key(start)]
    returns = set(reverse)
    while reverse:
        for parent in predecessors[reverse.pop()] - returns:
            returns.add(parent)
            reverse.append(parent)
    cert = w.get("certificate")
    return (
        returns == reachable
        and bool(edges)
        and (not cert or (cert["members"], cert["edges"]) == (len(reachable), edges))
    )


def audit_witnesses(trial, mode, raw):
    from adjudicate import observation, typed
    from evidence import evidence
    from oracle import Reference

    candidate = Reference(yaml.safe_load(trial.candidate))
    reference = Reference(yaml.safe_load(trial.reference))
    spans = {
        "candidate": explicit_spans(trial.candidate),
    }
    total = Counter()
    for w in raw.get("findings") or ([raw["witness"]] if raw.get("witness") else []):
        total["witnesses"] += 1
        sequence_ok, initial, good_frames, frames = scalar_replay(
            candidate, w["moves"], w["trace"], w["initial"]
        )
        # A permission warning may end with a denied attempted action. A state
        # transition or graph witness must reach its endpoint via accepted moves.
        if w["kind"] != "permission" and any(
            frame["allowed"] is not True for frame in w["trace"]
        ):
            sequence_ok = False
        frames_ok = initial and good_frames == frames
        total["frame_matches"] += good_frames
        total["frames"] += frames
        total["initial_matches"] += initial
        total["initials"] += 1
        total["executed"] += sequence_ok
        total["all_frames_match"] += frames_ok
        locations_ok = True
        for location in [*w["locations"], *w["causes"]]:
            if location["side"] == "intent":
                # The independent request is a JSON object without YAML coordinates.
                continue
            pair = (location["line"], location["column"])
            expected = spans[location["side"]].get(tuple(location["path"]))
            if expected is None and pair == (None, None):
                total["paths_without_yaml_node"] += 1
                continue
            total["source_coordinates"] += 1
            total["matching_coordinates"] += expected == pair
            locations_ok &= expected == pair
        is_graph = w["kind"] in {"deadlock", "closed_cycle"}
        if is_graph:
            assertion = graph_claim(candidate, w)
            if w["kind"] == "deadlock":
                assertion &= (
                    typed(
                        w["observed"],
                        {"tested_choices": len(list(candidate.grounded()))},
                    )
                    and w["expected"] == "legal successor or terminal"
                    and w["actual"] == "no legal successor"
                )
            else:
                cert = w.get("certificate") or {}
                assertion &= (
                    type(cert.get("members")) is int
                    and type(cert.get("edges")) is int
                    and typed(w["observed"], {"component_states": cert.get("members")})
                    and w["expected"] == "progress exit"
                    and w["actual"] == "closed nonterminal component"
                )
            total["graph_claims"] += 1
            total["independent_graph_matches"] += assertion
        else:
            obs = observation(trial, w, candidate, reference, mode)
            assertion = (
                obs is not None
                and typed(obs[0], w["expected"])
                and typed(obs[1], w["actual"])
                and not typed(obs[0], obs[1])
                and evidence(trial, w, candidate, reference, mode)
            )
        trace_ok = sequence_ok and frames_ok
        record_raw_witness(total, w["kind"], trace_ok, assertion)
        if w["certainty"] == "CONFIRMED":
            total["confirmed_explanations"] += 1
            total["explained"] += trace_ok and assertion and locations_ok
    return total


def record_raw_witness(tally, kind, trace_ok, assertion):
    """Count raw findings before certainty filtering or warning de-duplication."""
    tally["trace_replayed"] += trace_ok
    tally["assertion_valid"] += assertion
    tally["strict_replayed"] += trace_ok and assertion
    tally["witness_count/" + kind] += 1
    tally["strict_replayed/" + kind] += trace_ok and assertion


def audit_v1(case_id, output):
    """Check submitted V1 warning semantics and typed frames with the scalar oracle."""
    from adjudicate import typed
    from oracle import Reference, expression

    tally = Counter()
    engine = Reference(
        yaml.safe_load(
            (ROOT / "benchmarks/mutations" / (case_id + ".yaml")).read_bytes()
        )
    )
    for w in output.get("reports", []):
        states, allowed = engine.replay(w["moves"])
        executed = all(allowed) and typed(allowed, w["allowed"])
        expected_frames = [
            {
                actor: {
                    "state": {field: row[field] for field in engine.model["state"]},
                    "contribution": {
                        field: row[field] for field in engine.model["contribution"]
                    },
                    "reward": row["reward"],
                }
                for actor, row in state.items()
            }
            for state in states
        ]
        frames = typed(w["states"], expected_frames)
        kind = w["kind"]
        if kind == "invariant":
            actor, _, idx = w["rule"].rsplit(".", 2)
            valid = not expression(
                engine.model["invariants"][int(idx)], states[-1][actor]
            )
        elif kind in {"deadlock", "closed_cycle"}:
            valid = graph_claim(engine, w)
            tally["graph_claims"] += 1
            tally["independent_graph_matches"] += valid
        elif kind == "reward_gap":
            normal_states, ok = engine.replay(w["normal"])
            actor = w["actor"]
            valid = (
                all(ok)
                and states[-1][actor]["reward"] - normal_states[-1][actor]["reward"]
                == w["gap"]
            )
        else:
            valid = False
        tally["witnesses"] += 1
        tally["executed"] += executed
        tally["all_frames_match"] += frames
        record_raw_witness(tally, kind, executed and frames, valid)
    return dict(tally)


def records(capture):
    from panels import panel_trials
    from run_public_baseline import PUBLIC_PANELS

    rows = []
    strata = {}
    for split in PUBLIC_PANELS["v1"]:
        folder = capture / f"v1-{split}"
        raw = read(folder / "evidence.json.gz")
        graded = read(folder / "cases.json")
        if {r["id"] for r in graded} != set(raw) or len(raw) != len(graded):
            raise ValueError(f"V1 case IDs do not match frozen predictions at {folder}")
        for r in graded:
            output = raw[r["id"]]
            strata[r["id"]] = (r["category"], r["level"])
            rows.append(
                r
                | {
                    "mode": "V1",
                    "panel": folder.name,
                    "positive": r["role"] == "mutant",
                    "cause": r["identified"],
                    "reason": output.get("cutoff"),
                    "rss_bytes": r["peak_rss_bytes"],
                    "states": output.get("visited"),
                    "transitions": None,
                    "explained": None,
                    "explanation_claims": 0,
                    "witness_audit": audit_v1(r["id"], output),
                }
            )
    for name, panel in (("crosswalk", "legacy"), ("v2", "new")):
        for split in PUBLIC_PANELS[name]:
            folder = capture / f"{name}-{split}"
            packed = (folder / "raw.json.gz").read_bytes()
            if (
                read(folder / "freeze.json")["raw_sha256"]
                != hashlib.sha256(packed).hexdigest()
            ):
                raise ValueError(f"Changed frozen predictions at {folder}")
            raw = json.loads(gzip.decompress(packed))
            graded = read(folder / "rows.json.gz")
            trials = {t.key: t for t in panel_trials(panel, split)}
            expected = {f"{k}/{m}" for k in trials for m in MODES}
            if (
                set(raw) != expected
                or len(graded) != len(expected)
                or {f"{r['id']}/{r['mode']}" for r in graded} != expected
            ):
                raise ValueError(
                    f"Missing or extra predictions or grade rows at {folder}"
                )
            for r in graded:
                mode = r["mode"]
                case = trials[r["id"]]
                audit = audit_witnesses(case, mode, raw[case.key + "/" + mode])
                category, level = strata.get(case.key, (None, None))
                rows.append(
                    r
                    | {
                        "mode": MODES[mode],
                        "panel": folder.name,
                        "category": category,
                        "level": level,
                        "explained": audit["explained"],
                        "explanation_claims": audit["confirmed_explanations"],
                        "witness_audit": dict(audit),
                    }
                )
    if Counter(r["mode"] for r in rows) != {"V1": 182, "A": 162, "B": 162}:
        raise ValueError("Public denominator mismatch")
    return rows


def summary(rows):
    positives = [r for r in rows if r["positive"]]
    controls = [r for r in rows if not r["positive"]]
    tp = sum(r["detected"] for r in positives)
    # Preserve the two official case precision contracts before pooling counts.
    wrong = sum(
        bool(r["claims"]) and not r["detected"]
        if r["mode"] == "V1"
        else any(not c["matched"] for c in r["claims"])
        for r in rows
    )
    claims = [c for r in rows for c in r["claims"]]
    matched = sum(
        bool(c["matched"])
        for r in rows
        if r["mode"] != "V1" or r["status"] == "COMPLETE"
        for c in r["claims"]
    )
    eligible = [
        r for r in positives if r["mode"] == "A" and r["eligibility"] == "eligible"
    ]
    times = sorted(r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None)
    rss = [r["rss_bytes"] for r in rows if r["rss_bytes"] is not None]
    cause = sum(r["cause"] for r in positives)
    precision = rate(tp, tp + wrong)
    recall = rate(tp, len(positives))
    modes = {r["mode"] for r in rows}
    micro_f1 = rate(2 * tp, tp + wrong + len(positives))
    official_f1 = None
    if modes == {"V1"}:
        # V1's frozen scorer returns zero whenever precision and recall are zero.
        official_f1 = micro_f1 if micro_f1["d"] else {**micro_f1, "rate": 0.0}
    elif len(modes) == 1:
        # V2 leaves F1 unadjudicated when there are no alarms or no positives.
        official_f1 = micro_f1 if tp + wrong and positives else rate(0, 0)
    out = {
        "predictions": len(rows),
        "positives": len(positives),
        "controls": len(controls),
        "precision": precision,
        "case_precision": precision,
        "recall": recall,
        "detection_rate": recall,
        "f1": official_f1 if official_f1 is not None else micro_f1,
        "micro_case_f1": micro_f1,
        "official_f1": official_f1,
        "normal_fpr": rate(sum(bool(r["claims"]) for r in controls), len(controls)),
        "warning_precision": rate(matched, len(claims)),
        "source_accuracy": rate(cause, len(positives)),
        "source_accuracy_among_detections": rate(cause, tp),
        "confirmed_replay": rate(sum(c["replayed"] for c in claims), len(claims)),
        "structured_explanation_accuracy": rate(
            sum(r["explained"] for r in rows if r["explained"] is not None),
            sum(r["explanation_claims"] for r in rows),
        ),
        "structured_explanation_measured_predictions": sum(
            r["explained"] is not None for r in rows
        ),
        "A_certified_recall": rate(sum(r["detected"] for r in eligible), len(eligible)),
        "A_unadjudicated_positives": sum(
            r["mode"] == "A" and r["eligibility"] == "unadjudicated" for r in positives
        ),
        "timeout_fraction": rate(
            sum(
                r["status"] == "TIMEOUT"
                or str(r["reason"]).lower()
                in {"timeout", "process_timeout", "time_limit"}
                for r in rows
            ),
            len(rows),
        ),
        "statuses": dict(sorted(Counter(r["status"] for r in rows).items())),
        "runtime_ms": {
            "measured": len(times),
            "mean": statistics.mean(times) if times else None,
            "median": statistics.median(times) if times else None,
            "p95": times[math.ceil(0.95 * len(times)) - 1] if times else None,
            "p99": times[math.ceil(0.99 * len(times)) - 1] if times else None,
        },
        "max_rss_bytes": max(rss, default=None),
        "rss_measured": len(rss),
        "time_to_first_valid_counterexample_ms": None,
        "state_deduplication_rate": None,
    }
    witness_checks = Counter()
    for row in rows:
        witness_checks.update(row.get("witness_audit", {}))
    for label, counter in (
        ("all_raw_trace_replay", "trace_replayed"),
        ("all_raw_warning_assertions", "assertion_valid"),
        ("all_raw_strict_replay", "strict_replayed"),
    ):
        out[label] = rate(witness_checks[counter], witness_checks["witnesses"])
    out["raw_strict_replay_by_warning_kind"] = {
        k.partition("/")[2]: rate(
            witness_checks["strict_replayed/" + k.partition("/")[2]], n
        )
        for k, n in sorted(witness_checks.items())
        if k.startswith("witness_count/")
    }
    out["independent_frame_matches"] = rate(
        witness_checks["all_frames_match"], witness_checks["witnesses"]
    )
    out["independent_graph_proofs"] = rate(
        witness_checks["independent_graph_matches"], witness_checks["graph_claims"]
    )
    for field in ("states", "transitions"):
        values = [r[field] for r in rows if r[field] is not None]
        out[field] = {
            "measured": len(values),
            "sum": sum(values) if values else None,
            "max": max(values, default=None),
        }
    return out


def grouping(rows, *fields):
    if not fields:
        return summary(rows)
    groups = defaultdict(list)
    for r in rows:
        v = r[fields[0]]
        groups[str(v) if v is not None else "unregistered"].append(r)
    return {k: grouping(group, *fields[1:]) for k, group in sorted(groups.items())}


def adjudicate_gate(metrics, thresholds):
    evaluated = {}
    for name, (direction, pct) in thresholds.items():
        r = metrics[name]
        lhs, rhs = 100 * r["n"], pct * r["d"]
        passed = lhs >= rhs if direction == "min" else lhs <= rhs
        status = "PASS" if passed else "FAIL"
        if not r["d"] or (
            name == "A_certified_recall" and metrics["A_unadjudicated_positives"]
        ):
            status = "UNVERIFIED"
        evaluated[name] = r | {"criterion": direction, "percent": pct, "status": status}
    return evaluated


def gates(by_panel, v1_primary):
    common = {
        "case_precision": ("min", 95),
        "normal_fpr": ("max", 2),
        "confirmed_replay": ("min", 100),
    }
    detection = {
        "recall": ("min", 90),
        "f1": ("min", 92),
        "source_accuracy": ("min", 80),
    }
    v1_gates = adjudicate_gate(
        v1_primary, common | detection | {"warning_precision": ("min", 95)}
    )
    checks = {}
    for panel, modes in by_panel.items():
        if not panel.endswith(("-dev", "-validation")) or panel.startswith("v1-"):
            continue
        checks[panel] = {
            "A": adjudicate_gate(
                modes["A"], common | {"A_certified_recall": ("min", 90)}
            ),
            "B": adjudicate_gate(modes["B"], common | detection),
        }
    return v1_gates, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="Frozen capture directory"
    )
    parser.add_argument("--metrics", type=Path, required=True)
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
    rows = records(args.out)
    by_panel = grouping(rows, "panel", "mode")
    v1 = [r for r in rows if r["mode"] == "V1"]
    primary = [r for r in v1 if r["split"] in ("dev", "validation", "final")]
    retired = [r for r in v1 if r["split"] in ("first-final", "archive-validation")]
    if (len(primary), len(retired)) != (150, 32):
        raise ValueError("V1 original or retired panel count changed")
    v1_primary = summary(primary)
    v1_gates, detection_gates = gates(by_panel, v1_primary)
    metrics = {
        "units": "Each trial is one mode on one public position. Pooled rates sum mode-specific counts.",
        "coverage": {
            "V1": "Original V1 scoring, including both retired public splits.",
            "A_certified_recall": "V2 A only, using unchanged preregistered eligibility.json. Unadjudicated positives remain in all-defect recall.",
            "structured_explanation_accuracy": "V2 confirmed findings. Independently checks obligation, observations, moves, scalar frames, and explicit YAML coordinates. V1 has no equivalent structured explanation.",
            "f1": "Single-mode groups use their frozen official F1. V1 returns zero for no true positives; V2 returns null for no alarms or no positives. Mixed-mode groups use micro_case_f1. official_f1 is null for mixed groups.",
            "micro_case_f1": "2 TP / (2 TP + false-alarm cases + false-negative cases), pooling the mode-specific case counts. Zero when all positives are missed; null if the denominator is zero.",
            "all_raw_trace_replay": "Every emitted warning occurrence including potential findings. Requires legal traversed prefix, typed before/after and initial frames, exact permissions and V2 reason for each attempted action.",
            "all_raw_warning_assertions": "V1 independently checks the named invariant, deadlock, cycle closure, or reward difference. V2 checks obligation and scalar violation values, or a structural graph assertion even for a potential warning.",
            "all_raw_strict_replay": "Every raw warning must pass both trace replay and the independent warning assertion on the same witness. This measures replayability and validity of the claimed observation. Registered defect attribution is scored by warning_precision.",
            "independent_graph_proofs": "Subset of raw warnings alleging deadlock or a closed cycle. The oracle checks all outgoing choices, nonterminal closure and the return component; also checks V2 reported observations and certificate member/edge counts. The product-internal digest is not independently reproduced.",
            "confirmed_replay": "Original scorer's replay of confirmed claims after its own de-duplication and filtering. Kept for comparison and gate decisions.",
            "source_accuracy": "V1 requires historical defect category and matching source path; V2 requires the exact registered causal set on complete detections. Denominator is all positives. Explanation-coordinate checks measure the reported YAML location separately.",
            "runtime_ms": "V1 compilation plus hunt; V2 timed worker imports, compilation and verification. Excludes subprocess startup. Percentiles use nearest rank.",
            "states": "V1 visited nodes and V2 verifier states, as counted by their native search. Totals disclose measured trial counts.",
            "transitions": "V2 verifier attempts. V1 hunt does not expose the attempt count.",
            "time_to_first_valid_counterexample_ms": "Unmeasured. Oracle validation happens after capture. Search has no per-finding timestamps.",
            "state_deduplication_rate": "Unmeasured. Attempts include denied actions and do not identify repeated state insertions.",
            "null": "Unavailable or zero denominator, see measured counts.",
        },
        "overall": summary(rows),
        "by_mode": grouping(rows, "mode"),
        "by_panel_and_mode": by_panel,
        "V1_original_panel": v1_primary,
        "V1_retired_cases": summary(retired),
        "V1_original_panel_gates": v1_gates,
        "development_validation_gates": detection_gates,
        "unmeasured_gates": {
            name: {
                "criterion": "min",
                "percent": percent,
                "rate": None,
                "status": "UNVERIFIED",
                "scope": scope,
            }
            for name, percent, scope in (
                ("new_real_game_recall", 80, "New independent games remain sealed"),
                ("B_repair_success", 80, "Detection-only run"),
                ("accepted_repair_preservation", 100, "Detection-only run"),
                (
                    "language_semantic_success",
                    90,
                    "Historical official/free language panels excluded from detection run",
                ),
            )
        },
    }
    for field in ("game", "category", "level", "split"):
        metrics["by_" + field] = grouping(rows, field)
        metrics["by_mode_and_" + field] = grouping(rows, "mode", field)
    args.metrics.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()

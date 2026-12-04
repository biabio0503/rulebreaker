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

MODES = ("rules", "intent", "reference")
SPLITS = ("dev", "validation")


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def rate(n, d):
    return {"n": n, "d": d, "rate": n / d if d else None}


def runtime(rows):
    times = sorted(r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None)
    return {
        "measured": len(times),
        "median_ms": statistics.median(times) if times else None,
        "p95_ms": times[math.ceil(len(times) * 0.95) - 1] if times else None,
        "max_ms": max(times, default=None),
        "states_sum": sum(r["states"] or 0 for r in rows),
        "states_max": max((r["states"] or 0 for r in rows), default=None),
        "max_rss_bytes": max((r["rss_bytes"] or 0 for r in rows), default=None),
    }


def breakdown(rows, field):
    positives = [r for r in rows if r["positive"]]
    return {
        str(label): rate(
            sum(r["detected"] for r in positives if r[field] == label),
            sum(r[field] == label for r in positives),
        )
        for label in sorted({r[field] for r in positives})
    }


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
    from oracle import expression
    from reference_score import key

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
    if not isinstance(anchor, int) or not 0 <= anchor < len(allowed):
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
        "reference": explicit_spans(trial.reference),
    }
    total = Counter()
    for w in raw.get("findings") or ([raw["witness"]] if raw.get("witness") else []):
        total["witnesses"] += 1
        if w["kind"] in ("deadlock", "closed_cycle"):
            total["graph_claims"] += 1
            total["independent_graph_matches"] += graph_claim(candidate, w)
        sides = [(candidate, w["moves"], w["trace"], w["initial"])]
        if mode == "reference":
            sides.append(
                (
                    reference,
                    w["reference_moves"],
                    w["reference_trace"],
                    w["reference_initial"],
                )
            )
        sequence_ok = True
        frames_ok = True
        for side in sides:
            sequence, initial, good_frames, frames = scalar_replay(*side)
            sequence_ok &= sequence
            frames_ok &= initial and good_frames == frames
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
        if w["certainty"] != "CONFIRMED":
            continue
        total["confirmed_explanations"] += 1
        obs = observation(trial, w, candidate, reference, mode)
        valid = (
            obs is not None
            and typed(obs[0], w["expected"])
            and typed(obs[1], w["actual"])
            and not typed(obs[0], obs[1])
        )
        total["explained"] += bool(
            sequence_ok
            and frames_ok
            and locations_ok
            and valid
            and evidence(trial, w, candidate, reference, mode)
        )
    return total


def classify(row):
    if row["mode"] == "v1":
        if not row["claims"]:
            return "no_historical_warning"
        return "historical_warning_does_not_reproduce_target"
    if row["mode"] == "rules" and row["eligibility"] == "external_intent":
        return "external_intent_required_by_certificate"
    if row["mode"] == "rules" and row["eligibility"] == "unadjudicated":
        return "a_eligibility_unadjudicated"
    if any(c["matched"] for c in row["claims"]):
        return "partial_compound_target"
    if any(not c["replayed"] for c in row["claims"]):
        return "unsupported_or_invalid_submitted_evidence"
    if row["claims"]:
        return "confirmed_observation_does_not_establish_target"
    if row["reason"] in {
        "timeout",
        "process_timeout",
        "depth_limit",
        "state_limit",
        "transition_limit",
        "evidence_size_limit",
        "evidence_limit",
    }:
        return "bounded_search_" + row["reason"]
    if row["reason"] == "unexercised_property":
        return "unexercised_property"
    if row["status"] == "NEEDS_INTENT":
        return "edition_difference_without_requirement"
    if row["mode"] == "intent" and row["status"] == "PROVEN":
        return "no_counterexample_to_supplied_obligations"
    if row["mode"] == "reference" and row["status"] == "PROVEN":
        return "no_forbidden_difference_for_supplied_policy"
    return "no_target_witness_" + str(row["reason"])


def failures(rows):
    result = []
    for r in rows:
        labels = []
        if r["positive"] and not r["detected"]:
            primary = classify(r)
            labels.append(primary)
            if (
                r["mode"] != "v1"
                and primary != "partial_compound_target"
                and any(c["matched"] for c in r["claims"])
            ):
                labels.append("partial_compound_target")
        if any(not c["matched"] for c in r["claims"]):
            labels.append(
                "unmatched_confirmation_on_positive"
                if r["positive"]
                else "confirmation_on_normal_control"
            )
        if r["positive"] and r["detected"] and not r["cause"]:
            labels.append("detected_without_full_cause_credit")
        if labels:
            result.append(
                {
                    k: r[k]
                    for k in (
                        "id",
                        "game",
                        "mode",
                        "positive",
                        "detected",
                        "status",
                        "reason",
                    )
                }
                | {
                    "reason_classes": labels,
                    "unmatched_claims": sum(not c["matched"] for c in r["claims"]),
                }
            )
    return result


def public_metrics(root, out):
    bench = root / "benchmarks"
    sys.path[:0] = [str(bench / "v2"), str(bench)]
    import reference_run
    from adjudicate import typed
    from oracle import Reference
    from panels import panel_trials
    from score import flat

    metrics, failure_index = {}, {}
    for split in SPLITS:
        reference_run.SPLITS = {split: {"dev": 90, "validation": 30}[split]}
        folder = out / ("v1-" + split)
        official = read(folder / "summary.json")
        v1 = read(folder / "cases.json")
        v1_index = {r["id"]: r for r in v1}
        raw_v1 = read(folder / "evidence.json.gz")
        count = Counter()
        for r in v1:
            oracle = Reference(
                yaml.safe_load((bench / "mutations" / (r["id"] + ".yaml")).read_text())
            )
            output = raw_v1[r["id"]]
            for w in output.get("reports", []):
                states, allowed = oracle.replay(w["moves"])
                reported = flat(w["states"])
                count["witnesses"] += 1
                if w["kind"] in ("deadlock", "closed_cycle"):
                    count["graph_claims"] += 1
                    count["independent_graph_matches"] += graph_claim(oracle, w)
                count["executed"] += typed(allowed, w["allowed"]) and all(allowed)
                count["initials"] += 1
                count["initial_matches"] += typed(states[0], reported[0])
                count["frames"] += max(len(states), len(reported)) - 1
                count["frame_matches"] += sum(
                    typed(a, b) for a, b in zip(states[1:], reported[1:])
                )
            r.update(
                positive=r["role"] == "mutant",
                cause=r["identified"],
                mode="v1",
                reason=output.get("cutoff"),
                rss_bytes=r["peak_rss_bytes"],
                states=r["visited"],
            )
        metrics[folder.name] = {
            "A": {**official["overall"], "runtime": runtime(v1), "audit": dict(count)}
        }
        failure_index[folder.name] = failures(v1)
        for name, panel in (("v2", "new"), ("crosswalk", "legacy")):
            folder = out / f"{name}-{split}"
            frozen = read(folder / "freeze.json")
            packed = (folder / "raw.json.gz").read_bytes()
            if frozen["raw_sha256"] != hashlib.sha256(packed).hexdigest():
                raise ValueError(f"Changed frozen predictions: {folder}")
            raw = json.loads(gzip.decompress(packed))
            cases = read(folder / "rows.json.gz")
            official = read(folder / "summary.json")[split]
            trials = {t.key: t for t in panel_trials(panel) if t.split == split}
            metrics[folder.name] = {}
            for r in cases:
                legacy = v1_index.get(r["id"], {})
                r.update(
                    category=legacy.get("category") or "unrated",
                    level=legacy.get("level") or "unrated",
                )
            for mode in MODES:
                rows = [r for r in cases if r["mode"] == mode]
                tally = Counter()
                for r in rows:
                    trial = trials[r["id"]]
                    result = raw[r["id"] + "/" + mode]
                    tally.update(audit_witnesses(trial, mode, result))
                reasons = [str(r["reason"] or "").lower() for r in rows]
                metrics[folder.name][mode] = {
                    **official[mode],
                    "runtime": runtime(rows),
                    "audit": dict(tally),
                    "timeout": rate(
                        sum(v in {"timeout", "process_timeout"} for v in reasons),
                        len(rows),
                    ),
                    "unsupported": rate(
                        sum(
                            r["status"] == "UNSUPPORTED"
                            or str(r["reason"]).startswith("unsupported")
                            for r in rows
                        ),
                        len(rows),
                    ),
                    "inconclusive_only": rate(
                        sum(r["status"] == "INCONCLUSIVE" for r in rows), len(rows)
                    ),
                    **{
                        "by_" + f: breakdown(rows, f)
                        for f in ("game", "category", "level")
                    },
                }
            failure_index[folder.name] = failures(cases)
    for panel, rows in failure_index.items():
        historical = panel.startswith("v1-")
        for row in rows:
            row["raw_file"] = panel + (
                "/evidence.json.gz" if historical else "/raw.json.gz"
            )
            row["raw_key"] = row["id"] if historical else row["id"] + "/" + row["mode"]
            row["graded_file"] = panel + (
                "/cases.json" if historical else "/rows.json.gz"
            )
    return metrics, failure_index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Directory containing six completed split captures",
    )
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args()
    metrics, index = public_metrics(args.root.resolve(), args.out)
    (args.out / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    )
    (args.out / "failures.json.gz").write_bytes(
        gzip.compress(json.dumps(index, sort_keys=True).encode(), mtime=0)
    )


if __name__ == "__main__":
    main()

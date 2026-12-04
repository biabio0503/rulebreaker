"""Independently adjudicate frozen public V2 explanations and action deletions.

Run after prediction capture. Nothing in this module is an input to the product.
The registration and fixed grader remain untouched. Detailed evidence uses the
original finding index so one can inspect the same submitted trace.
"""

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
import reference_run
from adjudicate import observation, typed
from compare_public_precision import capture
from eligibility import normalized
from evidence import evidence, reason
from oracle import Reference, expression
from panels import panel_trials
from reference_score import key, locations
from summarize_public_baseline import explicit_spans, graph_claim, scalar_replay

MODES = ("rules", "intent", "reference")


def scoped_observation(trial, w, candidate, reference, mode, word):
    """Recompute an observation with the original binding and a legal prefix."""
    cond = w.get("condition") or {}
    _, accepted = candidate.replay(word)
    if not all(accepted[:-1]):
        return None
    if cond.get("action") and (
        not word
        or word[-1]["actor"] != w["actor"]
        or word[-1]["action"] != cond["action"]
        or any(
            k not in word[-1]["params"] or not typed(word[-1]["params"][k], v)
            for k, v in cond.get("params", {}).items()
        )
    ):
        return None
    if w["kind"] == "permission":
        if not word or not typed(word[-1], w["moves"][-1]):
            return None
    elif accepted and not accepted[-1]:
        # State comparisons take a common accepted transition in these public
        # inputs. An illegal transition cannot be counted as a result contract.
        return None
    if mode == "reference":
        _, reference_accepted = reference.replay(word)
        if not all(reference_accepted[:-1]) or (
            w["kind"] != "permission" and not all(reference_accepted)
        ):
            return None
    return observation(
        trial, w | {"moves": word, "reference_moves": word}, candidate, reference, mode
    )


def targets(trial, word, c, r, fields):
    """Independent candidate-only registered predicates, without requiring a field link."""
    cv, rv = c.assertions(word), r.assertions(word)
    reproduced = [
        i
        for i, predicate in enumerate(trial.truth)
        if expression(predicate, cv) and not expression(predicate, rv)
    ]
    attributed = [
        i
        for i in reproduced
        if any(
            not typed(cv.get(k), rv.get(k)) for k in normalized(trial.truth[i]) & fields
        )
    ]
    return reproduced, attributed


def product_paths(model, locations_list):
    return set(locations(model, {"locations": locations_list}))


def replace_sites(model, normal, subset):
    """Transplant submitted YAML nodes in a private oracle copy (public action IDs align)."""
    fixed = deepcopy(model)
    for site in subset:
        path = site["path"]
        dest, source = fixed, normal
        assert path and site["side"] == "candidate"
        for pos, part in enumerate(path[:-1]):
            if pos == 1 and path[0] == "actions":
                source = next(a for a in source if a["id"] == dest[part]["id"])
            else:
                source = source[part]
            dest = dest[part]
        leaf = path[-1]
        if isinstance(source, dict) and leaf not in source:
            del dest[leaf]
        elif path[:1] == ["actions"] and len(path) == 2:
            dest[leaf] = deepcopy(
                next(a for a in source if a["id"] == dest[leaf]["id"])
            )
        else:
            dest[leaf] = deepcopy(source[leaf])
    return Reference(fixed)


def counterfactual_checks(trial, w, candidate, reference, mode):
    rows = []
    groups = w.get("counterfactual_causes", [])
    if groups:
        assert {key(p) for p in w["causes"]} == {
            key(p) for group in groups for p in group
        }
    for sites in groups:
        assert sites and mode == "reference"
        assert len({key(site["path"]) for site in sites}) == len(sites)

        def restores(subset):
            fixed = replace_sites(candidate.model, reference.model, subset)
            obs = scoped_observation(trial, w, fixed, reference, mode, w["moves"])
            if not obs or not typed(obs[0], obs[1]) or not typed(obs[0], w["expected"]):
                return False
            if w["kind"] == "permission":
                states, allowed = fixed.replay(w["moves"])
                verdict = reason(fixed, states[-2], w["moves"][-1], allowed[-1])
                return verdict == w["observed"]["reference_reason"]
            return True

        n = len(sites)
        redundant = [
            list(idx)
            for size in range(n)
            for idx in combinations(range(n), size)
            if restores([sites[i] for i in idx])
        ]
        rows.append(
            {
                "paths": [s["path"] for s in sites],
                "restores": restores(sites),
                "proper_subsets_tested": 2**n - 1,
                "restoring_proper_subsets": redundant,
            }
        )
    return rows


def deletion_audit(trial, w, c, r, mode, original_targets):
    """Greedily delete, then challenge every remaining deletion in a separate pass."""
    moves = w["moves"]

    def qualifies(word):
        obs = scoped_observation(trial, w, c, r, mode, word)
        return (
            obs is not None
            and typed(obs[0], w["expected"])
            and typed(obs[1], w["actual"])
            and targets(trial, word, c, r, obs[2]) == original_targets
        )

    assert qualifies(moves)
    indexes = list(range(len(moves)))
    initial_options = []
    attempts = 0
    while True:
        options = []
        for j in range(len(indexes)):
            remaining = indexes[:j] + indexes[j + 1 :]
            attempts += 1
            if qualifies([moves[i] for i in remaining]):
                options.append(j)
        if len(indexes) == len(moves):
            initial_options = options[:]
        if not options:
            break
        indexes.pop(options[0])
    reduced = [moves[i] for i in indexes]
    verified = qualifies(reduced) and all(
        not qualifies(reduced[:j] + reduced[j + 1 :]) for j in range(len(reduced))
    )
    # A one-deletion fixed point can hide a removable pair. Search every
    # distinct order-preserving subsequence shorter than the incumbent. For
    # identical next moves its earliest index leaves the largest possible
    # suffix, and a denied proper prefix cannot later qualify.
    move_keys = list(map(key, moves))
    shortest = indexes[:]
    visited = 0

    def challenge(start, kept, cs, rs):
        nonlocal shortest, visited
        if len(kept) >= len(shortest):
            return
        visited += 1
        if qualifies([moves[i] for i in kept]):
            shortest = kept
            return
        used = set()
        for i in range(start, len(moves)):
            if move_keys[i] in used:
                continue
            used.add(move_keys[i])
            following = [*kept, i]
            ca, ok = c.step(cs, moves[i])
            ra, normal = r.step(rs, moves[i]) if mode == "reference" else (rs, True)
            if ok and normal:
                challenge(i + 1, following, ca, ra)
            elif len(following) < len(shortest):
                visited += 1
                if qualifies([moves[j] for j in following]):
                    shortest = following

    challenge(0, [], c.initial, r.initial)
    assert qualifies([moves[i] for i in shortest])
    return {
        "length": len(moves),
        "kept_indexes": indexes,
        "deletable_on_original": initial_options,
        "search_deletions": attempts,
        "shortest_subsequence_indexes": shortest,
        "shorter_subsequence_probes": visited,
        "verification_deletions": len(reduced),
        "verified_one_minimal": verified,
    }


def path_statistics(tally, name, predicted, registered):
    tally[name + "_tp"] += len(predicted & registered)
    tally[name + "_fp"] += len(predicted - registered)
    tally[name + "_fn"] += len(registered - predicted)
    tally[name + "_set_exact"] += predicted == registered


def missed_sources(tally, predicted, registered):
    """Lookups count failures by case, path relation, and missing registered node type."""
    if predicted == registered:
        return
    common = predicted & registered
    failure = (
        "no_exact_overlap"
        if not common
        else "all_registered_plus_extras"
        if common == registered
        else "partial_registered_overlap"
    )
    tally["strict_failure_" + failure] += 1
    hierarchical = any(
        p.startswith(q + ".") or q.startswith(p + ".")
        for p in predicted - common
        for q in registered - common
    )
    tally["strict_failure_" + failure + "_hierarchical"] += hierarchical
    for path in registered - common:
        parts = path.split(".")
        if parts[0] == "actions":
            if "effects" in parts:
                tag = (
                    "effects_list"
                    if parts[-1] == "effects"
                    else (
                        "effect_node" if parts[-1].isdigit() else "effect_" + parts[-1]
                    )
                )
            else:
                tag = parts[2] if len(parts) > 2 else "action"
        else:
            tag = parts[0] + ("_" + parts[-1] if len(parts) > 1 else "")
        tally["missing_registered_" + tag] += 1


def assess(trial, w, raw_index, c, r, spans, mode, tally):
    word = w["moves"]
    row = {
        "index": raw_index,
        "id": trial.key,
        "mode": mode,
        "property": w["property_id"],
    }
    tally["witnesses"] += 1
    sides = [(c, word, w["trace"], w["initial"])]
    if mode == "reference":
        sides.append(
            (r, w["reference_moves"], w["reference_trace"], w["reference_initial"])
        )
    legal = True
    for side in sides:
        sequence, initial, frames_ok, frames = scalar_replay(*side)
        legal &= sequence
        tally.update(
            frames=frames, frames_match=frames_ok, initials=1, initials_match=initial
        )
    tally["executed"] += legal
    for loc in [*w["locations"], *w["causes"]]:
        if loc["side"] == "intent":
            continue
        point = loc["line"], loc["column"]
        node = spans[loc["side"]].get(tuple(loc["path"]))
        tally["yaml_locations"] += 1
        tally["yaml_locations_exact_or_explicitly_absent"] += point == (
            node or (None, None)
        )
        tally["yaml_absent_nodes"] += node is None
    if w["kind"] in {"deadlock", "closed_cycle"}:
        tally["graph_claims"] += 1
        tally["graph_claims_valid"] += graph_claim(c, w)
    observed_trial = trial
    if mode == "reference" and w["certainty"] == "NEEDS_INTENT":
        # Restore a descriptive observation even without a normative requirement.
        observed_trial = replace(trial, policy={"required": [w["property_id"]]})
    checks = counterfactual_checks(observed_trial, w, c, r, mode)
    tally["witnesses_with_counterfactuals"] += bool(checks)
    tally["counterfactual_sets"] += len(checks)
    tally["counterfactual_minimal_restorations"] += sum(
        v["restores"] and not v["restoring_proper_subsets"] for v in checks
    )
    tally["counterfactual_proper_subsets_checked"] += sum(
        v["proper_subsets_tested"] for v in checks
    )
    tally[w["certainty"].lower() + "_counterfactual_sets"] += len(checks)
    if w["certainty"] != "CONFIRMED":
        return row | {"counterfactuals": checks}
    tally["confirmed"] += 1
    obs = scoped_observation(trial, w, c, r, mode, word)
    assert obs is not None, (row, "unadjudicated confirmed obligation")
    verdict = legal and not typed(obs[0], obs[1])
    values = typed(w["actual"], obs[1]) and typed(w["expected"], obs[0])
    tally["obligation_verdict_valid"] += verdict
    tally["endpoint_values_match"] += values
    tally["endpoint_condition_evidence_matches"] += evidence(trial, w, c, r, mode)
    assert verdict and values
    first = None
    last_targets = []
    any_targets = set()
    for i in range(len(word) + 1):
        prefix = word[:i]
        test = scoped_observation(trial, w, c, r, mode, prefix)
        if (
            test
            and not typed(test[0], test[1])
            and first is None
            and (w["kind"] != "permission" or typed(test[1], w["actual"]))
        ):
            first = i
        last_targets, matched = targets(trial, prefix, c, r, obs[2])
        any_targets.update(last_targets)
    assert first is not None
    tally["with_endpoint_target"] += bool(last_targets)
    tally["with_target_only_earlier"] += bool(any_targets) and not last_targets
    tally["with_no_target_anywhere"] += not any_targets
    tally["with_registered_field_link"] += bool(matched)
    tally["first_before_endpoint"] += first < len(word)
    if w.get("first_violation_step") is not None:
        tally["submitted_first_steps"] += 1
        tally["submitted_first_matches"] += first == w["first_violation_step"]
    shrink = deletion_audit(trial, w, c, r, mode, (last_targets, matched))
    tally["original_one_minimal"] += not shrink["deletable_on_original"]
    tally["reduced_one_minimal"] += shrink["verified_one_minimal"]
    tally["original_shortest_subsequence"] += len(
        shrink["shortest_subsequence_indexes"]
    ) == len(word)
    tally["shortest_subsequence_moves"] += len(shrink["shortest_subsequence_indexes"])
    tally["shorter_subsequence_probes"] += shrink["shorter_subsequence_probes"]
    tally["reduced_original_moves"] += len(word)
    tally["reduced_remaining_moves"] += len(shrink["kept_indexes"])
    tally["reduced_challenged_deletions"] += shrink["verification_deletions"]
    return row | {
        "first": first,
        "endpoint": len(word),
        "candidate_only_targets_at_endpoint": last_targets,
        "candidate_only_targets_on_any_prefix": sorted(any_targets),
        "attributed_targets": matched,
        "deletion": shrink,
        "counterfactuals": checks,
    }


def run(captures, destination):
    summary, details = defaultdict(Counter), []
    unique = {"positive": set(), "detected": set(), "exact_cause": set()}
    hashes = {}
    for split, count in (("dev", 90), ("validation", 30)):
        reference_run.SPLITS = {split: count}
        for name, panel in (("crosswalk", "legacy"), ("v2", "new")):
            folder = captures / f"{name}-{split}"
            proof, raw = capture(folder)
            hashes[folder.name] = {
                k: proof[k] for k in ("input_sha256", "backend_sha256", "raw_sha256")
            }
            with gzip.open(folder / "rows.json.gz") as f:
                official = {(r["id"], r["mode"]): r for r in json.load(f)}
            trials = [t for t in panel_trials(panel) if t.split == split]
            assert len(trials) * len(MODES) == len(official) == len(raw)
            for trial in trials:
                c, r = [
                    Reference(yaml.safe_load(src))
                    for src in (trial.candidate, trial.reference)
                ]
                spans = {
                    s: explicit_spans(getattr(trial, s))
                    for s in ("candidate", "reference")
                }
                for mode in MODES:
                    tally = summary[mode]
                    tally["positive"] += bool(trial.truth)
                    grade = official[trial.key, mode]
                    findings = raw[trial.key + "/" + mode]["findings"]
                    source_sets = defaultdict(set)
                    matched_registered = set()
                    claims = iter(grade["claims"])
                    for idx, w in enumerate(findings):
                        row = assess(trial, w, idx, c, r, spans, mode, tally)
                        details.append(row | {"panel": name, "split": split})
                        if w["certainty"] != "CONFIRMED":
                            continue
                        claim = next(claims)
                        assert claim["property"] == w["property_id"] and typed(
                            claim["word"], w["moves"]
                        )
                        assert row["attributed_targets"] == claim["matched"]
                        if not row["attributed_targets"]:
                            continue
                        matched_registered.update(row["attributed_targets"])
                        causal = product_paths(c.model, w["causes"])
                        source_sets["causes"].update(
                            p for p in causal if not p.startswith("invariants.")
                        )
                        source_sets["related"].update(
                            product_paths(c.model, w["locations"])
                        )
                        for alt in w.get("counterfactual_causes", []):
                            source_sets["interventions"].update(
                                product_paths(c.model, alt)
                            )
                    assert next(claims, None) is None
                    detected = bool(trial.truth) and len(matched_registered) == len(
                        trial.truth
                    )
                    assert detected == grade["detected"]
                    identity = (panel, trial.key)
                    if trial.truth:
                        unique["positive"].add(identity)
                    if detected:
                        unique["detected"].add(identity)
                        tally["detected"] += 1
                        exact = source_sets["causes"] == set(trial.edits)
                        assert exact == grade["cause"]
                        if exact:
                            unique["exact_cause"].add(identity)
                        missed_sources(tally, source_sets["causes"], set(trial.edits))
                        for label in ("causes", "related", "interventions"):
                            path_statistics(
                                tally, label, source_sets[label], set(trial.edits)
                            )
    total = Counter()
    for counts in summary.values():
        total.update(counts)
    packed = gzip.compress(
        ("\n".join(key(r) for r in details) + "\n").encode(), mtime=0
    )
    rows_path = destination.with_suffix(".jsonl.gz")
    rows_path.write_bytes(packed)
    destination.write_text(
        json.dumps(
            {
                "scope": "public dev/validation V2 reports, registered historical edits scored on complete detections",
                "captures": hashes,
                "rows_sha256": hashlib.sha256(packed).hexdigest(),
                "mode": summary,
                "unique_cases_any_mode": {k: len(v) for k, v in unique.items()},
                "all": total,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    run(args.capture, args.destination)

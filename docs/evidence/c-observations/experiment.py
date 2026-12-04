"""Freeze three blinded public C runs, then independently grade the extra observations."""

import argparse
import gzip
import hashlib
import importlib.util
import json
import math
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BENCH = ROOT / "benchmarks"
sys.path[:0] = [str(BENCH / "v2"), str(BENCH)]
import reference_run
from adjudicate import grade_trial, typed
from eligibility import normalized
from oracle import Reference, expression
from panels import panel_trials
from reference_score import key

spec = importlib.util.spec_from_file_location("public_runner", BENCH / "v2/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

MODES = ("off", "all", "focused")
DEV = ("crosswalk-dev", "v2-dev")
PUBLIC = (*DEV, "crosswalk-validation", "v2-validation", "crosswalk-final")
BASE = "92a1eb4"
BASE_RESULTS = HERE.parent / "v2-public/before-1"
COST = {"elapsed_ms", "rss_bytes"}


def emit_gzip(path, value):
    data = gzip.compress(runner.canonical(value), mtime=0)
    path.write_bytes(data)
    return runner.sha(data)


def read_gzip(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def save(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )


def select(scope):
    selected = {}
    for panel in DEV if scope == "dev" else PUBLIC:
        source, split = panel.split("-")
        with patch.dict(
            reference_run.SPLITS, {split: reference_run.SPLITS[split]}, clear=True
        ):
            selected[panel] = {
                t.key: t
                for t in panel_trials("legacy" if source == "crosswalk" else "new")
                if t.split == split
            }
    return selected


def baseline(panel, trials):
    folder = BASE_RESULTS / panel
    proof = json.loads((folder / "freeze.json").read_bytes())
    inputs = {
        t.key + "/" + m: t.input(m)
        for t in trials.values()
        for m in ("rules", "intent", "reference")
    }
    assert proof["input_sha256"] == runner.sha(runner.canonical(inputs))
    assert proof["raw_sha256"] == runner.sha((folder / "raw.json.gz").read_bytes())
    assert proof["requested_revision"].startswith(BASE)
    assert proof["contract_sha256"] == runner.sha(
        (ROOT / "BENCHMARK_V2.md").read_bytes()
    )
    assert proof["worker_sha256"] == runner.sha((BENCH / "v2/worker.py").read_bytes())
    assert proof["eligibility_sha256"] == runner.sha(
        (BENCH / "v2/eligibility.json").read_bytes()
    )
    return proof


def packet(trial, mode):
    data = trial.input("reference")
    if mode != "off":
        data["request"]["state_observation_mode"] = mode
    return data


def snapshot(tmp, revision):
    if revision:
        # The original V1 runner restores only the selected commit's backend directory.
        from importlib.util import module_from_spec, spec_from_file_location

        source = spec_from_file_location("original_runner", BENCH / "run.py")
        original = module_from_spec(source)
        source.loader.exec_module(original)
        backend, full = original.historical_backend(revision, tmp)
    else:
        backend = tmp / "backend"
        src = ROOT / "backend/rulebreak"
        for path in sorted(src.rglob("*.py")):
            copy = backend / "rulebreak" / path.relative_to(src)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy)
        full = None
    digest = hashlib.sha256()
    for path in sorted((backend / "rulebreak").rglob("*.py")):
        digest.update(
            str(path.relative_to(backend)).encode() + b"\0" + path.read_bytes()
        )
    return backend, full, digest.hexdigest()


def collect(args):
    dest = args.out
    dest.mkdir(parents=True, exist_ok=False)
    trials = select(args.scope)
    proofs = {panel: baseline(panel, cases) for panel, cases in trials.items()}
    raw, inputs = {}, {}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="rb-c-observe-") as tmp:
        backend, revision, digest = snapshot(Path(tmp), args.revision)
        empty = Path(tmp) / "empty"
        empty.mkdir()
        for panel, cases in trials.items():
            for i, (ident, trial) in enumerate(cases.items()):
                modes = MODES[i % 3 :] + MODES[: i % 3]
                if args.reverse:
                    modes = modes[::-1]
                for mode in modes:
                    label = f"{panel}/{ident}/{mode}"
                    data = packet(trial, mode)
                    inputs[label] = runner.sha(runner.canonical(data))
                    _, raw[label] = runner.worker((label, data, backend, empty))
    save(
        dest / "freeze.json",
        {
            "revision": revision,
            "source": "git archive" if revision else "worktree snapshot",
            "backend_sha256": digest,
            "scope": args.scope,
            "reverse": args.reverse,
            "workers": 1,
            "predictions": len(raw),
            "wall_seconds": time.monotonic() - started,
            "input_digests": inputs,
            "baseline_proofs": proofs,
            "raw_sha256": emit_gzip(dest / "raw.json.gz", raw),
        },
    )


def site(o):
    return o["actor"], o["field"]


def receipt(o):
    return key(
        [
            site(o),
            o["moves"],
            o["reference_moves"],
            o["candidate_after"],
            o["reference_after"],
        ]
    )


def was_read(expr, values, field):
    # Removing exactly one known variable makes the scalar interpreter raise only
    # if its lookup is actually reached, including short-circuit boolean paths.
    try:
        expression(expr, {k: v for k, v in values.items() if k != field})
    except KeyError as exc:
        if exc.args != (field,):
            raise
        return True
    return False


def reader_kinds(engine, field, owner, path, states, accepted):
    if not path:
        return set()
    move = path[-1]
    shared = engine.model["state"][field].get("scope") == "shared"
    observed = set()
    final = {actor: env | {"active_player": actor} for actor, env in states[-1].items()}
    for a, env in final.items():
        if (shared or a == owner) and was_read(
            engine.model.get("terminal", False), env, field
        ):
            observed.add("terminal")
    for outcome in engine.model.get("outcomes", []):
        if any(
            (shared or a == owner) and was_read(outcome["when"], env, field)
            for a, env in final.items()
        ):
            observed.add("outcome")
        if any(expression(outcome["when"], env) for env in final.values()):
            break
    actor = move["actor"]
    params = move.get("params", {})
    if not accepted[-1] or (not shared and owner != actor) or field in params:
        return observed
    env = states[-2][actor] | {"active_player": actor} | params
    for effect in engine.actions[move["action"]]["effects"]:
        if "add_reward" in effect:
            kind, value = "reward", effect["add_reward"]
        elif "add_contribution" in effect:
            kind, value = "contribution." + effect["add_contribution"], effect["value"]
        else:
            continue
        cond = effect.get("if", True)
        if was_read(cond, env, field) or (
            expression(cond, env) and was_read(value, env, field)
        ):
            observed.add(kind)
    return observed


class Audit:
    """The product's mapped observation must match two independent complete scalar replays."""

    def __init__(self, trial):
        self.trial = trial
        self.engines = [
            Reference(yaml.safe_load(src)) for src in (trial.candidate, trial.reference)
        ]
        request = trial.input("reference")["request"]
        self.depth = request["bounds"]["depth"]
        self.required = set(trial.policy.get("required", []))
        self.allowed = set(trial.policy.get("allowed", []))
        # Public panels publish identity mappings for actors, actions and fields.
        assert not trial.input("reference")["request"].get("alignment")

        @lru_cache(maxsize=256)
        def run(side, serialized):
            moves = json.loads(serialized)
            engine = self.engines[side]
            states, decisions = engine.replay(moves)
            return states, decisions, engine.assertions(moves)

        self.run = run

    def check(self, o):
        words = [o["moves"], o["reference_moves"]]
        checks = {
            "aligned_moves": typed(*words),
            "aligned_field": o["candidate_field"] == o["field"],
            "aligned_actor": o["actor"] == o["reference_actor"],
        }
        envs = []
        decisions = {}
        for side, (label, actor, field, moves) in enumerate(
            zip(
                ("candidate", "reference"),
                (o["actor"], o["reference_actor"]),
                (o["candidate_field"], o["field"]),
                words,
                strict=True,
            )
        ):
            states, accepted, env = self.run(side, key(moves))
            envs.append(env)
            decisions[label] = accepted
            checks[label + "_prefix_legal"] = all(accepted[:-1])
            checks[label + "_allowed"] = typed(
                o[label + "_allowed"], accepted[-1] if moves else None
            )
            checks[label + "_before"] = typed(
                o[label + "_before"], states[max(len(moves) - 1, 0)][actor][field]
            )
            checks[label + "_context"] = all(
                f in states[max(len(moves) - 1, 0)][actor]
                and typed(v, states[max(len(moves) - 1, 0)][actor][f])
                for f, v in o.get("context", {}).items()
            )
            checks[label + "_after"] = typed(
                o[label + "_after"], states[-1][actor][field]
            )
        checks["endpoint_differs"] = not typed(
            o["candidate_after"], o["reference_after"]
        )
        if "basis" in o:
            expected_basis = (
                "initial"
                if not words[0]
                else (
                    "permission"
                    if decisions["candidate"][-1] != decisions["reference"][-1]
                    else "effect"
                )
            )
            checks["basis"] = o["basis"] == expected_basis
            observable = "state." + o["field"]
            checks["within_depth"] = all(len(word) <= self.depth for word in words)
            checks["unmandated_unexcepted_field"] = (
                "*" not in self.required
                and "*" not in self.allowed
                and observable not in self.required
                and observable not in self.allowed
            )
            checks["permission_not_excepted"] = (
                expected_basis != "permission" or "permission" not in self.allowed
            )

        if o.get("read_by") or o.get("read_moves") or o.get("reference_read_moves"):
            read_paths = [o.get("read_moves", []), o.get("reference_read_moves", [])]
            checks["aligned_read_moves"] = typed(*read_paths) and bool(read_paths[0])
            checks["read_paths_within_depth"] = all(
                len(word) <= self.depth for word in read_paths
            )
            observed_readers = set()
            for i, label in enumerate(("candidate", "reference")):
                path = read_paths[i]
                checks[label + "_read_continuation"] = typed(
                    path[: len(words[i])], words[i]
                )
                states, accepted, _ = self.run(i, key(path))
                observed_readers.update(
                    reader_kinds(
                        self.engines[i],
                        o["candidate_field"] if i == 0 else o["field"],
                        o["actor"] if i == 0 else o["reference_actor"],
                        path,
                        states,
                        accepted,
                    )
                )
                checks[label + "_read_prefix_legal"] = all(accepted[:-1])
                decisions[label + "_read"] = accepted
            checks["named_rule_really_read_field"] = (
                bool(o.get("read_by")) and set(o["read_by"]) <= observed_readers
            )
        valid = all(checks.values())
        target = []
        if valid:
            c, r = envs
            for i, truth in enumerate(self.trial.truth):
                f = o["field"]
                if (
                    f in normalized(truth)
                    and not typed(c[f], r[f])
                    and expression(truth, c)
                    and not expression(truth, r)
                ):
                    target.append(i)
        return {
            "valid": valid,
            "failed_checks": [k for k, v in checks.items() if not v],
            "decisions": decisions,
            "targets": target,
        }


def old_state_item(w):
    actor = w["actor"]
    field = w["property_id"].removeprefix("state.")
    item = {
        "field": field,
        "candidate_field": field,
        "actor": actor,
        "reference_actor": actor,
    }
    for side, prefix in (("candidate", ""), ("reference", "reference_")):
        frames = w[prefix + "trace"]
        start = frames[-1]["before"] if frames else w[prefix + "initial"]
        item[prefix + "moves"] = w[prefix + "moves"]
        item[side + "_before"] = start[actor]["state"][field]
        item[side + "_after"] = w["expected" if prefix else "actual"]
        item[side + "_allowed"] = frames[-1]["allowed"] if frames else None
    return item


def confirmed_targets(claims):
    return {i for c in claims for i in c["matched"]}


def evaluate(trial, panel, mode, raw, old, base_row, audit):
    warnings = raw.get("findings", [])
    previous = old["findings"]
    missing = Counter(
        key(w) for w in previous if w["certainty"] == "CONFIRMED"
    ) - Counter(key(w) for w in warnings if w["certainty"] == "CONFIRMED")
    fixed = grade_trial(
        trial, "reference", raw, {}, {"status": base_row["eligibility"]}, {}
    )
    prior = []
    for w in previous:
        if w["kind"] == "state" and w["certainty"] == "NEEDS_INTENT":
            o = old_state_item(w)
            prior.append((o, audit.check(o)))
    base_targets = confirmed_targets(base_row["claims"])
    official_targets = confirmed_targets(fixed["claims"])
    needed = set(range(len(trial.truth)))
    prior_targets = {i for _, a in prior for i in a["targets"]}
    prior_sites = {site(o) for o, _ in prior}
    prior_receipts = {receipt(o) for o, _ in prior}
    automatic = []
    related_rank = newly_related_rank = complete_rank = None
    found = set(official_targets)
    if needed and found == needed:
        complete_rank = 0
    for rank, o in enumerate(raw.get("state_observations", []), 1):
        result = audit.check(o)
        matched = set(result["targets"])
        if matched and related_rank is None:
            related_rank = rank
        if matched - official_targets and newly_related_rank is None:
            newly_related_rank = rank
        found.update(matched)
        if needed and found == needed and complete_rank is None:
            complete_rank = rank
        automatic.append(
            {
                "rank": rank,
                "actor": o["actor"],
                "field": o["field"],
                "moves": o["moves"],
                "reference_moves": o["reference_moves"],
                "receipt": receipt(o),
                "basis": o["basis"],
                "read_by": o.get("read_by"),
                "read_moves": o.get("read_moves", []),
                "reference_read_moves": o.get("reference_read_moves", []),
                "prior_site": site(o) in prior_sites,
                "prior_receipt": receipt(o) in prior_receipts,
                **result,
            }
        )
    baseline_mismatch = [
        k for k in old if k not in COST and (k not in raw or not typed(old[k], raw[k]))
    ]
    control = None
    if not needed:
        candidate, reference = audit.engines
        different_sections = sorted(
            k
            for k in candidate.model.keys() | reference.model.keys()
            if not typed(candidate.model.get(k), reference.model.get(k))
        )
        control = {
            "different_sections": different_sections,
            "different_initial": not typed(candidate.initial, reference.initial),
            "required": trial.policy.get("required", []),
            "allowed": trial.policy.get("allowed", []),
        }
    return {
        "panel": panel,
        "id": trial.key,
        "game": trial.game,
        "mode": mode,
        "positive": bool(needed),
        "control": control,
        "registered_targets": sorted(needed),
        "baseline_official_targets": sorted(base_targets),
        "official_targets": sorted(official_targets),
        "official_detected": fixed["detected"],
        "official_cause": fixed["cause"],
        "baseline_cause": base_row["cause"],
        "fixed_claims_match": typed(base_row["claims"], fixed["claims"]),
        "official_claims": len(fixed["claims"]),
        "official_target_claims": sum(bool(c["matched"]) for c in fixed["claims"]),
        "original_required_witnesses_missing": missing.total(),
        "old_packet_differences": baseline_mismatch,
        "status": raw["status"],
        "reason": raw.get("reason"),
        "extent": raw.get("search_extent"),
        "bounds": raw.get("bounds"),
        "states": raw.get("states"),
        "transitions": raw.get("transitions"),
        "elapsed_ms": raw.get("elapsed_ms"),
        "rss_bytes": raw.get("rss_bytes"),
        "extra_product_metadata": {
            k: v for k, v in raw.items() if k not in old and k != "state_observations"
        },
        "raw_findings": len(warnings),
        "prior_needs_intent_state": len(prior),
        "prior_valid": sum(a["valid"] for _, a in prior),
        "prior_state_targets": sorted(prior_targets),
        "detected_with_prior_state": bool(needed)
        and base_targets | prior_targets == needed,
        "automatic": automatic,
        "reported": len(automatic),
        "total_reports": len(warnings) + len(automatic),
        "related_rank": related_rank,
        "newly_related_rank": newly_related_rank,
        "complete_rank": complete_rank,
        "case_targets": sorted(found),
        "detected": bool(needed) and found == needed,
        "including_prior_detected": bool(needed) and found | prior_targets == needed,
    }


def distribution(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return {"measured": 0}
    return {
        "measured": len(values),
        "sum": sum(values),
        "median": statistics.median(values),
        "mean": statistics.mean(values),
        "max": values[-1],
        "p95": values[math.ceil(0.95 * len(values)) - 1],
    }


def summarize(rows):
    n = len(rows)
    positives = sum(r["positive"] for r in rows)
    observations = [o for r in rows for o in r["automatic"]]
    official_hits = sum(r["official_detected"] for r in rows)
    hits = sum(r["detected"] for r in rows)

    def cases(test):
        return [r["panel"] + "/" + r["id"] for r in rows if test(r)]

    return {
        "cases": n,
        "official_recall": [official_hits, positives],
        "augmented_recall": [hits, positives],
        "new_vs_92a1eb4": cases(
            lambda r: (
                r["detected"]
                and not (
                    r["positive"]
                    and r["baseline_official_targets"] == r["registered_targets"]
                )
            )
        ),
        "lost_vs_92a1eb4": cases(
            lambda r: (
                not r["detected"]
                and r["positive"]
                and r["baseline_official_targets"] == r["registered_targets"]
            )
        ),
        "official_normal_fp": [
            sum(not r["positive"] and bool(r["official_claims"]) for r in rows),
            n - positives,
        ],
        "normal_cases_with_automatic_difference": [
            sum(not r["positive"] and bool(r["reported"]) for r in rows),
            n - positives,
        ],
        "normal_control_groups": {
            group: {
                "cases": len(controls),
                "cases_with_extra_reports": sum(bool(r["reported"]) for r in controls),
                "extra_reports": sum(r["reported"] for r in controls),
                "official_fp": sum(bool(r["official_claims"]) for r in controls),
            }
            for group, controls in (
                (
                    "identical",
                    [
                        r
                        for r in rows
                        if r["control"] is not None
                        and not r["control"]["different_sections"]
                    ],
                ),
                (
                    "different_start",
                    [
                        r
                        for r in rows
                        if r["control"] is not None
                        and r["control"]["different_initial"]
                    ],
                ),
                (
                    "same_start_variant",
                    [
                        r
                        for r in rows
                        if r["control"] is not None
                        and r["control"]["different_sections"]
                        and not r["control"]["different_initial"]
                    ],
                ),
            )
        },
        "normal_automatic_reports": sum(
            r["reported"] for r in rows if not r["positive"]
        ),
        "old_needs_intent_state_reports": sum(
            r["prior_needs_intent_state"] for r in rows
        ),
        "old_needs_intent_valid": sum(r["prior_valid"] for r in rows),
        "normal_prior_needs_intent_reports": sum(
            r["prior_needs_intent_state"] for r in rows if not r["positive"]
        ),
        "normal_cases_with_prior_needs_intent_state": sum(
            bool(r["prior_needs_intent_state"]) for r in rows if not r["positive"]
        ),
        "basis": dict(Counter(o["basis"] for o in observations)),
        "read_by": dict(
            Counter(tag for o in observations for tag in o["read_by"] or [])
        ),
        "official_plus_prior_needs_intent_recall": [
            sum(r["detected_with_prior_state"] for r in rows),
            positives,
        ],
        "official_plus_prior_and_automatic_recall": [
            sum(r["including_prior_detected"] for r in rows),
            positives,
        ],
        "automatic_reports_at_old_site": sum(o["prior_site"] for o in observations),
        "automatic_reports_at_old_receipt": sum(
            o["prior_receipt"] for o in observations
        ),
        "official_claims": sum(r["official_claims"] for r in rows),
        "official_target_claims": sum(r["official_target_claims"] for r in rows),
        "official_causes": sum(r["official_cause"] for r in rows),
        "same_fixed_claims": sum(r["fixed_claims_match"] for r in rows),
        "original_confirmed_witnesses_missing": sum(
            r["original_required_witnesses_missing"] for r in rows
        ),
        "original_output_exact_except_cost_and_additions": sum(
            not r["old_packet_differences"] for r in rows
        ),
        "old_packet_changed_fields": dict(
            Counter(k for r in rows for k in r["old_packet_differences"])
        ),
        "automatic_valid": [sum(o["valid"] for o in observations), len(observations)],
        "automatic_attributed": [
            sum(bool(o["targets"]) for o in observations),
            len(observations),
        ],
        "status": dict(Counter(r["status"] for r in rows)),
        "extent": dict(Counter(str(r["extent"]) for r in rows)),
        "stop_reasons": dict(Counter(r["reason"] for r in rows)),
        "observation_limits": dict(
            Counter(
                tag
                for r in rows
                for tag in r["extra_product_metadata"].get(
                    "state_observation_limits", []
                )
            )
        ),
        "cases_with_observation_limits": cases(
            lambda r: bool(r["extra_product_metadata"].get("state_observation_limits"))
        ),
        "bounds": [json.loads(s) for s in sorted({key(r["bounds"]) for r in rows})],
        "states": distribution(r["states"] for r in rows),
        "transitions": distribution(r["transitions"] for r in rows),
        "worker_ms": distribution(r["elapsed_ms"] for r in rows),
        "rss_bytes": distribution(r["rss_bytes"] for r in rows),
        "raw_findings_per_case": distribution(r["raw_findings"] for r in rows),
        "automatic_reports_per_case": distribution(r["reported"] for r in rows),
        "total_reports_per_case": distribution(r["total_reports"] for r in rows),
        "first_target_rank": distribution(r["related_rank"] for r in rows),
        "first_additional_target_rank": distribution(
            r["newly_related_rank"] for r in rows
        ),
        "all_targets_rank_official_is_zero": distribution(
            r["complete_rank"] for r in rows
        ),
    }


def subsets(rows):
    result = {}
    for panel, ident in sorted({(r["panel"], r["id"]) for r in rows}):
        pair = {r["mode"]: r for r in rows if (r["panel"], r["id"]) == (panel, ident)}
        simple, focus = pair["all"], pair["focused"]

        def values(r, attr):
            if attr == "fields":
                return {key([o["actor"], o["field"]]) for o in r["automatic"]}
            if attr == "receipts":
                return {o["receipt"] for o in r["automatic"]}
            return set(r["case_targets"])

        delta = {}
        for attr in ("fields", "receipts", "targets"):
            a, b = values(simple, attr), values(focus, attr)
            delta[attr] = {
                "common": len(a & b),
                "all_only": sorted(a - b),
                "focused_only": sorted(b - a),
            }
        result[f"{panel}/{ident}"] = delta | {
            "all_detected": simple["detected"],
            "focused_detected": focus["detected"],
            "all_first_target": simple["related_rank"],
            "focused_first_target": focus["related_rank"],
        }
    return result


def grade(dest):
    meta = json.loads((dest / "freeze.json").read_bytes())
    packed = (dest / "raw.json.gz").read_bytes()
    assert runner.sha(packed) == meta["raw_sha256"]
    raw = json.loads(gzip.decompress(packed))
    trials = select(meta["scope"])
    rows = []
    assert (
        len(raw)
        == meta["predictions"]
        == sum(len(cases) for cases in trials.values()) * len(MODES)
    )
    for panel, cases in trials.items():
        assert typed(baseline(panel, cases), meta["baseline_proofs"][panel])
        prior = read_gzip(BASE_RESULTS / panel / "raw.json.gz")
        prior_rows = {
            r["id"]: r
            for r in read_gzip(BASE_RESULTS / panel / "rows.json.gz")
            if r["mode"] == "reference"
        }
        for ident, t in cases.items():
            audit = Audit(t)
            for mode in MODES:
                label = f"{panel}/{ident}/{mode}"
                assert meta["input_digests"][label] == runner.sha(
                    runner.canonical(packet(t, mode))
                )
                rows.append(
                    evaluate(
                        t,
                        panel,
                        mode,
                        raw[label],
                        prior[ident + "/reference"],
                        prior_rows[ident],
                        audit,
                    )
                )
    groups = {"selected": rows}
    for panel in trials:
        groups[panel] = [r for r in rows if r["panel"] == panel]
    pairs = subsets(rows)
    common_ranks = [
        (r["all_first_target"], r["focused_first_target"])
        for r in pairs.values()
        if r["all_first_target"] is not None and r["focused_first_target"] is not None
    ]
    emit_gzip(dest / "grades.json.gz", rows)
    emit_gzip(dest / "all-vs-focused.json.gz", pairs)
    save(
        dest / "summary.json",
        {
            "revision": meta["revision"],
            "backend_sha256": meta["backend_sha256"],
            "scope": meta["scope"],
            "worker_count": 1,
            "wall_seconds": meta["wall_seconds"],
            "definition": "Official fixed claims only in off; augmented = union of fixed registered targets and independently reproduced, field-attributed additional observations. Prior NEEDS_INTENT state evidence is counted separately. Additional observations on controls are descriptive differences, not official false positives. Ranks are one-based within the additional list.",
            "panels": {
                g: {m: summarize([r for r in rs if r["mode"] == m]) for m in MODES}
                for g, rs in groups.items()
            },
            "first_target_rank_on_common_cases": {
                "all": distribution(a for a, _ in common_ranks),
                "focused": distribution(b for _, b in common_ranks),
                "focused_earlier": sum(b < a for a, b in common_ranks),
                "focused_later": sum(b > a for a, b in common_ranks),
                "same": sum(b == a for a, b in common_ranks),
            },
            "all_vs_focused": {
                a: {
                    k: sum(
                        len(d[a][k]) if k != "common" else d[a][k]
                        for d in pairs.values()
                    )
                    for k in ("all_only", "focused_only", "common")
                }
                for a in ("fields", "receipts", "targets")
            },
            "lost_cases_all_to_focused": [
                i
                for i, d in pairs.items()
                if d["all_detected"] and not d["focused_detected"]
            ],
            "new_cases_all_to_focused": [
                i
                for i, d in pairs.items()
                if not d["all_detected"] and d["focused_detected"]
            ],
        },
    )


def repeat(left, right, out):
    """Compare full non-cost packets and independent grades from two runs of one revision."""
    frozen = [json.loads((f / "freeze.json").read_bytes()) for f in (left, right)]
    for field in ("backend_sha256", "scope", "input_digests", "baseline_proofs"):
        assert typed(frozen[0][field], frozen[1][field]), field
    raw = []
    grades = []
    for f, cert in zip((left, right), frozen, strict=True):
        assert runner.sha((f / "raw.json.gz").read_bytes()) == cert["raw_sha256"]
        raw.append(read_gzip(f / "raw.json.gz"))
        grades.append(
            {
                f"{r['panel']}/{r['id']}/{r['mode']}": r
                for r in read_gzip(f / "grades.json.gz")
            }
        )
    assert raw[0].keys() == raw[1].keys() == grades[0].keys() == grades[1].keys()

    def differences(first, second):
        return {
            k: sorted(
                f
                for f in first[k].keys() | second[k].keys()
                if f not in COST
                and (
                    f not in first[k]
                    or f not in second[k]
                    or not typed(first[k][f], second[k][f])
                )
            )
            for k in first
        }

    predictions, scoring = differences(*raw), differences(*grades)
    save(
        out,
        {
            "backend_sha256": frozen[0]["backend_sha256"],
            "scope": frozen[0]["scope"],
            "packets": len(raw[0]),
            "equal_predictions": sum(not v for v in predictions.values()),
            "equal_grades": sum(not v for v in scoring.values()),
            "prediction_differences": {k: v for k, v in predictions.items() if v},
            "grade_differences": {k: v for k, v in scoring.items() if v},
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    collect_parser = sub.add_parser("collect")
    collect_parser.add_argument("out", type=Path)
    code = collect_parser.add_mutually_exclusive_group(required=True)
    code.add_argument("--revision")
    code.add_argument("--worktree", action="store_true")
    collect_parser.add_argument("--scope", choices=("dev", "public"), default="dev")
    collect_parser.add_argument("--reverse", action="store_true")
    sub.add_parser("grade").add_argument("out", type=Path)
    repeats = sub.add_parser("repeat")
    for name in ("left", "right", "out"):
        repeats.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.stage == "collect":
        collect(args)
    elif args.stage == "grade":
        grade(args.out)
    else:
        repeat(args.left, args.right, args.out)

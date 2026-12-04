"""Oracle-only scoring after capture; this module never imports the RuleBreak product."""

import gzip
import hashlib
import json
import time
from collections import Counter, deque
from pathlib import Path

import yaml
from eligibility import normalized
from evidence import evidence, reason, total
from inputs import payloads
from oracle import Reference, expression
from panels import panel_trials
from prose_score import grade_prose
from reference_repair_run import check_protected
from reference_score import key, locations
from repair_audit import exact_script, proper_subsets

HERE = Path(__file__).resolve().parent


def typed(a, b):
    return key(a) == key(b)


def views(oracle, position):
    return {
        actor: {
            "state": {f: row[f] for f in oracle.model["state"]},
            "contribution": {f: row[f] for f in oracle.model["contribution"]},
            "reward": row["reward"],
            "terminal": bool(expression(oracle.model.get("terminal", False), row)),
        }
        for actor, row in position.items()
    }


def replay(oracle, word, frames, initial):
    states, allowed = oracle.replay(word)
    return (
        typed(initial, views(oracle, states[0]))
        and len(frames) == len(word)
        and all(allowed[:-1])
        and all(
            typed(frame["allowed"], ok)
            and frame.get("reason") == reason(oracle, a, m, ok)
            and typed(frame["before"], views(oracle, a))
            and typed(frame["after"], views(oracle, b))
            for a, b, ok, frame, m in zip(
                states[:-1], states[1:], allowed, frames, word, strict=True
            )
        )
    )


def observation(trial, w, c, r, mode):
    word = w["moves"]
    states, allowed = c.replay(word)
    actor = w["actor"]
    pre, post = states[max(0, len(word) - 1)][actor], states[-1][actor]
    pre = {"active_player": actor, **pre}
    post = {"active_player": actor, **post}
    old = (
        pre
        | {"pre_" + f: v for f, v in pre.items()}
        | (word[-1].get("params", {}) if word else {})
    )
    new = old | post | {"post_" + f: v for f, v in post.items()}
    kind = w["kind"]
    if mode == "reference":
        required = trial.policy.get("required", [])
        observable = w["property_id"]
        if (
            observable not in required and "*" not in required
        ) or observable in trial.policy.get("allowed", []):
            return None
        other, ok = r.replay(word)
        if not typed(w["reference_moves"], word) or not all(ok[:-1]):
            return None
        if kind == "permission" and word:
            return ok[-1], allowed[-1], {"allowed", "action"}
        if kind == "terminal":
            return (
                views(r, other[-1])[actor]["terminal"],
                views(c, states[-1])[actor]["terminal"],
                {"terminal"},
            )
        if kind in ("state", "contribution", "reward"):
            f = observable.split(".")[-1]
            return other[-1][actor][f], post[f], {f}
        return None
    if mode == "intent":
        p = next(
            (
                x
                for x in trial.properties
                if x["id"] == w["property_id"] and x["kind"] == kind
            ),
            None,
        )
    else:
        p = None
        if (
            kind == "invariant"
            and w["basis"] == "explicit"
            and w["property_id"].startswith("invariant_")
        ):
            index = int(w["property_id"].split("_")[-1])
            p = {"kind": kind, "expect": c.model["invariants"][index]}
    if not p:
        return None
    if p.get("actor") not in (None, actor):
        return None
    if "action" in p and (not word or word[-1]["action"] != p["action"]):
        return None
    if not expression(p.get("when", True), old if "action" in p else post):
        return None
    if kind == "permission":
        return bool(expression(p["expect"], old)), allowed[-1], {"allowed", "action"}
    if kind in ("invariant", "transition"):
        return (
            True,
            bool(expression(p["expect"], new if kind == "transition" else post)),
            normalized(p["expect"]),
        )
    if kind in {"resource_conservation", "resource_growth"}:
        if not allowed or not allowed[-1]:
            return None

        target = total(c, states[-2], p) + expression(p.get("balance", 0), old)
        actual = total(c, states[-1], p)
        if kind == "resource_growth" and actual <= target:
            return None
        return target, actual, set(p["fields"])
    return None


def strict_closure(fixed, clean, deadline):
    choices = {key(m): m for o in (fixed, clean) for m in o.grounded()}
    seen = set()
    queue = deque([(fixed.initial, clean.initial, 0)])
    while queue:
        a, b, level = queue.popleft()
        if not typed(views(fixed, a), views(clean, b)):
            return False
        for m in choices.values():
            if time.monotonic() > deadline:
                return None
            x, ok = fixed.step(a, m)
            y, expected = clean.step(b, m)
            if ok != expected:
                return False
            if ok:
                pair = key([x, y])
                if pair not in seen:
                    if level >= 24 or len(seen) >= 12000:
                        return None
                    seen.add(pair)
                    queue.append((x, y, level + 1))
    return True


def repair_grade(trial, output, original, ref, controls, claims):
    offered = output.get("candidates", [])
    failed = {
        "proposed": bool(offered),
        "product_accepted": bool(
            offered and offered[0].get("verification") == "PROVEN"
        ),
        "passed": False,
        "protected": [],
    }
    if not offered:
        return failed
    try:
        patch = offered[0]
        fixed = Reference(yaml.safe_load(patch["source"]))
        script_ok = exact_script(original.model, fixed.model, patch["edits"])
        if not script_ok:
            return failed | {"script_verified": False}
        if trial.baseline:
            selected = controls[trial.game]
            preserved = [check_protected(fixed, ref, c) for c in selected]
            actions = {e.split(".")[1] for e in trial.edits if e.startswith("actions.")}
            control_actions = {
                m if isinstance(m, str) else m["action"]
                for ctrl in selected
                for m in ctrl["witness"]
            }
            feature = bool(preserved) and actions <= control_actions
        else:
            # Both public panels register sibling choices for the same named
            # promotion/crowning feature, to catch repairs that suppress play.
            preserved = [
                typed(fixed.replay(w), ref.replay(w)) and all(ref.replay(w)[1])
                for w in trial.protected
            ]
            feature = bool(trial.protected)
        words = {
            i: [c["word"] for c in claims if i in c["matched"]]
            for i in range(len(trial.truth))
        }
        witnesses = all(words.values()) and bool(words)
        if trial.baseline and trial.truth:
            words[0].append(trial.baseline["witness"])
        ceases = witnesses and all(
            original.check(w, trial.truth[i])
            and not ref.check(w, trial.truth[i])
            and not fixed.check(w, trial.truth[i])
            for i, traces in words.items()
            for w in traces
        )
        deadline = time.monotonic() + 60
        same = strict_closure(fixed, ref, deadline)
        minimal = bool(same) and all(
            strict_closure(Reference(subset), ref, deadline) is False
            for subset in proper_subsets(original.model, patch["edits"])
        )
        return {
            "proposed": True,
            "product_accepted": failed["product_accepted"],
            "passed": bool(
                failed["product_accepted"]
                and trial.truth
                and same
                and minimal
                and feature
                and ceases
                and all(preserved)
            ),
            "script_verified": True,
            "counterexamples_resolved": bool(ceases),
            "protected": preserved,
            "same_feature_protected": feature,
            "minimal": minimal,
            "reference_closure": same,
            "edits": len(patch["edits"]),
        }
    except (KeyError, ValueError, TypeError, IndexError, StopIteration):
        return failed | {"reason": "malformed_or_unsupported_repair"}


def grade_trial(trial, mode, output, repair, eligibility, controls):
    c, r = (
        Reference(yaml.safe_load(trial.candidate)),
        Reference(yaml.safe_load(trial.reference)),
    )
    claims = {}
    for w in output.get("findings", []) or (
        [output["witness"]] if output.get("witness") else []
    ):
        if w.get("certainty") != "CONFIRMED":
            continue
        ident = key([w["property_id"], w["locations"], w["moves"]])
        if ident in claims:
            continue
        word = w["moves"]
        matches = []
        reproduced = replay(c, word, w["trace"], w["initial"])
        if mode == "reference":
            reproduced = reproduced and replay(
                r,
                w["reference_moves"],
                w["reference_trace"],
                w.get("reference_initial", {}),
            )
        obs = observation(trial, w, c, r, mode)
        valid = (
            evidence(trial, w, c, r, mode)
            and obs is not None
            and type(obs[0]) is type(obs[1])
            and not typed(obs[0], obs[1])
            and typed(w["expected"], obs[0])
            and typed(w["actual"], obs[1])
        )
        if valid and reproduced and w["source"] and w["locations"]:
            cand_env, clean_env = c.assertions(word), r.assertions(word)
            for index, truth in enumerate(trial.truth):
                overlapping = normalized(truth) & obs[2]
                connected = any(
                    not typed(cand_env.get(f), clean_env.get(f)) for f in overlapping
                )
                if (
                    expression(truth, cand_env)
                    and not expression(truth, clean_env)
                    and connected
                ):
                    matches.append(index)
        declared = {"locations": w.get("causes", w["locations"])}
        paths = {
            p for p in locations(c.model, declared) if not p.startswith("invariants.")
        }
        claims[ident] = {
            "replayed": bool(reproduced and valid),
            "matched": matches,
            "word": word,
            "oracle_supported": obs is not None,
            "locations": sorted(paths),
            "property": w["property_id"],
        }
    found = {i for claim in claims.values() for i in claim["matched"]}
    detected = bool(trial.truth) and len(found) == len(trial.truth)
    sources = {
        p for claim in claims.values() if claim["matched"] for p in claim["locations"]
    }
    outcome = repair_grade(trial, repair, c, r, controls, list(claims.values()))
    return {
        "id": trial.key,
        "game": trial.game,
        "split": trial.split,
        "mode": mode,
        "positive": bool(trial.truth),
        "eligibility": eligibility["status"],
        "detected": detected,
        "cause": detected and sources == set(trial.edits),
        "status": output["status"],
        "reason": output.get("reason"),
        "claims": list(claims.values()),
        "repair": outcome,
        "repair_status": repair.get("status"),
        "states": output.get("states"),
        "transitions": output.get("transitions"),
        "elapsed_ms": output.get("elapsed_ms"),
        "rss_bytes": output.get("rss_bytes"),
    }


def ratio(n, d):
    return {"n": n, "d": d, "rate": n / d if d else None}


def summarize(rows, repairs):
    pos = [r for r in rows if r["positive"]]
    eligible = [r for r in pos if r["eligibility"] == "eligible"]
    negative = [r for r in rows if not r["positive"]]
    tp = sum(r["detected"] for r in rows)
    wrong = sum(any(not claim["matched"] for claim in r["claims"]) for r in rows)
    all_claims = [c for r in rows for c in r["claims"]]
    accepted = [r for r in rows if r["repair"]["product_accepted"]]
    recall = ratio(tp, len(pos))
    precision = ratio(tp, tp + wrong)
    f1 = (
        None
        if precision["rate"] is None
        else (2 * tp / (2 * tp + wrong + len(pos) - tp) if pos else None)
    )
    return {
        "cases": len(rows),
        "positives": len(pos),
        "negatives": len(negative),
        "all_recall": recall,
        "eligible_recall": ratio(sum(r["detected"] for r in eligible), len(eligible)),
        "unadjudicated": sum(r["eligibility"] == "unadjudicated" for r in rows),
        "precision": precision,
        "f1": f1,
        "normal_fpr": ratio(sum(bool(r["claims"]) for r in negative), len(negative)),
        "cause": ratio(sum(r["cause"] for r in rows), len(pos)),
        "replay": ratio(sum(c["replayed"] for c in all_claims), len(all_claims)),
        "finding_precision": ratio(
            sum(bool(c["matched"]) for c in all_claims), len(all_claims)
        ),
        "repair": ratio(sum(r["repair"]["passed"] for r in rows), len(pos))
        if repairs
        else None,
        "proposed": sum(r["repair"]["proposed"] for r in rows),
        "product_accepted": len(accepted),
        "product_accepted_preservation": ratio(
            sum(
                bool(r["repair"].get("same_feature_protected"))
                and bool(r["repair"]["protected"])
                and all(r["repair"]["protected"])
                for r in accepted
            ),
            len(accepted),
        ),
        "repair_decisions": dict(Counter(r["repair_status"] for r in rows)),
        "statuses": dict(Counter(r["status"] for r in rows)),
        "stop_reasons": dict(Counter(r["reason"] for r in rows)),
        "uncertain_fraction": ratio(
            sum(
                r["status"]
                in {
                    "NEEDS_INTENT",
                    "POTENTIAL_RISK",
                    "INCONCLUSIVE",
                    "UNSUPPORTED",
                    "BOUNDED_NO_FINDING",
                }
                for r in rows
            ),
            len(rows),
        ),
    }


def grade(out, destination=None):
    if destination is None:
        destination = out
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / "summary.json").exists():
        raise ValueError(
            "Choose a fresh --grades directory to retain earlier adjudication"
        )
    proof = json.loads((out / "freeze.json").read_text())
    packed = (out / "raw.json.gz").read_bytes()
    assert proof["raw_sha256"] == hashlib.sha256(packed).hexdigest()
    assert (
        proof["eligibility_sha256"]
        == hashlib.sha256((HERE / "eligibility.json").read_bytes()).hexdigest()
    )
    inputs = payloads(proof["panel"], proof["repair_requested"], proof.get("split"))
    assert proof["input_sha256"] == hashlib.sha256(key(inputs).encode()).hexdigest()
    assert (
        proof["contract_sha256"]
        == hashlib.sha256(
            (HERE.parents[1] / "BENCHMARK_V2.md").read_bytes()
        ).hexdigest()
    )
    raw = json.loads(gzip.decompress(packed))
    assert raw.keys() == inputs.keys() and len(raw) == proof["count"]
    if proof["panel"] == "prose":
        rows = grade_prose(json.loads((HERE / "prose.json").read_text()), raw)
        summary = {
            lang: {
                kind: ratio(
                    sum(
                        r.get(field, False)
                        for r in rows
                        if r["language"] == lang and r["panel"] == panel
                    ),
                    sum(r["language"] == lang and r["panel"] == panel for r in rows),
                )
                for kind, panel, field in (
                    ("automatic", "free", "base"),
                    ("paraphrase", "free", "paraphrase"),
                    ("after_clarification", "clarification", "success"),
                )
            }
            for lang in ("ko", "en")
        }
    else:
        trials = [
            t
            for t in panel_trials(proof["panel"])
            if proof.get("split") in (None, t.split)
        ]
        eligibility = json.loads((HERE / "eligibility.json").read_text())
        controls = {}
        for t in trials:
            if t.baseline and not t.truth:
                controls.setdefault(t.game, []).append(t.baseline)
        rows = []
        for t in trials:
            for mode in ("rules", "intent", "reference"):
                k = t.key + "/" + mode
                rows.append(
                    grade_trial(
                        t,
                        mode,
                        raw[k],
                        raw.get(k + "/repair", {}),
                        eligibility[t.key],
                        controls,
                    )
                )
        splits = sorted({r["split"] for r in rows})
        summary = {
            s: {
                mode: summarize(
                    [
                        r
                        for r in rows
                        if r["mode"] == mode and (s == "all" or r["split"] == s)
                    ],
                    proof["repair_requested"],
                )
                for mode in ("rules", "intent", "reference")
            }
            for s in ["all", *splits]
        }
    (destination / "rows.json.gz").write_bytes(
        gzip.compress(key(rows).encode(), mtime=0)
    )
    (destination / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("Graded", len(rows), "rows in", out)

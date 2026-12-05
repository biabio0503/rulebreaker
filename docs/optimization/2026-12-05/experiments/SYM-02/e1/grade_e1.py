"""Grade sealed E1 predictions with the independent reference interpreter. No product imports."""

import argparse
import ast
import gzip
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

from collect_e1 import ARMS, BOUNDS, EXPERIMENT, canonical, sha, verify_manifest


def setup(repo):
    sys.path[:0] = [
        str(repo / "benchmarks/v2"),
        str(repo / "benchmarks"),
        str(repo / EXPERIMENT / "experiments"),
    ]
    global frames_match, reason, expression, interpreter, terminal, outcome
    from adjudicate import replay as frames_match
    from audit_synthetic_v1 import interpreter, terminal
    from audit_synthetic_v1 import transition_outcome as outcome
    from evidence import reason
    from oracle import expression


def same(a, b):
    return canonical(a) == canonical(b)


def variables(expr):
    if not isinstance(expr, str):
        return set()
    return {
        n.id
        for n in ast.walk(ast.parse(expr.strip(), mode="eval"))
        if isinstance(n, ast.Name)
    } - {"true", "false"}


def ratio(n, d):
    return {"n": n, "d": d, "rate": n / d if d else None}


def stats(values):
    if not values:
        return {"n": 0, "median": None, "p95": None, "max": None}
    return {
        "n": len(values),
        "median": statistics.median(values),
        "p95": sorted(values)[math.ceil(0.95 * len(values)) - 1],
        "max": max(values),
    }


def prefix(row, name):
    return {name + k: v for k, v in row.items()}


def peer_observation(c, w, prop, states, allowed, move, i, pre, post):
    """Independently execute both grounded moves on the same reachable pre-state."""
    actor = w["actor"]
    facts = w["observed"]
    peer_name = facts["peer_action"]
    if peer_name == move["action"] or peer_name not in c.actions:
        return
    args = {
        k[len("peer_param.") :]: v
        for k, v in facts.items()
        if k.startswith("peer_param.")
    }
    if sorted(canonical(v) for v in args.values()) != sorted(
        canonical(v) for v in move.get("params", {}).values()
    ):
        return
    peer = {"actor": actor, "action": peer_name, "params": args}
    before = states[i - 1]
    sibling, admitted = c.step(before, peer)
    obs = {
        "peer_action": peer_name,
        "peer_allowed": admitted,
        "step_reason": reason(c, before, move, allowed[i - 1]),
        "peer_reason": reason(c, before, peer, admitted),
        **{"peer_param." + k: v for k, v in args.items()},
    }
    if any(
        obs[k] not in ("ALLOWED", "GUARD_FALSE") for k in ("peer_reason", "step_reason")
    ):
        return
    if prop["kind"] == "permission":
        expected, actual = admitted, allowed[i - 1]
        if not same(expected, expression(prop["expect"], pre)):
            return
    elif prop["kind"] == "transition":
        if not (admitted and allowed[i - 1]) or expression(prop["expect"], post):
            return
        field, peer_field = facts["field"], facts["peer_field"]
        if not same(before[actor][field], before[actor][peer_field]):
            return
        obs.update(field=field, peer_field=peer_field, before=before[actor][field])
        expected, actual = sibling[actor][peer_field], states[i][actor][field]
    else:
        return
    if not same(expected, actual):
        return expected, actual, obs


def scalar_condition(c, w, prop, states, allowed, move, i):
    """Recompute the condition and evidence on this edge or state, never from reported observations."""
    actor = w["actor"]
    last = states[i][actor]
    kind = prop["kind"]
    if prop.get("actor") not in (None, actor):
        return
    if kind == "deadlock":
        if terminal(c, states[i]) or any(c.step(states[i], m)[1] for m in c.grounded()):
            return
        return (
            "legal successor or terminal",
            "no legal successor",
            {"tested_choices": len(list(c.grounded()))},
        )
    if kind == "invariant":
        if expression(prop.get("when", True), last) and not expression(
            prop["expect"], last
        ):
            fields = variables(prop.get("when", True)) | variables(prop["expect"])
            return True, False, {k: last[k] for k in fields}
        return
    if not move or prop.get("action") != move["action"] or actor != move["actor"]:
        return
    params = move.get("params", {})
    if any(
        k not in params or not same(params[k], v)
        for k, v in prop.get("params", {}).items()
    ):
        return
    old = states[i - 1][actor]
    pre = old | prefix(old, "pre_") | params
    post = pre | last | prefix(last, "post_") | params
    if not expression(prop.get("when", True), pre):
        return
    if "peer_action" in w.get("observed", {}):
        return peer_observation(c, w, prop, states, allowed, move, i, pre, post)
    obs = {"step_reason": reason(c, states[i - 1], move, allowed[i - 1])}
    if kind == "permission":
        expected, actual = expression(prop["expect"], pre), allowed[i - 1]
        if expected and prop.get("criterion") in ("ownership", "precondition"):
            return
        fields = variables(prop.get("when", True)) | variables(prop["expect"])
        env = pre
    elif kind == "transition" and allowed[i - 1]:
        expected, actual = True, expression(prop["expect"], post)
        fields = variables(prop["expect"])
        env = post
    else:
        return
    if not same(expected, actual):
        obs.update({("field." + f if f in obs else f): env[f] for f in fields})
        return expected, actual, obs


def check_source(model, site):
    node = model
    if site["side"] != "candidate":
        raise ValueError("unexpected evidence side")
    for key in site["path"]:
        node = node[key]
    return "/" + "/".join(
        str(k).replace("~", "~0").replace("/", "~1") for k in site["path"]
    )


def check_claim(c, normal, w, key, primary, revision):
    actor, word, p = w["actor"], w["moves"], w["condition"]
    kind = p["kind"]
    if (
        not w["source"]
        or not p
        or not same(w["property_id"], p["id"])
        or w["source"] != p["source"]
    ):
        raise ValueError("missing assumption")
    if w["kind"] != (p.get("criterion") or kind) or actor not in c.model["actors"]:
        raise ValueError("inconsistent actor or observation kind")
    if w["certainty"] == "POTENTIAL_RISK" and (
        w["basis"] != "inferred" or p["basis"] != "inferred"
    ):
        raise ValueError("inconsistent inferred observation")
    if w["certainty"] == "CONFIRMED":
        declared = any(
            prop["id"] == p["id"] and prop["kind"] == kind
            for prop in c.model.get("obligations", [])
        )
        if kind == "invariant":
            declared |= any(
                same(expr, p["expect"]) and p["id"] == f"invariant_{i}"
                for i, expr in enumerate(c.model.get("invariants", []))
            )
        if w["basis"] != "explicit" or not declared:
            raise ValueError("no declared obligation")
    if kind not in (
        "permission",
        "transition",
        "deadlock",
        "closed_cycle",
        "invariant",
    ):
        raise ValueError("unsupported witness")
    if len(word) > BOUNDS["depth"] or not frames_match(
        c, word, w["trace"], w["initial"]
    ):
        raise ValueError("invalid trace")
    states, allowed = c.replay(word)
    n = len(word)
    if kind == "closed_cycle":
        from graph_e1 import cycle_claim

        if actor != min(c.model["actors"]) or not cycle_claim(
            c, states, allowed, w, terminal, revision
        ):
            raise ValueError("invalid closed component")
        # synthetic-v1 registers transition and deadlock targets only.
        return {
            "replayed": True,
            "target": False,
            "sources": [check_source(c.model, site) for site in w["causes"]],
        }
    stages = [
        (i, scalar_condition(c, w, p, states, allowed, word[i - 1] if i else None, i))
        for i in range(n + 1)
    ]
    current = stages[-1][1]
    if current is None or not same(
        list(current), [w["expected"], w["actual"], w["observed"]]
    ):
        raise ValueError("observation disagrees with replay")
    first = next(
        i
        for i, obs in stages
        if obs is not None
        and (
            kind != "permission"
            or same(word[i - 1], word[-1])
            and same(obs[1], current[1])
        )
    )
    if not same(w.get("first_violation_step"), first) or first != n:
        raise ValueError("inconsistent first-violation time")
    if w.get("certificate") is not None or w.get("loop_start") is not None:
        raise ValueError("unexpected graph claim")
    if kind == "deadlock" and actor != min(c.model["actors"]):
        raise ValueError("deadlock representative actor")
    for site in w["locations"]:
        check_source(c.model, site)
    sources = sorted({check_source(c.model, site) for site in w["causes"]})
    matched = False
    if key["label"] == "positive":
        clean, legal = normal.replay(word)
        # The registered observation must change on this same edge/actor and the
        # independently projected inference must cease under the paired normal rule.
        if primary["kind"] == "deadlock" and kind == "deadlock":
            matched = all(legal) and (
                terminal(normal, clean[-1])
                or any(normal.step(clean[-1], m)[1] for m in normal.grounded())
            )
        elif (
            primary["kind"] == "transition"
            and kind == "transition"
            and n
            and word[-1]["action"] == primary["action"]
            and all(legal)
        ):
            m = word[-1]
            abnormal = outcome(primary, states[-2][actor], states[-1][actor], m)
            restored = outcome(primary, clean[-2][actor], clean[-1][actor], m)
            predicted = scalar_condition(normal, w, p, clean, legal, m, n)

            # A warning about a different field changed by the same action does
            # not earn the labeled post-state observation.
            def post_fields(expr):
                return {
                    f.removeprefix("post_")
                    for f in variables(expr)
                    if not f.startswith("pre_")
                }

            predicted_fields = (
                {w["observed"]["field"]}
                if "peer_action" in w["observed"]
                else post_fields(p["expect"])
            )
            shared = post_fields(primary["expect"]) & predicted_fields
            connected = any(
                not same(states[-1][actor][f], clean[-1][actor][f])
                for f in shared
                if f in states[-1][actor]
            )
            matched = (
                abnormal == "violated"
                and restored == "holds"
                and predicted is None
                and connected
            )
    return {"replayed": True, "target": matched, "sources": sources}


def grade_row(row, c, normal, key, primary):
    p = row["product"]
    result = {
        "case_id": row["case_id"],
        "arm": row["arm"],
        "positive": key["label"] == "positive",
        "family": key["family_id"],
        "claims": [],
        "raw_counts": {},
        "wall_ms": row["process_wall_ms"],
        **{
            name: p.get(name)
            for name in (
                "status",
                "reason",
                "search_extent",
                "elapsed_ms",
                "rss_bytes",
                "states",
                "transitions",
            )
        },
        "available": isinstance(p.get("findings"), list)
        and p.get("search_extent") not in ("invalid_input", "evaluation_error"),
        "cause": False,
        "warned_on_registered_exception": False,
        "symmetry_status": (p.get("symmetry") or {}).get("reason"),
        "symmetry_candidates": len((p.get("symmetry") or {}).get("candidates", [])),
        "cause_extra": [],
        "cause_missing": [],
    }
    if not result["available"]:
        return result
    if not same(p.get("bounds"), BOUNDS) and not all(
        p.get("bounds", {}).get(k) == v for k, v in BOUNDS.items()
    ):
        raise ValueError("Worker used unregistered bounds")
    if len(p["candidate_hash"]) != 64 or any(
        ch not in "0123456789abcdef" for ch in p["candidate_hash"]
    ):
        raise ValueError("Malformed product revision fingerprint")
    counts = Counter()
    seen = set()
    for w in p["findings"]:
        certainty = w.get("certainty")
        counts[certainty] += 1
        if certainty not in ("CONFIRMED", "POTENTIAL_RISK"):
            continue
        # Distinguish two warnings supported by different evidence or causes.
        ident = canonical(
            [
                certainty,
                w.get("condition"),
                w.get("source"),
                w.get("property_id"),
                w.get("actor"),
                sorted([canonical(loc).decode() for loc in w.get("causes", [])]),
                w.get("moves"),
                w.get("first_violation_step"),
                w.get("observed"),
                w.get("expected"),
                w.get("actual"),
                w.get("trace"),
                w.get("certificate"),
            ]
        )
        if ident in seen:
            continue
        seen.add(ident)
        try:
            claim = check_claim(c, normal, w, key, primary, p["candidate_hash"])
        except (
            ValueError,
            TypeError,
            IndexError,
            KeyError,
            StopIteration,
            OverflowError,
            SyntaxError,
        ):
            claim = {"replayed": False, "target": False, "sources": []}
        if claim["replayed"] and w["moves"] and (exception := key.get("exception")):
            word = w["moves"]
            approved = exception["scenario"]["moves"]
            states, _ = c.replay(word)
            protected, _ = c.replay(approved)
            if w["condition"]["kind"] == "deadlock":
                coincide = same(states[-1], protected[-1])
            else:
                coincide = same(states[-2:], protected[-2:]) and same(
                    word[-1], approved[-1]
                )
            result["warned_on_registered_exception"] |= coincide
        result["claims"].append({"certainty": certainty, **claim})
    result["raw_counts"] = dict(counts)
    matched = [
        x
        for x in result["claims"]
        if x["target"] and x["certainty"] == "POTENTIAL_RISK"
    ]
    if matched:
        sources = {s for claim in matched for s in claim["sources"]}
        gold = min(
            (set(s) for s in key["accepted_cause_sets"]), key=lambda s: len(s ^ sources)
        )
        result["cause"] = sources == gold
        result["cause_extra"] = sorted(sources - gold)
        result["cause_missing"] = sorted(gold - sources)
    return result


def hits(row, certainty):
    return any(c["target"] and c["certainty"] == certainty for c in row["claims"])


def summarize(rows):
    total = len(rows)
    pos = sum(r["positive"] for r in rows)
    neg = total - pos
    scored = [r for r in rows if r["available"]]
    hit = sum(hits(r, "POTENTIAL_RISK") for r in rows)
    warned = sum(
        not r["positive"]
        and any(c["certainty"] == "POTENTIAL_RISK" for c in r["claims"])
        for r in rows
    )
    risks = [c for r in rows for c in r["claims"] if c["certainty"] == "POTENTIAL_RISK"]
    confirmed = [c for r in rows for c in r["claims"] if c["certainty"] == "CONFIRMED"]
    exact = sum(r["cause"] for r in rows)
    warnings = [
        sum(c["certainty"] == "POTENTIAL_RISK" for c in r["claims"]) for r in scored
    ]
    return {
        "models": total,
        "positive": pos,
        "negative": neg,
        "available": len(scored),
        "target_recall": ratio(hit, pos),
        "warning_precision": ratio(sum(c["target"] for c in risks), len(risks)),
        "normal_warned_lower": ratio(warned, neg),
        "normal_warned_upper": ratio(
            warned + sum(not r["positive"] and not r["available"] for r in rows), neg
        ),
        "warnings_per_model_lower": ratio(len(risks), total),
        "observed_warning_distribution": stats(warnings),
        "raw_counts": dict(sum((Counter(r["raw_counts"]) for r in rows), Counter())),
        "confirmed_warnings": len(confirmed),
        "risk_warnings": len(risks),
        "contract_suggestions": 0,
        "risk_replay": ratio(sum(c["replayed"] for c in risks), len(risks)),
        "confirmed_replay": ratio(
            sum(c["replayed"] for c in confirmed), len(confirmed)
        ),
        "exact_cause_all": ratio(exact, pos),
        "exact_cause_detected": ratio(exact, hit),
        "extra_sources": sum(len(r["cause_extra"]) for r in rows),
        "missing_sources_on_hit": sum(len(r["cause_missing"]) for r in rows),
        "statuses": dict(Counter(r["status"] for r in rows)),
        "reasons": dict(Counter(r["reason"] for r in rows)),
        "search_extents": dict(Counter(r["search_extent"] for r in rows)),
        "process_wall_ms": stats([r["wall_ms"] for r in rows]),
        "worker_ms": stats([r["elapsed_ms"] for r in scored]),
        "wall_ms_sum": sum(r["wall_ms"] for r in rows),
        "rss_mib": stats([r["rss_bytes"] / 2**20 for r in scored]),
        "registered_exceptions_with_replayed_warning": ratio(
            sum(r["warned_on_registered_exception"] for r in rows), total
        ),
        "candidate_count": sum(r["symmetry_candidates"] for r in rows),
        "exercised_exception_discrimination": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    setup(repo)
    exp = repo / EXPERIMENT
    corpus = exp / "experiments/synthetic-v1"
    verify_manifest(exp, exp / "metrics/protocol-v1.sha256")
    verify_manifest(corpus, corpus / "manifest.sha256")
    proof = json.loads((args.out / "freeze.json").read_bytes())
    for base, group in (
        (Path(__file__).resolve().parent, "scoring_files"),
        (repo, "oracle_files"),
    ):
        if any(
            sha((base / name).read_bytes()) != digest
            for name, digest in proof[group].items()
        ):
            raise ValueError("Scoring code changed after freeze")
    raw = (args.out / "raw.json.gz").read_bytes()
    if sha(raw) != proof["raw_sha256"]:
        raise ValueError("Raw output changed after freeze")
    cases = {
        c["case_id"]: c
        for c in json.loads((corpus / "splits.json").read_bytes())["cases"]
        if proof["split"] in ("all", c["split"])
    }
    outputs = json.loads(gzip.decompress(raw))
    expected = {(k, arm) for k in cases for arm in ARMS}
    if (
        len(outputs) != len(expected)
        or {(r["case_id"], r["arm"]) for r in outputs} != expected
    ):
        raise ValueError("Incomplete or duplicated arm coverage")
    for ident in cases:
        if proof["source_digests"][ident] != cases[ident]["sha256"]["input"]:
            raise ValueError("Input mapping changed")
        revisions = {
            r["product"]["candidate_hash"]
            for r in outputs
            if r["case_id"] == ident and r["product"].get("candidate_hash")
        }
        if len(revisions) > 1:
            raise ValueError("Product revision fingerprint differs across arms")
    values = {
        k: [
            json.loads((corpus / case[name]).read_bytes())
            for name in ("input", "key", "contract")
        ]
        for k, case in cases.items()
    }
    normals = {
        key["family_id"]: interpreter(model)
        for model, key, _ in values.values()
        if key["label"] == "negative"
    }
    rows = []
    for output in outputs:
        model, key, contract = values[output["case_id"]]
        primary = next(
            p for p in contract["properties"] if p["id"] == key["primary_contract_id"]
        )
        rows.append(
            grade_row(
                output, interpreter(model), normals[key["family_id"]], key, primary
            )
        )
    summary = {}
    for split in sorted({c["split"] for c in cases.values()}):
        results = [r for r in rows if cases[r["case_id"]]["split"] == split]
        arms = {arm: [r for r in results if r["arm"] == arm] for arm in ARMS}
        report = {arm: summarize(group) for arm, group in arms.items()}
        confirmed = {r["case_id"] for r in results if hits(r, "CONFIRMED")}

        risks = {
            arm: {r["case_id"] for r in arm_rows if hits(r, "POTENTIAL_RISK")}
            for arm, arm_rows in arms.items()
        }

        report["novel_vs_confirmed"] = (
            len(risks["on"] - confirmed)
            if all(r["available"] for r in results)
            else None
        )
        report["new_only_with_inference"] = (
            len(risks["on"] - confirmed - risks["off"] - risks["baseline"])
            if all(r["available"] for r in results)
            else None
        )
        summary[split] = report
    by_family = {
        family: {
            arm: summarize(
                [r for r in rows if r["family"] == family and r["arm"] == arm]
            )
            for arm in ARMS
        }
        for family in sorted({r["family"] for r in rows})
    }
    details = gzip.compress(canonical({"rows": rows, "families": by_family}), mtime=0)
    result = {
        "raw_sha256": sha(raw),
        "scorer_sha256": sha(Path(__file__).read_bytes()),
        "grades_sha256": sha(details),
        "key_group_sha256": json.loads((corpus / "digests.json").read_bytes())[
            "groups"
        ]["keys"]["sha256"],
        "splits": summary,
    }
    for name, data in (
        ("grades.json.gz", details),
        ("summary.json", json.dumps(result, indent=2, sort_keys=True).encode() + b"\n"),
    ):
        with (args.out / name).open("xb") as fh:
            fh.write(data)
    print(
        json.dumps(
            {"scored_rows": len(rows), "summary": str(args.out / "summary.json")}
        )
    )


if __name__ == "__main__":
    main()

"""Grade each frozen anonymous event output, then compare independent repeated grades."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

from independent import (
    BASE,
    Graph,
    expression,
    key,
    load,
    opportunities,
    read_contract,
    read_model,
    same,
    views,
)
from witness import check_claim, property_map, span_map


def fingerprint(blob):
    return hashlib.sha256(blob).hexdigest()


def resource_support(graph, rel, warning):
    ref = graph.ref
    weights = rel["weights"]
    support = set()
    for name, word in rel["support_paths"].items():
        states, ok = ref.replay(word)
        if not word or word[-1]["action"] != name or not all(ok):
            return False
        delta = {
            k: states[-1][ref.default][k] - states[-2][ref.default][k] for k in weights
        }
        if not any(delta.values()) or sum(weights[k] * v for k, v in delta.items()):
            return False
        if name in rel["anchor_actions"]:
            support.add(name)
    states, ok = ref.replay(warning["witness"]["moves"])
    if len(states) < 2 or not all(ok):
        return False
    before = {k: states[-2][ref.default][k] for k in weights}
    after = {k: states[-1][ref.default][k] for k in weights}
    delta = sum(weights[k] * (after[k] - v) for k, v in before.items())
    return bool(
        len(support) >= 2
        and same(before, warning["before"])
        and same(after, warning["after"])
        and delta
        and same(delta, warning["difference"])
    )


def risk_action(ctx, report, r):
    graph, clean = ctx["candidate"], ctx["clean"]
    action = r["action"]
    playable = set().union(*(set(row) for row in graph.edges.values()))
    clean_playable = set().union(*(set(row) for row in clean.edges.values()))
    family = set(r["family"])
    valid = (
        report.get("graph_complete")
        and action not in playable
        and family - playable == {action}
        and set(r["playable_siblings"]) == family & playable
        and len(family) > 1
    )
    for name, (node, offset) in r["playable_siblings"].items():
        n = report["nodes"][node]
        label, dst = n["edges"][offset]
        m = report["moves"][label]
        # Independently replay the product's reported BFS parent path to the named edge.
        word = []
        while node:
            parent, index = report["nodes"][node]["parent"]
            if parent >= node or parent < 0:
                return {
                    "lane": "graph",
                    "kind": "unplayable_action",
                    "property": action,
                    "matched": False,
                    "replayed": False,
                    "explanation": None,
                }
            word.append(report["moves"][index])
            node = parent
        states, allowed = graph.ref.replay([*reversed(word), m])
        obs = {
            a: {k: v[k] for k in ("state", "reward", "contribution")}
            for a, v in views(graph.ref, states[-1]).items()
        }
        valid &= (
            all(allowed)
            and m["action"] == name
            and same(report["nodes"][dst]["views"], obs)
        )
    target = ctx["case"]["target"] or {}
    is_target = (
        target.get("action") == action
        and target.get("kind") == "permission"
        and target.get("criterion") != "precondition"
    )
    if target.get("kind") == "unreachable" and action in clean_playable:
        # A missing action identifies this goal only if every clean path to the goal
        # requires that action, and the independent candidate closure excludes the goal.
        todo = [clean.initial]
        seen = {clean.initial}
        while todo:
            k = todo.pop()
            for a, n in clean.edges[k].items():
                if a != action and n not in seen:
                    seen.add(n)
                    todo.append(n)
        is_target = (
            not any(
                expression(target["expect"], clean.positions[k][clean.ref.default])
                for k in seen
            )
            and graph.graph_breach(target)
            and not clean.graph_breach(target)
        )
    return {
        "lane": "graph",
        "kind": "unplayable_action",
        "property": action,
        "replayed": bool(valid),
        "matched": bool(valid and is_target and action in clean_playable),
        "explanation": None,
    }


def claims(ctx, row):
    confirmed, risks = {}, {}

    def take(w, lane, extra=True):
        certainty = w["certainty"]
        if (
            certainty not in {"CONFIRMED", "POTENTIAL_RISK"}
            or certainty == "CONFIRMED"
            and lane != "e0"
        ):
            return
        dedup = key([w["property_id"], w["locations"], w["moves"]])
        store = confirmed if certainty == "CONFIRMED" else risks
        if dedup in store:
            return
        result = check_claim(ctx, w, lane)
        if not extra:
            result.update(replayed=False, matched=False)
        store[dedup] = result

    for w in row["e0"].get("findings", []):
        take(w, "e0")
    supplement = row["e1"]
    for w in supplement.get("symmetry", {}).get("findings", []):
        take(w, "symmetry")
    resource = supplement.get("resource", {})
    for r in resource.get("warnings", []):
        take(
            r["witness"],
            "resource",
            resource_support(ctx["candidate"], resource["relations"][r["relation"]], r),
        )
    for w in (supplement.get("review", {}).get("risk_check") or {}).get("findings", []):
        take(w, "review")
    graph = supplement.get("graph", {})
    for risk in graph.get("risks", []):
        if risk["certainty"] == "POTENTIAL_RISK":
            risks[key(["graph", risk["action"]])] = risk_action(ctx, graph, risk)
    return list(confirmed.values()), list(risks.values())


def coverage(graph, contract, packet):
    dynamic = (packet.get("contract_coverage") or {}).get("dynamic", {})
    result = []
    for p in contract:
        row = dynamic.get(p["id"], {})
        apps = opportunities(graph, p)
        defined = row.get("status") in {"violated", "vacuous", "exercised"}
        predicted = row["status"] == "vacuous" if defined else None
        result.append(
            {
                "id": p["id"],
                "kind": p["kind"],
                "applied": row.get("checks", 0) > 0,
                "applications": row.get("applications"),
                "checks": row.get("checks"),
                "expected_opportunities": apps,
                "status": row.get("status"),
                "expected_vacuous": apps == 0,
                "predicted_vacuous": predicted,
                "vacuity_correct": predicted is not None and predicted == (apps == 0),
            }
        )
    return result


def grade_case(case, graph, clean, cert, mode, row):
    ident = case["id"]
    contract = read_contract(ident)
    source = (BASE / "inputs/models" / (ident + ".json")).read_text()
    ctx = {
        "case": case,
        "revision": load(BASE / "inputs/revisions.json")[ident],
        "candidate": graph,
        "clean": clean,
        "contract": contract,
        "properties": property_map(graph, contract, mode),
        "spans": span_map(source),
    }
    e0 = row["e0"]
    required_bounds = {
        "depth": 24,
        "states": 12000,
        "seconds": 3.0,
        "transitions": 1000000,
    }
    request = {"mode": {"A": "rules", "B": "intent"}[mode], "bounds": required_bounds}
    if mode == "B":
        request["properties"] = contract
    assert row["input_sha256"] == fingerprint(
        key({"candidate": source, "request": request}).encode()
    )
    if e0.get("candidate_hash"):
        assert e0["candidate_hash"] == ctx["revision"]
    confirmed, risks = claims(ctx, row)
    detected = any(w["matched"] for w in confirmed)
    expected = {tuple(p) for p in case["causes"]}
    submitted = {tuple(p) for w in confirmed if w["matched"] for p in w["causes"]}
    aux = []
    base = e0.get("findings", [])
    paired = row["cause"].get("recomputed_findings", [])
    for rec in row["cause"].get("analyses", []):
        i = rec["index"]
        linked = i < len(base) and i < len(paired) and same(base[i], paired[i])
        analysis = rec["analysis"]
        sets = [
            {tuple(l["path"]) for l in group if l["side"] == "candidate"}
            for group in analysis["minimal_sets"]
        ]
        related = linked and any(
            c["matched"]
            and c["property"] == base[i]["property_id"]
            and c["actions"] == [m["action"] for m in base[i]["moves"]]
            for c in confirmed
        )
        aux.append(
            {
                "index": i,
                "linked": linked,
                "matched_target": related,
                "complete": analysis["complete"],
                "sets": len(sets),
                "exact": bool(related and analysis["complete"] and expected in sets),
            }
        )
    model = graph.ref.model
    duties = [*contract, *model.get("obligations", [])] if mode == "B" else []
    cov = coverage(graph, duties, e0)
    t = case["target"]
    witness_length = (
        None if not t or t["kind"] == "unreachable" else len(cert["shortest_witness"])
    )
    return {
        **{
            k: case[k]
            for k in (
                "id",
                "domain",
                "family",
                "split",
                "positive",
                "difficulty",
                "defect_type",
                "tags",
                "a_eligible",
            )
        },
        "mode": mode,
        "detected": detected,
        "cause": bool(detected and submitted == expected),
        "auxiliary_inventory": {
            "e0_certainty": dict(Counter(w["certainty"] for w in base)),
            "symmetry_certainty": dict(
                Counter(
                    w["certainty"]
                    for w in row["e1"].get("symmetry", {}).get("findings", [])
                )
            ),
            "resource_warnings": len(row["e1"].get("resource", {}).get("warnings", [])),
            "review_certainty": dict(
                Counter(
                    w["certainty"]
                    for w in (row["e1"].get("review", {}).get("risk_check") or {}).get(
                        "findings", []
                    )
                )
            ),
            "review_notes": dict(
                Counter(n["kind"] for n in row["e1"].get("review", {}).get("notes", []))
            ),
            "review_suggestions": len(
                row["e1"].get("review", {}).get("suggestions", [])
            ),
            "graph_risk_count": len(row["e1"].get("graph", {}).get("risks", [])),
            "graph_deadlock_nodes": len(
                row["e1"].get("graph", {}).get("deadlocks", [])
            ),
            "graph_closed_components": len(
                row["e1"].get("graph", {}).get("closed_nonterminal_components", [])
            ),
        },
        "cause_analysis": aux,
        "claims": confirmed,
        "risks": risks,
        "risk_detected": any(w["matched"] for w in risks),
        "coverage": cov,
        "contract_coverage": {
            k: v
            for k, v in (e0.get("contract_coverage") or {}).items()
            if k
            in {
                "verified_actions",
                "verified_variables",
                "unverified_actions",
                "unverified_variables",
            }
        },
        "complexity": {
            "variables": len(model["state"]),
            "ledger_fields": 1 + len(model["contribution"]),
            "actions": len(model["actions"]),
            "reachable_states": len(graph.positions),
            "witness_length": witness_length,
            "registered_witness_length": len(case["witness"]) if t else None,
            "obligations": len(contract) if mode == "B" else 0,
            "model_invariants": len(model.get("invariants", [])),
            "model_obligations": len(model.get("obligations", [])),
        },
        "status": e0.get("status"),
        "search_extent": e0.get("search_extent"),
        "reason": e0.get("reason"),
        "elapsed_ms": e0.get("elapsed_ms"),
        "rss_bytes": e0.get("rss_bytes"),
        "wall_ms": row["cost"]["e0_wall_ms"],
    }


def read_frozen(raw):
    data = (raw / "predictions.json.gz").read_bytes()
    receipt = load(raw / "freeze.json")
    assert (
        receipt["collected"] == 150
        and fingerprint(data) == receipt["predictions_sha256"]
    )
    rows = json.loads(gzip.decompress(data))
    assert receipt["input_sha256"] == {k: r["input_sha256"] for k, r in rows.items()}
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = read_frozen(args.raw)
    cases = load(BASE / "oracle/cases.json")
    cert = {r["id"]: r for r in load(BASE / "grades/preflight.json")}
    assert len(cert) == len(cases) == 75 and all(r["passed"] for r in cert.values())
    assert set(raw) == {c["id"] + "/" + m for c in cases for m in ("A", "B")}
    graphs = {c["id"]: Graph(read_model(c["id"])) for c in cases}
    rows = [
        grade_case(
            c,
            graphs[c["id"]],
            graphs[c["clean_id"]],
            cert[c["id"]],
            m,
            raw[c["id"] + "/" + m],
        )
        for c in sorted(cases, key=lambda x: x["id"])
        for m in ("A", "B")
    ]
    with args.output.open("xb") as f:
        f.write(gzip.compress(key(rows).encode(), mtime=0))
    print(
        "Graded",
        len(rows),
        "mode inputs; sha256",
        fingerprint(args.output.read_bytes()),
    )


if __name__ == "__main__":
    main()

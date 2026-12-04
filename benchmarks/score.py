"""Grade frozen detector output offline, at the level of a cause and its witness."""

import ast
import json
import math
import statistics
from collections import Counter, deque
from pathlib import Path

import yaml
from oracle import Reference, expression, move

ROOT = Path(__file__).resolve().parent


def flat(snapshots):
    return [
        {
            a: {**s["state"], **s["contribution"], "reward": s["reward"]}
            for a, s in frame.items()
        }
        for frame in snapshots
    ]


def witness_matches(case, report, target, clean, states, allowed):
    if case["role"] != "mutant" or not all(allowed):
        return False
    moves = report["moves"]
    env = target.assertions(moves)
    normal_env = clean.assertions(moves)
    if not expression(case["check"], env) or expression(case["check"], normal_env):
        return False
    kind = report["kind"]
    if kind == "invariant":
        actor, _, index = report["rule"].split(".")
        predicate = target.model["invariants"][int(index)]
        if expression(predicate, states[-1][actor]):
            return False
        base_states, _ = clean.replay(moves)
        if not expression(predicate, base_states[-1][actor]):
            return False
        # Require an observed source-level consequence, not just a co-occurring
        # broken invariant on an unrelated field. For action-only expectations,
        # compare the reference decision on the exact word.
        refs = {
            n.id
            for n in ast.walk(ast.parse(str(predicate), mode="eval"))
            if isinstance(n, ast.Name)
        }
        if not any(
            states[-1][actor].get(k) != base_states[-1][actor].get(k) for k in refs
        ):
            return False
    elif kind == "deadlock":
        if not env["deadlock"] or normal_env["deadlock"]:
            return False
    elif kind == "closed_cycle":
        start = report["loop_start"]
        if start is None or not 0 <= start < len(moves) or states[start] != states[-1]:
            return False
        for position, following in zip(
            states[start:-1], states[start + 1 :], strict=True
        ):
            if any(
                ok and pos != following
                for m in target.grounded()
                for pos, ok in [target.step(position, m)]
            ):
                return False
        if not env["cycle"] or normal_env["cycle"]:
            return False
    elif kind == "reward_gap":
        normal, decisions = target.replay(report["normal"])
        actor = report.get("actor", target.default)
        if (
            not all(decisions)
            or states[-1][actor]["reward"] - normal[-1][actor]["reward"]
            != report["gap"]
        ):
            return False
    else:
        return False
    # Localize to an edited action that actually diverges at its execution, or
    # a changed global contract/initial position independently observable here.
    base_states, base_allowed = clean.replay(moves)
    edits = [p.split(".") for p, _ in case["edits"]]
    for path in edits:
        if path[0] == "state" and path[-1] == "initial" and states[0] != base_states[0]:
            return True
        if path[0] == "terminal" and (
            env["terminal"] != normal_env["terminal"] or base_allowed != allowed
        ):
            return True
        if path[0] == "actions":
            for i, movement in enumerate(moves):
                if (
                    move(movement, target.default)["action"] == path[1]
                    and states[i] == base_states[i]
                    and (
                        states[i + 1] != base_states[i + 1]
                        or allowed[i] != base_allowed[i]
                    )
                ):
                    return True
            # A disabled outgoing move can be the cause of a reachable sink;
            # it does not appear in the accepted prefix.
            if kind == "deadlock" and any(
                m["action"] == path[1]
                and clean.step(base_states[-1], m)[1]
                and not target.step(states[-1], m)[1]
                for m in clean.grounded()
            ):
                return True
    return False


def assess_candidate(clean, mutated, candidate, depth=8, limit=12000):
    """Compare old and new observable transitions with the clean reference.

    Follow all clean and candidate legal prefixes. A new regression needs a
    concrete step where the original agreed with the reference but the candidate
    differs. Exhausting the comparison budget never certifies a repair.
    """
    root = clean.initial, mutated.initial, candidate.initial
    queue = deque([(root, 0)])
    seen = {json.dumps(root, sort_keys=True)}
    equivalent, collateral = root[0] == root[2], False
    moves = list(clean.grounded())
    for m in candidate.grounded():
        if m not in moves:
            moves.append(m)
    while queue:
        (c, o, n), level = queue.popleft()
        if level == depth:
            continue
        for m in moves:
            a, old, new = clean.step(c, m), mutated.step(o, m), candidate.step(n, m)
            equivalent &= a == new
            collateral |= a == old and a != new
            if not (a[1] or new[1]):
                continue
            triple = (a[0], old[0], new[0])
            key = json.dumps(triple, sort_keys=True)
            if key not in seen:
                if len(seen) >= limit:
                    return False, collateral, False
                seen.add(key)
                queue.append((triple, level + 1))
    return equivalent, collateral, True


def grade(case, raw):
    source = (ROOT / "mutations" / (case["id"] + ".yaml")).read_text()
    target = Reference(yaml.safe_load(source))
    clean = Reference(
        yaml.safe_load((ROOT / "games" / case["game"] / "model.yaml").read_text())
    )
    claims = []
    for report in raw.get("reports", []):
        states, allowed = target.replay(report["moves"])
        reproduced = (
            states == flat(report["states"])
            and allowed == report["allowed"]
            and all(allowed)
        )
        correct = reproduced and witness_matches(
            case, report, target, clean, states, allowed
        )
        locations = report.get("locations", [])
        identified = (
            correct
            and report.get("category") == case.get("category")
            and any(
                p == loc or p.startswith(loc + ".") or loc.startswith(p + ".")
                for p, _ in case["edits"]
                for loc in locations
            )
        )
        claims.append(
            {
                "identified": identified,
                "rule": report["rule"],
                "kind": report["kind"],
                "matched": correct,
                "replayed": reproduced,
            }
        )
    repairs = []
    for c in raw.get("candidates", []):
        equivalent, collateral, checked = assess_candidate(
            clean, target, Reference(yaml.safe_load(c["source"]))
        )
        repairs.append(
            {
                "eligible": c["eligible"],
                "equivalent": equivalent,
                "collateral": collateral,
                "complete": checked,
            }
        )
    complete = raw["status"] == "COMPLETE"
    return {
        "id": case["id"],
        "game": case["game"],
        "split": case["split"],
        "role": case["role"],
        "category": case.get("category"),
        "level": case.get("level"),
        "status": raw["status"],
        "claims": claims,
        "detected": complete and any(c["matched"] for c in claims),
        "identified": complete and any(c["identified"] for c in claims),
        "repaired": complete
        and any(c["eligible"] and c["complete"] and c["equivalent"] for c in repairs),
        "collateral": sum(c["collateral"] for c in repairs),
        "repairs": repairs,
        "visited": raw.get("visited", 0),
        "elapsed_ms": raw.get("elapsed_ms"),
        "peak_rss_bytes": raw.get("peak_rss_bytes"),
        "candidates": len(raw.get("candidates", [])),
        "repair_status": raw.get("repair_status"),
        "repair_reason": raw.get("repair_reason"),
    }


def fraction(n, d):
    return {"n": n, "d": d, "rate": round(n / d, 5) if d else None}


def summarize(rows):
    negatives = [r for r in rows if r["role"] == "control"]
    positive = [r for r in rows if r["role"] == "mutant"]
    tp = sum(r["detected"] for r in positive)
    # Report-level precision; correlated claims are not silently dropped.
    claims = [c for r in rows for c in r["claims"]]
    matched = sum(
        c["matched"] for r in rows if r["status"] == "COMPLETE" for c in r["claims"]
    )
    wrong_cases = sum(bool(r["claims"]) and not r["detected"] for r in rows)
    alarms = tp + wrong_cases
    p, r = tp / alarms if alarms else 0, tp / len(positive) if positive else 0
    result = {
        "cases": len(rows),
        "defects": len(positive),
        "controls": len(negatives),
        "precision": fraction(tp, alarms),
        "claim_precision": fraction(matched, len(claims)),
        "type_and_source_recall": fraction(
            sum(r.get("identified", False) for r in positive), len(positive)
        ),
        "fully_identified_precision": fraction(
            sum(r.get("identified", False) for r in positive), alarms
        ),
        "recall": fraction(tp, len(positive)),
        "f1": round(2 * p * r / (p + r), 5) if p + r else 0,
        "false_positive_rate": fraction(
            sum(bool(r["claims"]) for r in negatives), len(negatives)
        ),
        "status": dict(Counter(r["status"] for r in rows)),
        "counterexample_generation": fraction(tp, len(positive)),
        "counterexample_replay": fraction(
            sum(c["replayed"] for c in claims), len(claims)
        ),
        "repair_success": fraction(
            sum(r.get("repaired", False) for r in positive), len(positive)
        ),
        "new_defects_after_repair": fraction(
            sum(r.get("collateral", 0) for r in positive),
            sum(r["candidates"] for r in positive),
        ),
        "repair_reasons": dict(
            Counter(
                r["repair_reason"] or r["repair_status"] or "unknown" for r in positive
            )
        ),
        "visited_states": sum(r["visited"] for r in rows),
        "max_rss_bytes": max((r["peak_rss_bytes"] or 0 for r in rows), default=0),
    }
    for key in ("category", "level", "game", "split"):
        result["by_" + key] = {
            str(k): fraction(
                sum(x["detected"] for x in positive if x[key] == k),
                sum(x[key] == k for x in positive),
            )
            for k in sorted({x[key] for x in positive})
        }
    times = sorted(r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None)
    result["analysis_ms"] = (
        {
            "measured": len(times),
            "mean": round(statistics.mean(times), 3),
            "median": statistics.median(times),
            "p95": times[math.ceil(0.95 * len(times)) - 1],
        }
        if times
        else {}
    )
    return result

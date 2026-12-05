"""Grade exported JSON against independent finite tables, without importing RuleBreak."""

import argparse
import gzip
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from panel import cases


def reachable(edges, start):
    seen = {start}
    while True:
        more = {dest for src in seen for dest in edges[src].values()} - seen
        if not more:
            return seen
        seen |= more


def grade(c, report):
    counts = Counter()
    failures = []

    def check(group, condition, detail):
        counts[group + "_total"] += 1
        counts[group + "_right"] += bool(condition)
        if not condition:
            failures.append([group, detail])

    truth = c["edges"]
    depths = {0: 0}
    for depth in range(c["depth"]):
        for pos in list(depths):
            for nxt in truth[pos].values():
                depths.setdefault(nxt, depth + 1)
    expanded = {p for p, d in depths.items() if d < c["depth"]}
    observed = {p: truth[p] if p in expanded else {} for p in depths}
    complete = len(expanded) == len(depths)

    def key(node):
        view = node["views"]["seat"]
        return view["state"]["p"] + (
            view["contribution"]["stamp"] if c["key"] == "p+stamp" else 0
        )

    nodes = report["nodes"]
    keys = [key(n) for n in nodes]
    actions = [m["action"] for m in report["moves"]]
    check(
        "evidence",
        len(set(keys)) == len(keys) and set(keys) == depths.keys() and keys[0] == 0,
        "worlds",
    )
    check("extent", report["graph_complete"] == complete, "global completeness")
    labels = {}
    for i, (p, node) in enumerate(zip(keys, nodes)):
        labels[p] = {actions[a]: keys[t] for a, t in node["edges"]}
        view = node["views"]["seat"]
        actual_p = (
            3 if c["key"] == "p+stamp" and p == 4 else 0 if c["key"] == "p+stamp" else p
        )
        check(
            "evidence",
            view["state"] == {"locked": False, "p": actual_p}
            and view["reward"] == 0
            and view["contribution"] == {"stamp": int(c["key"] == "p+stamp" and p != 0)}
            and node["monitor"] == [],
            ["snapshot", p],
        )
        check(
            "evidence",
            node["expanded"] == (p in expanded)
            and labels[p] == observed[p]
            and len(labels[p]) == len(node["edges"]),
            ["moves", p],
        )
        check("evidence", node["terminal"] == (p in c["ends"]), ["terminal", p])
        if i:
            par, move = node["parent"]
            check(
                "evidence",
                par < i
                and truth[keys[par]].get(actions[move]) == p
                and depths[p] == depths[keys[par]] + 1,
                ["prefix", p],
            )
        else:
            check("evidence", node["parent"] is None, "initial")
        only = next(iter(observed[p])) if len(observed[p]) == 1 else None
        check("forced", only == node["only_action"], p)

    closure = {p: reachable(observed, p) for p in observed}
    ends = set(c["ends"]) & depths.keys()
    good = {p for p, reach in closure.items() if reach & ends}
    traps = {
        p
        for p, reach in closure.items()
        if not reach & (ends | (depths.keys() - expanded))
    }
    check("liveness", {keys[i] for i in report["can_finish"]} == good, "can_finish")
    check("liveness", {keys[i] for i in report["cannot_finish"]} == traps, "trap basin")
    check(
        "liveness",
        {keys[i] for i in report["undetermined_finish"]} == set(keys) - good - traps,
        "open",
    )
    groups = {
        frozenset(q for q in observed if q in closure[p] and p in closure[q])
        for p in traps
    }
    groups = {
        g
        for g in groups
        if all(observed[p] and set(observed[p].values()) <= g for p in g)
    }
    actual = {
        frozenset(keys[i] for i in g["members"])
        for g in report["closed_nonterminal_components"]
    }
    check("closure", actual == groups, "components")
    for g in report["closed_nonterminal_components"]:
        members = {keys[i] for i in g["members"]}
        check(
            "closure",
            keys[g["entry"]] in members
            and set(g["enabled_actions"]) == {a for p in members for a in truth[p]},
            "closed exits and live labels",
        )

    def fact(f, present, name, node_test=None, edge_name=None, static=False):
        status = f["status"]
        allowed = (
            {"reachable"}
            if present
            else ({"unreachable"} if complete else {"unobserved"})
        )
        if not present and static:
            allowed.add("statically_unreachable")
        check("reachability", status in allowed, name)
        if status == "reachable":
            if edge_name is not None:
                node, offset = f["edge"]
                move, dst = nodes[node]["edges"][offset]
                check(
                    "evidence",
                    actions[move] == edge_name
                    and truth[keys[node]][edge_name] == keys[dst],
                    name,
                )
            elif node_test is not None:
                check("evidence", node_test(keys[f["node"]]), name)
        elif status == "statically_unreachable":
            check("evidence", f["proof"] == "no_state_writers" and static, name)
        else:
            check(
                "evidence",
                f.get("proof") == ("exhaustive_absence" if complete else None),
                name,
            )

    fact(report["ending"], bool(ends), "ending", ends.__contains__)
    by_expr = {r["expression"]: r for r in report["targets"]}
    fact(
        by_expr[c["query"]],
        bool(ends),
        "goal",
        ends.__contains__,
        static=all(
            not any("set" in eff for eff in act["effects"])
            for act in json.loads(c["source"])["actions"]
        ),
    )
    check(
        "reachability",
        by_expr["locked"]["status"] == "statically_unreachable"
        and by_expr["locked"]["values"] == {"locked": False},
        "static",
    )
    check(
        "reachability",
        by_expr["undeclared"]["status"] == "unanalysable",
        "invalid query",
    )
    check(
        "evidence",
        set(report["actions"]) == {a["id"] for a in json.loads(c["source"])["actions"]},
        "declared actions",
    )
    check(
        "evidence",
        set(report["branches"]) == set(c["fired"]),
        "declared conditional branches",
    )
    check(
        "evidence", set(report["outcomes"]) == set(c["outcomes"]), "declared outcomes"
    )
    check(
        "liveness",
        {keys[n] for n in report["deadlocks"]} == {p for p in traps if not truth[p]},
        "deadlocks",
    )
    for action, f in report["actions"].items():
        fact(
            f, any(action in row for row in observed.values()), action, edge_name=action
        )
    for outcome, reached in c["outcomes"].items():
        fact(report["outcomes"][outcome], reached, outcome, ends.__contains__)
    for branch, fired in c["fired"].items():
        for side in ("taken", "skipped"):
            fact(
                report["branches"][branch][side],
                fired == (side == "taken"),
                branch,
                edge_name=branch.split(".")[0],
            )
    check(
        "warnings",
        sorted(r["action"] for r in report["risks"]) == list(c["risk"]),
        "family warnings",
    )
    return {
        "case": c["name"],
        "split": c["split"],
        "counts": dict(counts),
        "failures": failures,
        "complete": complete,
        "normal": c["normal"],
        "risks": len(report["risks"]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "validation", "all"])
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    packets = {}
    for case in cases():
        if args.split != "all" and case["split"] != args.split:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp) / "model.json"
            model.write_text(case["source"])
            raw = subprocess.check_output(
                [
                    sys.executable,
                    "-m",
                    "rulebreak.verify.liveness",
                    str(model),
                    "--depth",
                    str(case["depth"]),
                    "--target",
                    case["query"],
                    "--target",
                    "locked",
                    "--target",
                    "undeclared",
                ]
            )
        packets[case["name"]] = json.loads(raw)
        rows.append(grade(case, packets[case["name"]]))
    (args.out / "packets.json.gz").write_bytes(
        gzip.compress(json.dumps(packets, sort_keys=True).encode(), mtime=0)
    )
    totals = sum((Counter(r["counts"]) for r in rows), Counter())
    result = {"counts": dict(totals), "rows": rows}
    (args.out / "grades.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {"counts": dict(totals), "failures": [r for r in rows if r["failures"]]}
        )
    )
    return int(any(r["failures"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())

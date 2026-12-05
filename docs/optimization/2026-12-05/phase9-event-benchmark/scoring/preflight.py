"""Certify the data and answer key before collecting any event predictions."""

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations
from pathlib import Path

from independent import (
    BASE,
    Graph,
    load,
    protected,
    read_contract,
    read_model,
    same,
    target_word,
)
from witness import property_map, target_match


def get(d, path):
    for k in path:
        d = d[k]
    return d


def edition_valid(graph, p):
    """Independent existence of a counterexample to every class of supplied event duty."""
    kind = p["kind"]
    if kind in {"reachability", "deadlock", "closed_cycle"}:
        return not graph.graph_breach(p)
    if kind in {"resource_conservation", "resource_growth"}:
        from witness import scalar_truth

        for k in graph.positions:
            for m in graph.choices:
                word = [
                    {"actor": graph.ref.default, "action": name, "params": {}}
                    for name in graph.words[k]
                ] + [m]
                observed = scalar_truth(graph, p, word)
                if observed is not None and not same(observed[0], observed[1]):
                    return False
        return True
    if kind not in {"permission", "transition", "invariant"}:
        raise ValueError("Unsupported registered event contract: " + kind)
    return graph.shortest_breach(p) is None


def minimality(mutant, clean, sites, target):
    # Verify that substituting any strict subset of the registered source changes into
    # the clean edition is insufficient. The candidate's opaque document ID is immaterial.
    result = []
    for size in range(len(sites) + 1):
        for use in combinations(sites, size):
            altered = deepcopy(clean)
            for path in use:
                parent = get(altered, path[:-1])
                value = deepcopy(get(mutant, path))
                if isinstance(parent, list) and path[-1] == len(parent):
                    parent.append(value)
                else:
                    parent[path[-1]] = value
            graph = Graph(altered)
            exists = graph.shortest_breach(target) is not None
            result.append({"included": list(use), "breach_reachable": exists})
    return result


def certify_registered_target(case, graph, clean, duties):
    # Look for a certificate in *every* explicit A duty, including duties not
    # named by the data author. No predictions or inference heuristics enter.
    ctx = {"case": case, "candidate": graph, "clean": clean}
    word_candidates = [[]] + [
        prefix + [m["action"]] for prefix in graph.words.values() for m in graph.choices
    ]
    hits = []
    for pid, (p, _) in duties.items():
        if graph.shortest_breach(p) is None:
            continue
        for word in word_candidates:
            if not target_word(graph, p, word):
                continue
            grounded = [
                {"action": a, "actor": graph.ref.default, "params": {}} for a in word
            ]
            if target_match(
                ctx,
                {"property_id": pid, "observed": {}},
                p,
                grounded,
                True,
                inferred=False,
            ):
                hits.append({"property": pid, "word": word})
                break
    return hits


def examine(case, graphs):
    ident = case["id"]
    graph, clean = graphs[ident], graphs[case["clean_id"]]
    model = graph.ref.model
    sites, target = case["causes"], case["target"]
    contract = read_contract(ident)
    origins = property_map(graph, contract, "A")
    valid_edition = all(
        edition_valid(clean, p)
        for p in [
            *read_contract(case["clean_id"]),
            *clean.ref.model.get("obligations", []),
            *(
                {"kind": "invariant", "expect": expr}
                for expr in clean.ref.model.get("invariants", [])
            ),
        ]
    )
    controls = [protected(graph, item) for item in case["protected"]]
    out = {
        "id": ident,
        "positive": case["positive"],
        "family": case["family"],
        "clean_id": case["clean_id"],
        "same_family_contract": same(contract, read_contract(case["clean_id"])),
        "clean_duties_hold": valid_edition,
        "protected": controls,
        "explicit_certificate": [],
        "reachable_states": len(graph.positions),
        "reachable_edges": sum(map(len, graph.edges.values())),
        "terminal_states": len(graph.terminals),
        "max_shortest_depth": max(map(len, graph.words.values())),
    }
    if target:
        word = case["witness"]
        shortest = graph.shortest_breach(target)
        clean_ok = clean.shortest_breach(target) is None
        out.update(
            target_at_witness=target_word(graph, target, word),
            clean_globally_safe=clean_ok,
            shortest_witness=shortest,
            registered_witness=word,
            minimality=minimality(model, clean.ref.model, sites, target),
        )
        out["explicit_certificate"] = certify_registered_target(
            case, graph, clean, origins
        )
        min_ok = all(
            item["breach_reachable"] == (len(item["included"]) == len(sites))
            for item in out["minimality"]
        )
        out["passed"] = bool(
            sites
            and clean_ok
            and out["target_at_witness"]
            and shortest is not None
            and min_ok
            and bool(out["explicit_certificate"]) == case["a_eligible"]
        )
    else:
        out["passed"] = bool(
            not sites
            and graph.terminals
            and controls
            and any(
                item["final"]["terminal"] and any(item["allowed"]) and item["passed"]
                for item in controls
            )
        )
    out["passed"] &= (
        valid_edition
        and bool(controls)
        and all(item["passed"] for item in controls)
        and out["same_family_contract"]
    )
    return out


def main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=BASE / "grades/preflight.json")
    args = parser.parse_args()
    cases = load(BASE / "oracle/cases.json")
    graphs = {c["id"]: Graph(read_model(c["id"])) for c in cases}
    family_splits = defaultdict(set)
    for c in cases:
        family_splits[c["family"]].add(c["split"])
    counts = Counter((c["domain"], c["split"], c["positive"]) for c in cases)
    assert len(cases) == len(graphs) == 75 and len(counts) == 20
    assert all(
        n
        == (
            {
                ("development", True): 5,
                ("development", False): 2,
                ("independent", True): 5,
                ("independent", False): 3,
            }[split, pos]
        )
        for (_, split, pos), n in counts.items()
    )
    assert all(len(splits) == 1 for splits in family_splits.values())
    rows = [examine(c, graphs) for c in cases]
    args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    failures = [r["id"] for r in rows if not r["passed"]]
    print(
        "Independent preflight",
        len(rows) - len(failures),
        "/",
        len(rows),
        "failures",
        failures,
    )
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

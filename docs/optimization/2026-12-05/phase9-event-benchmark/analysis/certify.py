"""Secondary pre-run checks: split leakage, witness-bound duties and label difficulty."""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "scoring"))
from independent import Graph, key, load, read_contract, read_model, target_word
from witness import property_map, scalar_truth


def sha(value):
    return hashlib.sha256(key(value).encode()).hexdigest()


def signature(graph):
    """Necessary, deliberately coarse condition for action-renaming isomorphism.

    Unlabeled edges preserve multiplicity, terminal flags and distinguished start.
    Equal signatures are candidates for manual review, never a proof of identity.
    """
    colors = {
        k: sha([k == graph.initial, k in graph.terminals]) for k in graph.positions
    }
    for _ in range(6):
        colors = {
            k: sha([colors[k], sorted(colors[n] for n in dest.values())])
            for k, dest in graph.edges.items()
        }
    return sha([len(graph.choices), sorted(colors.values())])


def breaches(graph, duty, word, *, clean=False):
    if duty["kind"] in {"resource_conservation", "resource_growth"}:
        moves = [{"actor": graph.ref.default, "action": a, "params": {}} for a in word]
        obs = scalar_truth(graph, duty, moves)
        return obs is not None and obs[0] != obs[1]
    return target_word(graph, duty, word, clean=clean)


def main():
    cases = load(BASE / "oracle/cases.json")
    cert = {r["id"]: r for r in load(BASE / "grades/preflight.json")}
    graphs = {c["id"]: Graph(read_model(c["id"])) for c in cases}
    families = defaultdict(list)
    signatures = defaultdict(list)
    rows = []
    for c in cases:
        i = c["id"]
        g = graphs[i]
        clean_id = c["clean_id"]
        clean = graphs[clean_id]
        families[c["family"]].append(c)
        assert cert[i]["passed"]
        if not c["positive"]:
            signatures[signature(g)].append([c["family"], c["split"]])
            continue
        shortest = cert[i]["shortest_witness"]
        difficult = (
            c["target"]["kind"] in {"closed_cycle", "unreachable"}
            or len(c["causes"]) > 1
        )
        level = 5 if difficult else min(4, max(1, len(shortest)))
        assert level == c["difficulty"], (i, level, c["difficulty"])
        proved = {}
        for mode in ("A", "B"):
            supplied = property_map(g, read_contract(i), mode)
            witnesses = []
            for pid in c["target"]["properties"]:
                if pid in supplied:
                    duty, _ = supplied[pid]
                    if breaches(g, duty, c["witness"]) and not breaches(
                        clean, duty, c["witness"], clean=True
                    ):
                        witnesses.append(pid)
            proved[mode] = witnesses
        assert bool(proved["A"]) == c["a_eligible"]
        rows.append(
            {
                "id": i,
                "target_kind": c["target"]["kind"],
                "named_duty_proves_registered_word": proved,
                "minimal_prefix_length": len(shortest),
                "difficulty": level,
            }
        )
    assert len(families) == 25
    for members in families.values():
        assert len({c["split"] for c in members}) == 1
        assert len({c["clean_id"] for c in members}) == 1
        assert (
            len(
                {
                    (BASE / "inputs/contracts" / (c["id"] + ".json")).read_bytes()
                    for c in members
                }
            )
            == 1
        )
    possible = [ls for ls in signatures.values() if len({s for f, s in ls}) > 1]
    out = {
        "positive_certificates": rows,
        "meaning": "Witness-time observation by an explicitly registered property ID. An unlisted alternative duty can still prove the same target. Not an empirical engine score or a recall ceiling.",
        "cross_split_clean_topology_candidates": possible,
        "difficulty_counts": dict(Counter(r["difficulty"] for r in rows)),
        "families": len(families),
        "distinct_normal_graph_fingerprints": len(signatures),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

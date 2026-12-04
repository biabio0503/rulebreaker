"""Enumerate every three-position graph and check the engine against set closure."""

from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_semantic_v2 import game, req


def closure(vertex, rows):
    seen = {vertex}
    while (plus := seen.union(*(rows[n] for n in seen))) != seen:
        seen = plus
    return seen


def test_all_three_position_graphs_with_and_without_a_terminal():
    q = req(
        {"id": "no_stall", "kind": "deadlock"},
        {"id": "exit", "kind": "closed_cycle"},
        {"id": "visit", "kind": "reachability", "expect": "x == 2"},
    )
    for mask in range(512):
        terminal = {2} if mask & 1 else set()
        arcs = [(i, j) for i in range(3) for j in range(3) if mask & (1 << (3 * i + j))]
        rows = [{j for i, j in arcs if i == n and n not in terminal} for n in range(3)]
        reachable = closure(0, rows)
        expected = set()
        if 2 not in reachable:
            expected.add("reachability")
        if any(not rows[n] for n in reachable - terminal):
            expected.add("deadlock")
        for n in reachable - terminal:
            basin = closure(n, rows)
            if rows[n] and all(closure(k, rows) == basin for k in basin):
                expected.add("closed_cycle")
        actions = [
            {
                "id": f"edge_{i}_{j}",
                "guard": f"x == {i}",
                "effects": [{"set": "x", "value": j}],
            }
            for i, j in arcs
        ]
        model = game(
            actions or [{"id": "none", "guard": False, "effects": []}],
            actors=["seat"],
            terminal="x == 2" if terminal else False,
        )
        report = verify_semantic(model, q)
        assert {w.kind for w in report.findings} == expected, mask
        assert all(replay_semantic_witness(model, q, w) for w in report.findings), mask

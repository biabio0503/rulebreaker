"""Checks for world identity, partial rows and existential versus universal claims."""

import json
from itertools import product

import pytest
from regression.test_progress_oracle import graph_model, successors
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify import liveness
from rulebreak.verify.semantic_types import SemanticRequest


def request(**bounds):
    return SemanticRequest.model_validate({"mode": "rules", "bounds": bounds})


def model(masks=(2, 0), **changes):
    raw = graph_model(masks).model.model_dump(by_alias=True, exclude_none=True)
    return compile_model(json.dumps(raw | changes))


def test_positive_target_survives_other_nodes_evaluation_error():
    report = liveness.analyze_liveness(
        model(), request(), ["(1 - space) + 2147483647 == 2147483647"]
    )
    assert all(f["status"] == "reachable" and f["node"] == 1 for f in report["targets"])


def test_invalid_terminal_at_frontier_is_reported_separately():
    report = liveness.analyze_liveness(
        model(terminal="space + 2147483647 < 0"), request(depth=1)
    )
    assert report["analysis_status"] == "evaluation_error"
    assert report["nodes"][1]["terminal"] is None
    assert not report["cannot_finish"]


def test_cancel_during_graph_export(monkeypatch):
    finished = False
    original = liveness.verify_semantic

    def verify(*args, **kwargs):
        nonlocal finished
        result = original(*args, **kwargs)
        finished = True
        return result

    monkeypatch.setattr(liveness, "verify_semantic", verify)
    report = liveness.analyze_liveness(model(), request(), cancelled=lambda: finished)
    assert report["analysis_status"] == "cancelled" and "cannot_finish" not in report


@pytest.mark.parametrize("bounds", [{"states": 1}, {"transitions": 1}, {"depth": 0}])
def test_unexpanded_row_is_never_a_closure_or_forced_move(bounds):
    report = liveness.analyze_liveness(model((5, 0)), request(**bounds))
    assert not report["graph_complete"] and not report["cannot_finish"]
    assert not report["closed_nonterminal_components"]
    assert all(n["only_action"] is None for n in report["nodes"])
    assert report["ending"]["status"] == "unobserved"


def test_monitor_memory_prevents_false_self_loop_merge():
    raw = model((1, 0), terminal=False)
    contract = SemanticRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "kind": "action_limit",
                    "id": "quota",
                    "action": "road_0_0",
                    "limit": 1,
                }
            ],
        }
    )
    report = liveness.analyze_liveness(raw, contract)
    nodes = report["nodes"]
    assert len(nodes) > 1 and all(n["views"] == nodes[0]["views"] for n in nodes)
    assert len({tuple(n["monitor"]) for n in nodes}) == len(nodes)
    assert all(g["entry"] != 0 for g in report["closed_nonterminal_components"])


def test_actor_local_finish_and_legal_groundings():
    raw = model(
        terminal="done",
        state={"done": {"type": "bool", "initial": False}},
        setup={"a": {"state": {"done": True}}},
        actions=[
            {
                "id": "end",
                "params": {"choice": {"type": "bool", "initial": False}},
                "effects": [{"set": "done", "value": "choice"}],
            }
        ],
        normal_actions=[],
    )
    report = liveness.analyze_liveness(raw, request(), ["done"])
    zero = report["nodes"][0]
    assert zero["only_action"] == "end" and not zero["terminal"]
    assert len(zero["edges"]) == 2
    assert {report["moves"][m]["actor"] for m, _ in zero["edges"]} == {"b"}
    assert report["ending"]["status"] == "reachable"
    assert [(f["actor"], f["node"]) for f in report["targets"]] == [("a", 0), ("b", 1)]


def test_sibling_absence_is_conditional_on_setup():
    actions = [
        {
            "id": f"move_{n}",
            "guard": f"space == {guard}",
            "effects": [{"set": "space", "value": 0}],
        }
        for n, guard in enumerate((0, 0, 1))
    ]
    raw = model(actions=actions, normal_actions=[])
    report = liveness.analyze_liveness(raw, request())
    assert [(r["action"], r["certainty"]) for r in report["risks"]] == [
        ("move_2", "POTENTIAL_RISK")
    ]
    assert not liveness.analyze_liveness(raw, request(depth=0))["risks"]


def test_all_small_graphs_compare_independent_paths_at_three_depths():
    for masks in product(range(8), repeat=2):
        compiled = graph_model(masks).compiled
        for depth in (0, 1, 3):
            r = liveness.analyze_liveness(compiled, request(depth=depth))
            nodes = r["nodes"]
            positions = [n["views"]["a"]["state"]["space"] for n in nodes]
            for i, node in enumerate(nodes):
                p = positions[i]
                if node["expanded"]:
                    actual = {
                        (r["moves"][m]["actor"], positions[j]) for m, j in node["edges"]
                    }
                    assert actual == set(product(("a", "b"), successors(masks, p)))
            for i in r["cannot_finish"]:
                reachable = {positions[i]}
                for _ in range(3):
                    reachable |= {q for p in reachable for q in successors(masks, p)}
                assert 2 not in reachable
            for group in r["closed_nonterminal_components"]:
                members = {positions[i] for i in group["members"]}
                assert all(
                    successors(masks, p) and set(successors(masks, p)) <= members
                    for p in members
                )

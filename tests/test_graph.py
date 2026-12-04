from pathlib import Path

import pytest
import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.graph import build_graph

EXAMPLES = Path(__file__).parents[1] / "examples"


def test_exact_small_graph_with_parameter_and_source():
    model = {
        "schema_version": 1,
        "id": "reading",
        "actors": ["reader"],
        "state": {"open_book": {"type": "bool", "initial": True}},
        "reward": {"min": 0, "max": 40, "initial": 0},
        "contribution": {"pages": {"min": 0, "max": 50, "initial": 0}},
        "actions": [
            {
                "id": "read",
                "guard": "open_book",
                "params": {"amount": {"type": "int", "min": 1, "max": 3, "initial": 1}},
                "effects": [
                    {"if": "pages <= 3", "add_reward": "amount"},
                    {"add_contribution": "pages", "value": "amount"},
                    {"set": "open_book", "value": "not open_book"},
                ],
            }
        ],
        "normal_actions": ["read"],
        "invariants": ["reward >= 0"],
    }
    source = yaml.safe_dump(model, sort_keys=False)
    compiled = compile_model(source)
    graph = build_graph(compiled)
    assert not graph["truncated"]
    edges = {(e["source"], e["target"], e["kind"]) for e in graph["edges"]}
    assert edges == {
        ("state:open_book", "action:read", "read"),
        ("action:read", "read.effects.0", "trigger"),
        ("action:read", "read.effects.1", "trigger"),
        ("action:read", "read.effects.2", "trigger"),
        ("contribution:pages", "read.effects.0", "read"),
        ("param:read:amount", "read.effects.0", "read"),
        ("read.effects.0", "reward", "write"),
        ("param:read:amount", "read.effects.1", "read"),
        ("read.effects.1", "contribution:pages", "write"),
        ("state:open_book", "read.effects.2", "read"),
        ("read.effects.2", "state:open_book", "write"),
        ("reward", "invariants.0", "read"),
        # Additive updates also depend on the balance carried into the move.
        ("reward", "read.effects.0", "read"),
        ("contribution:pages", "read.effects.1", "read"),
    }
    nodes = {n["id"]: n for n in graph["nodes"]}
    effect = nodes["read.effects.0"]
    assert effect["line"] == compiled.spans[("actions", 0, "effects", 0)][0]
    assert "if:" in source.splitlines()[effect["line"] - 1]
    assert {"state:open_book", "action:read", "read.effects.2"} in [
        set(c) for c in graph["cycles"]
    ]


def test_trace_overlay_and_visible_subgraph_bounds():
    compiled = compile_model((EXAMPLES / "club-attendance/model.yaml").read_text())
    engine = Engine(compiled)
    trace = engine.replay([Move("member", name) for name in ("join", "attend")])
    graph = build_graph(compiled, trace=trace)
    on = {n["id"] for n in graph["nodes"] if n["highlighted"]}
    assert {"action:join", "action:attend", "attend.effects.1"} <= on
    assert "action:leave" not in on
    small = build_graph(compiled, max_nodes=7, max_edges=3)
    assert small["truncated"] and len(small["nodes"]) <= 7 and len(small["edges"]) <= 3
    ids = {n["id"] for n in small["nodes"]}
    assert all(e["source"] in ids and e["target"] in ids for e in small["edges"])
    other = compile_model((EXAMPLES / "quest-receipt/model.yaml").read_text())
    with pytest.raises(ValueError):
        build_graph(other, trace=trace)


def test_duplicate_read_edges_and_bounds_validation():
    raw = yaml.safe_load((EXAMPLES / "club-attendance/model.yaml").read_text())
    raw["actions"][2]["effects"][1] = {"if": "reward < 200", "add_reward": "reward + 2"}
    compiled = compile_model(yaml.safe_dump(raw))
    engine = Engine(compiled)
    # An unknown action is rejected before any guard can be tested.
    trace = engine.replay([Move("member", "missing")])
    graph = build_graph(compiled, trace=trace)
    duplicates = [
        edge
        for edge in graph["edges"]
        if (edge["source"], edge["target"], edge["kind"])
        == ("reward", "attend.effects.1", "read")
    ]
    assert len(duplicates) == 1
    assert not any(n["highlighted"] for n in graph["nodes"])
    for size in (0, -1, True, 1.5, 4097):
        with pytest.raises(ValueError):
            build_graph(compiled, max_nodes=size)


def test_saved_graph_links_outcomes_obligations_and_order_to_their_inputs(lab):
    client, _ = lab
    model = yaml.safe_load((EXAMPLES / "connect-four-endgame/model.yaml").read_text())
    model["obligations"].append(
        {
            "id": "sequence",
            "kind": "transition",
            "criterion": "interaction",
            "prerequisite_actions": ["drop_gold"],
            "action": "drop_red",
            "params": {"column": "c1"},
            "expect": "pre_turn != post_turn",
        }
    )
    source = yaml.safe_dump(model, sort_keys=False)
    project = client.post("/api/v1/projects", json={"name": "graph", "source": source})
    project.raise_for_status()
    graph = client.get(f"/api/v1/revisions/{project.json()['head_id']}/graph").json()
    assert not graph["truncated"]
    edges = {(e["source"], e["target"], e["kind"]) for e in graph["edges"]}
    assert {
        ("state:turn", "obligations.2", "read"),
        ("param:drop_red:column", "obligations.2", "read"),
        ("action:drop_gold", "obligations.2", "trigger"),
        ("action:drop_red", "obligations.2", "trigger"),
        ("state:top_4", "outcomes.0", "read"),
        ("outcomes.0", "view:outcome", "read"),
        ("actor:active_player", "obligations.0", "read"),
    } <= edges
    for node in graph["nodes"]:
        assert node["line"] > 0
        part = model
        for key in node["path"]:
            part = part[key]

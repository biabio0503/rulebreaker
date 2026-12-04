"""The form and YAML entry points use the same finite rule language."""

import pytest
import yaml
from test_board_verification import race


@pytest.mark.parametrize(
    "path, value",
    [
        (("actions", 0, "guard"), 1),
        (("actions", 0, "effects", 0, "if"), 1),
        (("terminal",), 0),
        (("endpoint",), 1),
        (("schema_version",), True),
        (("schema_version",), 1.0),
    ],
)
def test_form_never_converts_invalid_scalar_to_a_default_rule(lab, path, value):
    client, _ = lab
    tree = race()
    parent = tree
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = value
    source = yaml.safe_dump(tree, sort_keys=False)
    raw = client.post("/api/v1/validate", json={"source": source})
    form = client.post("/api/v1/render-model", json={"ast": tree})
    assert raw.status_code == 400
    assert form.status_code in {400, 422}
    assert form.json()["path"][-len(path) :] == list(path)


def test_yaml_reports_invalid_key_at_its_own_token(lab):
    client, _ = lab
    source = "schema_version: 1\nstate:\n  coins: {}\n  true: {}\n"
    error = client.post("/api/v1/validate", json={"source": source}).json()
    assert error["code"] == "YAML_KEY"
    assert (error["details"]["line"], error["details"]["column"]) == (4, 3)


@pytest.mark.parametrize(
    "field", ["actors", "normal_actions", "normal_paths", "context"]
)
def test_invalid_reference_reports_the_offending_list_item(lab, field):
    client, _ = lab
    tree = race()
    if field == "actors":
        tree["actions"][0]["actors"] = ["east", "unknown_entry"]
        path = ["actions", 0, "actors", 1]
    elif field == "normal_paths":
        tree[field] = [["take", "unknown_entry"]]
        path = [field, 0, 1]
    else:
        tree[field] = [
            "take" if field == "normal_actions" else "tokens",
            "unknown_entry",
        ]
        path = [field, 1]
    source = yaml.safe_dump(tree, sort_keys=False)
    error = client.post("/api/v1/validate", json={"source": source}).json()
    assert error["path"] == path
    line = source.splitlines()[error["details"]["line"] - 1]
    assert line[error["details"]["column"] - 1 :] == "unknown_entry"


def test_render_preserves_unicode_line_break_in_game_components(lab):
    client, _ = lab
    model = race()
    values = ["<<", "=", "a\u0085b", "a\u2028b", "🎲"]
    model["game"] = {"name": "구성 요소", "components": values}
    rendered = client.post("/api/v1/render-model", json={"ast": model})
    assert rendered.status_code == 200
    assert rendered.json()["ast"]["game"]["components"] == values
    reopened = client.post(
        "/api/v1/validate", json={"source": rendered.json()["source"]}
    )
    assert reopened.json()["ast"]["game"]["components"] == values


def test_expression_editor_reads_the_execution_tree(lab):
    client, _ = lab
    payload = {
        "expression": 'not (quota <= n - 1 or target == "west")',
        "symbols": {
            "n": {"type": "int"},
            "quota": {"type": "int"},
            "target": {"type": "enum", "values": ["east", "west"]},
        },
        "expected": {"type": "bool"},
    }
    response = client.post("/api/v1/expressions/parse", json=payload)
    assert response.status_code == 200
    root = response.json()
    assert (root["op"], root["type"]) == ("not", "bool")
    (disjunction,) = root["children"]
    comparison, target = disjunction["children"]
    assert (disjunction["op"], comparison["op"], target["op"]) == ("or", "le", "eq")
    subtraction = comparison["children"][1]
    assert subtraction["op"] == "sub"
    assert [child["value"] for child in subtraction["children"]] == ["n", 1]
    assert target["children"][1] == {
        "op": "literal",
        "type": "enum",
        "value": "west",
        "children": [],
    }
    for invalid in ["quota or n", 'target == "unknown"', "missing == 0"]:
        error = client.post(
            "/api/v1/expressions/parse", json={**payload, "expression": invalid}
        )
        assert error.status_code == 400
        assert error.json()["path"] == ["expression"]


def test_reparsed_rulebook_preserves_play_and_a_replayable_design_violation(lab):
    client, _ = lab
    tree = race()
    tree["game"] = {"name": "전달 경기", "roles": {"east": "발송인", "west": "수신인"}}
    tree["contribution"]["plays"]["max"] = 3
    tree["setup"] = {"east": {"reward": 1}}
    tree["state"]["stamps"] = {"type": "int", "min": 0, "max": 3, "initial": 0}
    action = tree["actions"][0]
    action.update(
        description="상대 좌석으로 물품을 전달한다.",
        params={
            "target": {
                "type": "enum",
                "values": ["east", "west"],
                "initial": "west",
                "labels": {"west": "서쪽", "east": "동쪽"},
            },
            "amount": {"type": "int", "min": 1, "max": 2, "initial": 1},
            "waive": {"type": "bool", "initial": False},
        },
        guard="target != active_player and 0 <= tokens < 3 and (not waive or amount == 1)",
        effects=[
            {"set": "tokens", "value": "tokens + amount"},
            {"set": "stamps", "value": "stamps + 1"},
            {"add_contribution": "plays", "value": 1},
            {"add_reward": "amount", "if": "not waive"},
        ],
    )
    tree["outcomes"] = [{"id": "posted", "when": "stamps >= 2", "result": "win"}]
    tree["obligations"] = [
        {"id": "one_dispatch", "kind": "action_limit", "action": "take", "limit": 1},
    ]
    source = yaml.safe_dump(tree, sort_keys=False, allow_unicode=True)
    parsed = client.post("/api/v1/validate", json={"source": source}).json()
    form = client.post("/api/v1/render-model", json={"ast": parsed["ast"]}).json()
    reparsed = client.post("/api/v1/validate", json={"source": form["source"]}).json()
    assert parsed["ast"] == form["ast"] == reparsed["ast"]
    assert parsed["sha256"] == form["sha256"] == reparsed["sha256"]
    params = {"target": "west", "amount": 1, "waive": False}
    moves = [
        {"actor": "west", "action": "take", "params": params},
        {"actor": "east", "action": "take", "params": {**params, "target": "east"}},
        {"actor": "east", "action": "take", "params": params},
        {"actor": "east", "action": "take", "params": {**params, "waive": True}},
        {"actor": "east", "action": "pause"},
    ]
    simulations = []
    for entry in (parsed, reparsed):
        project = client.post(
            "/api/v1/projects", json={"name": "경기", "source": entry["source"]}
        ).json()
        sim = client.post(
            "/api/v1/simulate", json={"revision_id": project["head_id"], "moves": moves}
        ).json()
        simulations.append(sim)
        assert [s["allowed"] for s in sim["steps"]] == [False, False, True, True, False]
        assert sim["steps"][-1]["reason"] == "TERMINAL"
        assert sim["outcomes"] == {"east": "win", "west": "loss"}
        assert sim["final"]["east"] == {
            "state": {"tokens": 2, "stamps": 2},
            "reward": 2,
            "contribution": {"plays": 2},
        }
        assert sim["final"]["west"] == {
            "state": {"tokens": 2, "stamps": 0},
            "reward": 0,
            "contribution": {"plays": 0},
        }
        payload = {"source": entry["source"], "contract": {"mode": "rules"}}
        report = client.post("/api/v1/semantic/analyze", json=payload).json()
        witness = next(
            w for w in report["findings"] if w["property_id"] == "one_dispatch"
        )
        assert len(witness["moves"]) == 2
        replay = client.post(
            "/api/v1/semantic/replay",
            json={
                **payload,
                "candidate_hash": report["candidate_hash"],
                "witness": witness,
            },
        )
        assert replay.json()["matched"]
    assert simulations[0] == simulations[1]


def test_validated_model_keeps_compact_defaults_under_source_size_limit(
    lab, monkeypatch
):
    from rulebreak.dsl import source as source_module

    client, _ = lab
    tree = race()
    tree["actions"] = [
        {"id": f"a{i}", "effects": [{"add_reward": 0} for _ in range(10)]}
        for i in range(4)
    ]
    source = yaml.safe_dump(tree, sort_keys=False)
    monkeypatch.setattr(source_module, "MAX_BYTES", len(source.encode()) + 32)
    validated = client.post("/api/v1/validate", json={"source": source}).json()
    rendered = client.post("/api/v1/render-model", json={"ast": validated["ast"]})
    assert rendered.status_code == 200
    assert rendered.json()["sha256"] == validated["sha256"]

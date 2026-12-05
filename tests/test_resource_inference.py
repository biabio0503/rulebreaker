"""Phase 4 regressions for atomic interpretation, bounded evidence and product interfaces."""

import json
import subprocess
import sys

import pytest
from rulebreak.dsl.compiler import CompileError, compile_model
from rulebreak.engine import Engine, Move
from rulebreak.verify.resource_inference import analyze_resources
from rulebreak.verify.semantic_types import SemanticBounds


def source(actions=None, **changes):
    model = {
        "schema_version": 1,
        "id": "warehouse",
        "actors": ["a", "b"],
        "state": {
            "box": {
                "type": "int",
                "min": 0,
                "max": 12,
                "initial": 6,
                "scope": "shared",
            },
            "bag": {"type": "int", "min": 0, "max": 12, "initial": 1},
        },
        "reward": {"min": -5, "max": 5, "initial": 0},
        "contribution": {"paid": {"min": 0, "max": 12, "initial": 0}},
        "actions": actions
        if actions is not None
        else [
            {
                "id": "take",
                "effects": [
                    {"set": "box", "value": "box-2"},
                    {"set": "bag", "value": "bag+1"},
                ],
            },
            {
                "id": "give",
                "effects": [
                    {"set": "bag", "value": "bag-1"},
                    {"set": "box", "value": "box+2"},
                ],
            },
            {
                "id": "draw",
                "effects": [
                    {"set": "box", "value": "box-2"},
                    {"set": "bag", "value": "bag+2"},
                ],
            },
        ],
        "normal_actions": [],
        **changes,
    }
    return json.dumps(model)


def test_atomic_exchange_versus_two_successive_moves():
    copy_a = {"set": "box", "value": "bag"}
    copy_b = {"set": "bag", "value": "box"}
    model = compile_model(
        source(
            [
                {"id": "swap", "effects": [copy_a, copy_b]},
                {"id": "copya", "effects": [copy_a]},
                {"id": "copyb", "effects": [copy_b]},
            ]
        )
    )
    engine = Engine(model)

    def outcome(*names):
        t = engine.replay(Move("a", name) for name in names)
        assert all(s.allowed for s in t.steps)
        return engine.snapshot(t.final, "a")["state"]

    assert outcome("swap") == {"box": 1, "bag": 6}
    assert outcome("copya", "copyb") == {"box": 1, "bag": 1}
    with pytest.raises(CompileError):
        compile_model(source([{"id": "twice", "effects": [copy_a, copy_a]}]))


@pytest.mark.parametrize(
    "value,reason", [("box+2147483647", "EVALUATION_ERROR"), (13, "OUT_OF_RANGE")]
)
def test_out_of_domain_rolls_back_pending_write(value, reason):
    actions = json.loads(source())["actions"]
    actions[-1]["effects"] = [
        {"set": "bag", "value": "bag+1"},
        {"set": "box", "value": value},
    ]
    model = compile_model(source(actions))
    engine = Engine(model)
    step = engine.step(engine.initial, Move("a", "draw"))
    assert not step.allowed and step.reason == reason and step.before == step.after
    assert not any(e.fired for e in step.effects)
    assert not analyze_resources(model, SemanticBounds()).warnings


def test_reachable_support_and_global_total_with_actor_setup():
    model = compile_model(source(setup={"b": {"state": {"bag": 3}}}))
    result = analyze_resources(model, SemanticBounds())
    [warn] = result.warnings
    rel = result.relations[warn.relation]
    assert rel.weights == {"box": 1, "bag": 2}
    assert set(rel.support_paths) == {"take", "give"}
    assert warn.before == {"box": 6, "bag": 4} and warn.after == {"box": 4, "bag": 6}
    assert warn.difference == 2 and warn.witness.certainty == "POTENTIAL_RISK"
    assert [loc.path for loc in warn.cause_candidates] == [
        ["actions", 2, "effects", 1, "value"]
    ]
    assert result.replay_request.bounds == result.bounds
    actions = json.loads(source())["actions"]
    actions[1]["guard"] = "box < 0"
    report = analyze_resources(compile_model(source(actions)), SemanticBounds())
    assert report.relations[0].reached_preserving == ["take"] and not report.warnings


def test_reward_and_ledger_accumulate_from_original_state():
    def transfer(i, delta):
        return {
            "id": i,
            "effects": [
                {"add_reward": -1},
                {"add_reward": -1},
                {"add_contribution": "paid", "value": delta},
            ],
        }

    model = compile_model(
        source([transfer("one", 1), transfer("two", 1), transfer("three", 2)])
    )
    r = analyze_resources(model, SemanticBounds())
    assert r.relations[0].weights == {"paid": 2, "reward": 1}
    assert r.warnings[0].difference == 2
    with pytest.raises(CompileError):
        compile_model(source([transfer("three", -2)]))
    actions = [transfer("one", 1), transfer("two", 1), transfer("three", "reward-1")]
    assert not analyze_resources(
        compile_model(source(actions)), SemanticBounds()
    ).warnings


def test_limits_and_clashing_obligations():
    actions = json.loads(source())["actions"]
    # Conditions may share text but never introduce sequential state updates.
    obligations = [
        {"id": "resource_0_0" + "_" * i, "kind": "invariant", "expect": True}
        for i in range(53)
    ]
    result = analyze_resources(
        compile_model(source(actions, obligations=obligations)), SemanticBounds(depth=3)
    )
    assert len(result.warnings) == 1 and result.warnings[0].witness.property_id not in {
        p["id"] for p in obligations
    }
    model = compile_model(source())
    truncated = analyze_resources(model, SemanticBounds(transitions=1))
    assert truncated.search_extent == "partial" and not truncated.warnings
    expired = analyze_resources(
        compile_model(source([{"id": "rest", "effects": []}])),
        SemanticBounds(seconds=1e-10),
    )
    assert expired.reason == "timeout" and expired.search_extent == "partial"


def test_http_cli_and_tampered_replay(lab, tmp_path):
    client, _ = lab
    text = source()
    data = client.post("/api/v1/semantic/resources", json={"source": text}).json()
    w = data["warnings"][0]["witness"]
    body = {
        "source": text,
        "contract": data["replay_request"],
        "candidate_hash": data["candidate_hash"],
        "witness": w,
    }
    assert client.post("/api/v1/semantic/replay", json=body).json() == {"matched": True}
    path = tmp_path / "rules.yaml"
    path.write_text(text)
    cli = subprocess.run(
        [sys.executable, "-m", "rulebreak.verify", str(path), "--resources"],
        capture_output=True,
        check=True,
    )
    assert json.loads(cli.stdout) == data
    w["actual"] += 1
    assert not client.post("/api/v1/semantic/replay", json=body).json()["matched"]
    default = client.post(
        "/api/v1/semantic/analyze", json={"source": text, "contract": {"mode": "rules"}}
    ).json()
    assert not default["findings"]


def test_integer_parameter_rate_and_conditional_rejection():
    actions = json.loads(source())["actions"]
    for i, action in enumerate(actions):
        action["params"] = {"amount": {"type": "int", "min": 0, "max": 2, "initial": 1}}
        action["effects"] = [
            {
                "set": "box",
                "value": "box - amount - amount" if i != 1 else "box + amount + amount",
                "if": "amount > 0",
            },
            {
                "set": "bag",
                "value": (
                    "bag - amount"
                    if i == 1
                    else "bag + amount"
                    if i == 0
                    else "bag + amount + amount"
                ),
                "if": "amount > 0",
            },
        ]
    result = analyze_resources(compile_model(source(actions)), SemanticBounds(depth=3))
    assert result.warnings[0].witness.moves[-1].params == {"amount": 1}
    assert result.warnings[0].difference == 2


def test_three_way_exchange_requires_independent_transfers():
    def shift(id, x, y, plus=1):
        return {
            "id": id,
            "effects": [
                {"set": x, "value": f"{x}-1"},
                {"set": y, "value": f"{y}+{plus}"},
            ],
        }

    actions = [
        shift("first", "box", "bag"),
        shift("second", "bag", "shelf"),
        shift("third", "shelf", "box"),
        shift("leak", "box", "bag", 2),
    ]
    doc = json.loads(source(actions))
    doc["state"]["shelf"] = dict(doc["state"]["box"])
    model = compile_model(json.dumps(doc))
    out = analyze_resources(model, SemanticBounds(depth=4))
    assert [r.weights for r in out.relations] == [{"bag": 1, "box": 1, "shelf": 1}]
    assert [w.difference for w in out.warnings] == [1]
    assert not analyze_resources(
        model, SemanticBounds(depth=4), strategy="all"
    ).warnings
    assert analyze_resources(
        model, SemanticBounds(depth=4), strategy="leave_one"
    ).warnings
    # The action-family comparator is a separate experimental strategy.
    family = analyze_resources(model, SemanticBounds(depth=4), strategy="family")
    assert family.candidate_hash == out.candidate_hash


def test_relative_weights_signs_and_enumeration_limits(monkeypatch):
    from rulebreak.verify import resource_linear as linear

    assert linear._positive((-6, -3)) == (2, 1)
    assert linear._positive((1, -1)) is None
    assert linear._positive((17, 1)) is None
    model = compile_model(source())
    for cap, reason in [
        ("MAX_ROWS", "row_limit"),
        ("MAX_GROUPS", "group_limit"),
        ("MAX_RELATIONS", "relation_limit"),
    ]:
        with monkeypatch.context() as m:
            m.setattr(linear, cap, 0)
            report = analyze_resources(model, SemanticBounds())
            assert reason in report.limits and not report.warnings


def test_inert_clauses_and_non_resource_state_never_vote():
    doc = json.loads(source())
    doc["state"]["ready"] = {"type": "bool", "initial": True}
    doc["actions"].extend(
        [
            {"id": "skip", "guard": False, "effects": [{"set": "box", "value": 0}]},
            {
                "id": "flag",
                "effects": [
                    {"set": "ready", "value": False},
                    {"set": "bag", "value": 0, "if": False},
                ],
            },
            {"id": "negate", "effects": [{"set": "bag", "value": "-bag"}]},
        ]
    )
    report = analyze_resources(compile_model(json.dumps(doc)), SemanticBounds(depth=2))
    # Two preserving votes and two participating exceptions are a tie.
    assert not report.relations

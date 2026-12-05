"""Independently specified pocket exchanges exercising more than one inference path."""

import json

import pytest
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.resource_inference import analyze_resources
from rulebreak.verify.semantic_types import SemanticBounds, SemanticRequest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic


def warehouse(names=("store", "pocket", "open_a", "open_b", "open_c")):
    supply, pocket, *moves = names
    quantity = {"type": "int", "scope": "shared", "min": 0, "max": 16, "initial": 4}
    return {
        "schema_version": 1,
        "id": "transfer",
        "actors": ["seat"],
        "state": {supply: quantity, pocket: quantity},
        "reward": {"initial": 0, "min": 0, "max": 16},
        "contribution": {"score": {"initial": 0, "min": 0, "max": 16}},
        "actions": [
            {
                "id": move,
                "guard": f"{supply} >= 2 and {pocket} < 12",
                "effects": [
                    {"set": pocket, "value": f"{pocket} + 1"},
                    *([{"set": supply, "value": f"{supply} - 2"}] if i < 2 else []),
                ],
            }
            for i, move in enumerate(moves)
        ],
        "normal_actions": [],
    }


@pytest.mark.parametrize(
    "names",
    [
        ("store", "pocket", "open_a", "open_b", "open_c"),
        ("cobalt", "linen", "angle", "raise", "fall"),
    ],
)
def test_two_independent_witnesses_explain_same_omitted_charge(names):
    source = warehouse(names)
    model = compile_model(json.dumps(source))
    req = SemanticRequest(mode="rules", symmetry_inference=True)
    [symmetry] = verify_semantic(model, req).findings
    resources = analyze_resources(model, req.bounds)
    [warning] = resources.warnings
    assert warning.difference == 2
    assert warning.witness.moves == symmetry.moves
    assert symmetry.actual == 4 and symmetry.expected == 2
    assert symmetry.observed["field"] == names[0]
    assert (
        [s.path for s in symmetry.causes]
        == [s.path for s in warning.cause_candidates]
        == [["actions", 2, "effects"]]
    )
    assert symmetry.certainty == warning.witness.certainty == "POTENTIAL_RISK"
    assert replay_semantic_witness(model, req, symmetry)
    assert replay_semantic_witness(model, resources.replay_request, warning.witness)


def test_missing_guard_and_omitted_charge_can_have_different_causes():
    raw = warehouse()
    for i, name in enumerate(("hold", "keep", "pass")):
        raw["actions"].append(
            {
                "id": name,
                "guard": "store < 4" if i < 2 else True,
                "effects": [{"add_reward": 1}],
            }
        )
    model = compile_model(json.dumps(raw))
    req = SemanticRequest(mode="rules", symmetry_inference=True)
    report = verify_semantic(model, req)
    resources = analyze_resources(model, req.bounds)
    [resource] = resources.warnings
    found = {w.moves[-1].action: w for w in report.findings}
    assert resource.witness.moves[-1].action == "open_c"
    assert found["pass"].kind == "permission" and found["pass"].actual is True
    assert found["pass"].causes[0].path != resource.cause_candidates[0].path


def test_authorized_bonus_and_explicit_obligation_keep_their_own_judgments():
    raw = warehouse()
    raw["actions"][2]["effects"].append({"add_reward": 2})
    raw["obligations"] = [
        {
            "id": "bonus",
            "kind": "transition",
            "action": "open_c",
            "expect": "post_reward == pre_reward + 2",
        },
        {
            "id": "exchange",
            "kind": "resource_conservation",
            "action": "open_c",
            "fields": ["store", "pocket"],
            "weights": {"pocket": 2},
        },
    ]
    model = compile_model(json.dumps(raw))
    explicit = verify_semantic(model, SemanticRequest(mode="rules"))
    resource = analyze_resources(model, SemanticBounds())
    assert {w.property_id for w in explicit.findings} == {"exchange"}
    assert explicit.findings[0].certainty == "CONFIRMED"
    assert [w.witness.certainty for w in resource.warnings] == ["POTENTIAL_RISK"]
    assert resource.warnings[0].witness.moves == explicit.findings[0].moves
    assert len(model.model.obligations) == 2


def test_many_independent_exchanges_preserve_cap_and_explicit_first_witness():
    raw = warehouse()
    raw["actions"] = []
    raw["state"] = {}
    for i in range(10):
        small = warehouse((f"x_{i}", f"y_{i}", f"a_{i}", f"b_{i}", f"c_{i}"))
        raw["actions"].extend(small["actions"])
        raw["state"].update(small["state"])
    raw["obligations"] = [{"id": "start_ok", "kind": "invariant", "expect": "x_0 == 3"}]
    compiled = compile_model(json.dumps(raw))
    bounds = SemanticBounds(depth=1, transitions=30, states=64)
    explicit = verify_semantic(compiled, SemanticRequest(mode="rules", bounds=bounds))
    resources = analyze_resources(compiled, bounds)
    assert explicit.findings[0].certainty == "CONFIRMED"
    assert not explicit.findings[0].moves
    assert len(resources.relations) == 10 and len(resources.warnings) == 10
    assert resources.transitions <= bounds.transitions
    assert resources.search_extent == "partial"


def test_replay_deadline_retains_new_evidence_separately(monkeypatch):
    from rulebreak.verify import resource_inference as resource

    raw = warehouse()
    # Two independently replayable exceptions and three conserving moves form a majority.
    raw["actions"].extend(
        [
            raw["actions"][0] | {"id": "extra_support"},
            raw["actions"][2] | {"id": "extra_exception"},
        ]
    )
    model = compile_model(json.dumps(raw))
    now = 0.0
    replay = resource.replay_semantic_witness
    replays = []

    def first_replay(*args):
        nonlocal now
        replays.append(args[-1].property_id)
        now = 1.0
        return replay(*args)

    monkeypatch.setattr(resource, "monotonic", lambda: now)
    monkeypatch.setattr(resource, "replay_semantic_witness", first_replay)
    result = analyze_resources(model, SemanticBounds(seconds=1, depth=2))
    assert len(replays) == len(result.warnings) == len(result.pending_replays) == 1
    [pending] = result.pending_replays
    assert pending.relation == 0
    assert pending.witness.property_id not in replays
    assert "replay_timeout" in result.limits
    assert replay(model, result.replay_request, pending.witness)
    no_candidates = raw | {"actions": [{"id": "wait", "effects": []}]}
    empty = analyze_resources(
        compile_model(json.dumps(no_candidates)), SemanticBounds()
    )
    assert "pending_replays" not in empty.model_dump()

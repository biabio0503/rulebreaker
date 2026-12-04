"""Proven impossible parameter bindings must not consume repeated search attempts."""

from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_semantic_v2 import game, req


def selector(guard="pick == seat and x == 0", **extra):
    bit = {"type": "int", "min": 0, "max": 1, "initial": 1}
    return game(
        [
            {
                "id": "choose",
                "params": {"pick": dict(bit)},
                "guard": guard,
                "effects": [{"set": "x", "value": 1}],
            }
        ],
        state={"seat": bit, "x": {**bit, "initial": 0}},
        actors=["one"],
        invariants=["x == 0"],
        **extra,
    )


def test_one_live_binding_under_one_transition():
    model = selector()
    request = req(bounds={"transitions": 1})
    result = verify_semantic(model, request)
    assert result.status == "CONFIRMED" and result.transitions == 1
    assert result.witness.moves[-1].params == {"pick": 1}
    assert replay_semantic_witness(model, request, result.witness)


def test_denial_can_itself_be_the_counterexample():
    model = selector()
    request = req(
        {
            "id": "right",
            "kind": "permission",
            "action": "choose",
            "params": {"pick": 0},
            "expect": True,
        },
        bounds={"transitions": 1},
    )
    result = verify_semantic(model, request)
    assert result.witness.kind == "permission" and not result.witness.trace[-1].allowed
    assert replay_semantic_witness(model, request, result.witness)

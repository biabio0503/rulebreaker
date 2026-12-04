"""Trace earlier writers of the shared and personal fields in a violated contract."""

import pytest
import yaml
from rulebreak.blame.invariant import invariant_sources
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board
from test_board_repair import exchange


def test_backwards_slice_links_stages_and_omits_unrelated_writes():
    m = exchange()
    m["state"] = {
        k: {"type": "int", "min": 0, "max": 5, "initial": 0}
        for k in ["x", "carry", "unrelated"]
    }
    m["actions"] = [
        {
            "id": "prepare",
            "effects": [{"set": "carry", "value": 2}, {"set": "unrelated", "value": 1}],
        },
        {"id": "collect", "effects": [{"set": "x", "value": "carry"}]},
    ]
    m["normal_actions"] = []
    m["invariants"] = ["x <= 1"]
    m["terminal"] = False
    e = Engine(compile_model(yaml.safe_dump(m)))
    paths = invariant_sources(
        e, "p.invariants.0", (Move("p", "prepare"), Move("p", "collect"))
    )
    assert ("actions", 0, "effects", 0, "value") in paths
    assert ("actions", 1, "effects", 0, "value") in paths
    assert ("actions", 0, "effects", 1, "value") not in paths


@pytest.mark.parametrize(
    "property",
    [
        {"kind": "invariant", "expect": "observed == 0"},
        {
            "kind": "transition",
            "action": "readout",
            "when": "carry == 2",
            "expect": "post_observed == pre_carry",
        },
    ],
)
def test_independent_intent_traces_pre_and_post_values_to_their_writers(property):
    raw = exchange()
    raw["state"] = {
        name: {"type": "int", "min": 0, "max": 4, "initial": 0}
        for name in ("observed", "carry", "noise")
    }
    raw.update(invariants=[], normal_actions=[], terminal=False)
    raw["actions"] = [
        {
            "id": "load",
            "effects": [{"set": "carry", "value": 2}, {"set": "noise", "value": 3}],
        },
        {
            "id": "readout",
            "guard": "carry == 2",
            "effects": [
                {"set": "observed", "value": "carry - 1"},
                {"set": "carry", "value": 0},
                {"set": "noise", "value": 1},
            ],
        },
    ]
    compiled = compile_model(yaml.safe_dump(raw, sort_keys=False))
    request = BoardRequest.model_validate(
        {"mode": "intent", "properties": [{"id": "read_value", **property}]}
    )
    witness = verify_board(compiled, request).witness
    assert witness and [m.action for m in witness.moves] == ["load", "readout"]
    sources = {tuple(loc.path) for loc in witness.locations if loc.side == "candidate"}
    assert ("actions", 0, "effects", 0, "value") in sources
    assert ("actions", 1, "effects", 0, "value") in sources
    assert ("actions", 1, "guard") in sources
    assert not sources & {
        ("actions", 0, "effects", 1, "value"),
        ("actions", 1, "effects", 1, "value"),
        ("actions", 1, "effects", 2, "value"),
    }
    assert all(loc.line for loc in witness.locations if loc.side == "candidate")
    assert replay_board_witness(compiled, request, witness)
    assert not replay_board_witness(
        compiled, request, witness.model_copy(update={"locations": []})
    )

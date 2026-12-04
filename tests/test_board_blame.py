"""Trace earlier writers of the shared and personal fields in a violated contract."""

import yaml
from rulebreak.blame.invariant import invariant_sources
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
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

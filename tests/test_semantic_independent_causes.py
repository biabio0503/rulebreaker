"""Independent first violations retain shortest clean, individually replayable traces."""

from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_semantic_v2 import game, req


def separate_actions():
    return game(
        [
            {"id": "a_overfill", "effects": [{"set": "bad", "value": True}]},
            {
                "id": "b_stamp",
                "guard": "not bad",
                "effects": [{"set": "ready", "value": True}],
            },
            {
                "id": "c_release",
                "guard": "ready",
                "effects": [{"set": "bad", "value": True}],
            },
            {
                "id": "d_propagate",
                "guard": "bad",
                "effects": [{"set": "bad", "value": True}],
            },
        ],
        {
            "bad": {"type": "bool", "initial": False, "scope": "shared"},
            "ready": {"type": "bool", "initial": False, "scope": "shared"},
        },
        invariants=["not bad"],
    )


def test_broad_analysis_returns_one_shortest_independent_entry_per_writer():
    model = separate_actions()
    q = req()
    fast = verify_semantic(model, q)
    broad = verify_semantic(model, q, independent_invariant_causes=True)
    assert broad.witness == fast.witness
    assert [[m.action for m in w.moves] for w in broad.findings] == [
        ["a_overfill"],
        ["b_stamp", "c_release"],
    ]
    assert [w.causes[0].path for w in broad.findings] == [
        ["actions", 0, "effects", 0, "value"],
        ["actions", 2, "effects", 0, "value"],
    ]
    assert all(replay_semantic_witness(model, q, w) for w in broad.findings)
    assert broad.search_extent == "exhaustive" and fast.search_extent == "partial"


def test_recovered_shortcut_cannot_hide_the_depth_of_a_clean_entry():
    model = game(
        [
            {
                "id": "jump",
                "params": {"to": {"type": "int", "min": 0, "max": 5, "initial": 0}},
                "effects": [{"set": "x", "value": "to"}, {"set": "bad", "value": True}],
            },
            {
                "id": "recover",
                "guard": "bad",
                "effects": [{"set": "bad", "value": False}],
            },
            {
                "id": "advance",
                "guard": "not bad and x < 5",
                "effects": [{"set": "x", "value": "x+1"}],
            },
            {
                "id": "violate",
                "guard": "not bad and x == 5",
                "effects": [{"set": "bad", "value": True}],
            },
        ],
        {
            "x": {"type": "int", "scope": "shared", "min": 0, "max": 5, "initial": 0},
            "bad": {"type": "bool", "scope": "shared", "initial": False},
        },
        actors=["p"],
        invariants=["not bad"],
    )
    for depth in (3, 7):
        q = req(bounds={"depth": depth}, independent_invariant_causes=True)
        result = verify_semantic(model, q)
        assert result.search_extent == ("partial" if depth == 3 else "exhaustive")
        assert len(result.findings) == (1 if depth == 3 else 2)
        assert all(replay_semantic_witness(model, q, w) for w in result.findings)

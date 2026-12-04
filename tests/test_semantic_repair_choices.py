"""Observable alternatives from the same independent contract."""

from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.semantic_v2 import repair_semantic


def test_multiple_valid_invariant_corrections_need_a_design_choice():
    from test_semantic_v2 import game, req

    model = game(
        [
            {
                "id": "issue",
                "params": {"special": {"type": "bool", "initial": False}},
                "effects": [
                    {"set": "x", "value": 1},
                    {"set": "blue", "value": "special"},
                    {"set": "red", "value": "special"},
                ],
            }
        ],
        {
            "x": {"type": "int", "min": 0, "max": 1, "initial": 0},
            "blue": {"type": "bool", "initial": False},
            "red": {"type": "bool", "initial": False},
        },
        actors=["first"],
        normal_actions=["issue"],
        terminal="x == 1",
        invariants=["not (red and blue)"],
    )
    result = repair_semantic(model, req())
    assert result.status == "NEEDS_DESIGN_DECISION" and len(result.candidates) == 2
    diff = result.ambiguity
    assert diff and (diff.first_digest, diff.second_digest) == tuple(
        p.digest for p in result.candidates
    )
    assert (
        diff.property_id in {"state.blue", "state.red"}
        and diff.first_value is not diff.second_value
    )
    assert diff.moves == [
        {"actor": "first", "action": "issue", "params": {"special": True}}
    ]
    colors = set()
    for candidate in result.candidates:
        assert candidate.verification == "NEEDS_DESIGN_DECISION"
        fixed = Engine(compile_model(candidate.source))
        special = fixed.step(
            fixed.initial, Move("first", "issue", (("special", True),))
        )
        normal = fixed.step(
            fixed.initial, Move("first", "issue", (("special", False),))
        )
        assert special.allowed and normal.allowed and normal.after != special.after
        fields = fixed.snapshot(special.after, "first")["state"]
        colors.add((fields["red"], fields["blue"]))
    assert colors == {(True, False), (False, True)}

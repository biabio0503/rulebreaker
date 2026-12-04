"""Rules-only playable alternatives in a closed, shared transfer game."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_types import SemanticRequest


def transfer_game(*, receipt=False, normal=True, shared=True):
    fields = {
        name: {
            "type": "int",
            "min": 0,
            "max": 2,
            "initial": initial,
            "scope": "shared" if shared else "actor",
        }
        for name, initial in [("supply", 2), ("table", 0)]
    }
    effects = [{"set": "supply", "value": "supply-1"}]
    if receipt:
        fields["receipt"] = {"type": "bool", "initial": False, "scope": "shared"}
        effects.append({"set": "receipt", "value": "not receipt"})
    data = {
        "schema_version": 1,
        "id": "distribution",
        "actors": ["east", "west"],
        "state": fields,
        "reward": {"min": 0, "max": 1, "initial": 0},
        "contribution": {"work": {"min": 0, "max": 1, "initial": 0}},
        "actions": [
            {"id": "place", "guard": "supply>0", "effects": effects},
            {
                "id": "retrieve",
                "guard": "table>0",
                "effects": [
                    {"set": "supply", "value": "supply+1"},
                    {"set": "table", "value": "table-1"},
                ],
            },
        ],
        "normal_actions": ["place", "retrieve"] if normal else [],
        "invariants": ["supply + table == 2"],
    }
    return compile_model(yaml.safe_dump(data, sort_keys=False))


def test_shared_invariant_uniquely_repairs_the_only_progressing_single_field_transfer():
    base = transfer_game()
    result = repair_semantic(base, SemanticRequest(mode="rules"))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert patch.original_steps == 0 and patch.contract_steps > 0
    assert len(patch.edits) == 1
    engine = Engine(compile_model(patch.source))
    moves = [
        Move(actor, act)
        for actor, act in [
            ("west", "retrieve"),
            ("east", "place"),
            ("west", "place"),
            ("east", "place"),
            ("west", "retrieve"),
            ("east", "retrieve"),
        ]
    ]
    steps = engine.replay(moves).steps
    assert [s.allowed for s in steps] == [False, True, True, False, True, True]
    assert [(s.after.shared) for s in steps] == [
        (2, 0),
        (1, 1),
        (0, 2),
        (0, 2),
        (1, 1),
        (2, 0),
    ]


def test_an_independent_effect_makes_reversing_the_debit_a_playable_alternative():
    result = repair_semantic(transfer_game(receipt=True), SemanticRequest(mode="rules"))
    assert result.status != "CANDIDATES"


def test_actor_local_transfer_preserves_the_other_players_supply_and_table():
    result = repair_semantic(transfer_game(shared=False), SemanticRequest(mode="rules"))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert patch.original_steps == 0 and patch.contract_steps == 12
    engine = Engine(compile_model(patch.source))
    east = engine.step(engine.initial, Move("east", "place"))
    assert engine.snapshot(east.after, "east")["state"] == {"supply": 1, "table": 1}
    assert engine.snapshot(east.after, "west")["state"] == {"supply": 2, "table": 0}


def test_an_unmarked_choice_still_needs_independent_normal_play_evidence():
    result = repair_semantic(transfer_game(normal=False), SemanticRequest(mode="rules"))
    assert result.status != "CANDIDATES"

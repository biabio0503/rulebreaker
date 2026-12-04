"""Edition repairs must maintain the candidate's language and observable policy."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import verify_semantic
from test_board_verification import model, race


def reference_request(**kwargs):
    return SemanticRequest.model_validate(
        {"mode": "reference", "reference_policy": {"required": ["*"]}, **kwargs}
    )


def test_identity_alignment_does_not_exclude_an_otherwise_verified_repair():
    bad = race()
    bad["actions"][0]["guard"] = "tokens < 2"
    req = reference_request(
        alignment={
            "actions": {"take": "take"},
            "fields": {"tokens": "tokens"},
            "actors": {"east": "east"},
        }
    )
    base, reference = model(bad), model(race())
    assert verify_semantic(base, req, reference=reference).status == "CONFIRMED"
    result = repair_semantic(base, req, reference=reference)
    assert result.status == "CANDIDATES" and len(result.candidates[0].edits) == 1


def vocabulary(candidate):
    first, second = ("left", "right") if candidate else ("east", "west")
    # "stock" switches from a state name to a contribution name in this edition.
    stock, ledger = ("tokens", "stock") if candidate else ("stock", "work")
    wind, stamp = ("breeze", "seal") if candidate else ("wind", "marker")
    action = "record" if candidate else "file"
    return {
        "schema_version": 1,
        "id": "new" if candidate else "old",
        "actors": [first, second],
        "state": {
            stock: {"type": "int", "min": 0, "max": 3, "initial": 0, "scope": "shared"},
            wind: {
                "type": "enum",
                "values": ["east", "west"],
                "initial": "east",
                "scope": "shared",
            },
            stamp: {"type": "int", "min": 0, "max": 3, "initial": 0},
        },
        "setup": {first: {"state": {stamp: 1}, "contribution": {ledger: 1}}},
        "reward": {"min": 0, "max": 8, "initial": 0},
        "contribution": {ledger: {"min": 0, "max": 8, "initial": 0}},
        "normal_actions": [action],
        "actions": [
            {
                "id": action,
                "params": {"paid": {"type": "bool", "initial": False}},
                "actors": [first],
                "guard": f"active_player == '{first}' and {wind} == 'east' and {stock} < 3",
                "effects": [
                    {"set": stock, "value": f"{stock} + 1"},
                    {"add_contribution": ledger, "value": 1, "if": "paid"},
                    {"add_reward": 1, "if": f"{stock} == 0 and paid"},
                ],
            }
        ],
        "terminal": f"{stock} == 3",
        "outcomes": [
            {
                "id": "local_title" if candidate else "reference_title",
                "when": f"{stock} == 3 and active_player == '{first}'",
                "result": "win",
            }
        ],
    }


def names():
    return {
        "actors": {"east": "left", "west": "right"},
        "fields": {
            "stock": "tokens",
            "work": "stock",
            "wind": "breeze",
            "marker": "seal",
        },
        "actions": {"file": "record"},
    }


def test_renamed_guard_actor_restriction_and_enum_literal_are_bound_independently():
    old, candidate = vocabulary(False), vocabulary(True)
    candidate["actions"][0].update(guard=False, actors=["right"])
    req = reference_request(alignment=names())
    result = repair_semantic(model(candidate), req, reference=model(old))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert {edit.path for edit in patch.edits} == {
        ("actions", 0, "actors", 0),
        ("actions", 0, "guard"),
    }
    fixed = compile_model(patch.source)
    assert verify_semantic(fixed, req, reference=model(old)).status == "PROVEN"
    run = Engine(fixed)
    actions = [
        ("right", True),
        ("left", False),
        ("left", True),
        ("left", True),
        ("left", False),
    ]
    trace = run.replay([Move(a, "record", (("paid", p),)) for a, p in actions])
    assert [s.allowed for s in trace.steps] == [False, True, True, True, False]
    view = run.snapshot(trace.final, "left")
    assert view["state"]["tokens"] == 3 and view["state"]["breeze"] == "east"
    assert view["contribution"]["stock"] == 3 and view["reward"] == 0
    assert run.outcome(trace.final, "left") == "win"


def test_setup_and_outcome_use_candidate_names_and_leave_permitted_ledger_untouched():
    old, candidate = vocabulary(False), vocabulary(True)
    candidate["setup"]["left"] = {"state": {"seal": 3}, "contribution": {"stock": 5}}
    candidate["outcomes"][0]["when"] = "tokens == 3 and active_player == 'right'"
    req = reference_request(
        alignment=names(),
        reference_policy={
            "required": ["state.marker", "outcome"],
            "allowed": ["contribution.work"],
        },
    )
    result = repair_semantic(model(candidate), req, reference=model(old))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert {e.path for e in patch.edits} == {
        ("setup", "left", "state", "seal"),
        ("outcomes", 0, "when"),
    }
    data = yaml.safe_load(patch.source)
    assert data["setup"]["left"] == {"state": {"seal": 1}, "contribution": {"stock": 5}}
    assert data["outcomes"][0]["id"] == "local_title"


def test_injective_alignment_and_builtin_capture_are_checked_before_proposing_edits():
    old, candidate = vocabulary(False), vocabulary(True)
    bad = names()
    bad["actors"]["west"] = "left"
    req = reference_request(alignment=bad)
    report = repair_semantic(model(candidate), req, reference=model(old))
    assert report.status == "INCONCLUSIVE" and not report.candidates
    # Move the existing ordinary compass enum onto the builtin's spelling.
    # An actor test copied into this scope would instead read the compass.
    candidate["state"]["active_player"] = candidate["state"].pop("breeze")
    old["actions"][0].pop("actors")
    candidate["actions"][0].pop("actors")
    candidate["actions"][0]["guard"] = "tokens < 3"
    candidate.pop("outcomes")
    old.pop("outcomes")
    alignment = names()
    alignment["fields"]["wind"] = "active_player"
    req = reference_request(alignment=alignment)
    assert (
        verify_semantic(model(candidate), req, reference=model(old)).status
        == "CONFIRMED"
    )
    report = repair_semantic(model(candidate), req, reference=model(old))
    assert not report.candidates


def test_sparse_setup_keeps_a_candidate_override_absent_from_the_reference_setup():
    old, candidate = vocabulary(False), vocabulary(True)
    for data in (old, candidate):
        data["state"]["sticker"] = {"type": "int", "min": 0, "max": 3, "initial": 0}
    candidate["setup"]["left"]["state"] = {"seal": 3, "sticker": 2}
    req = reference_request(
        alignment=names(),
        reference_policy={"required": ["state.marker"], "allowed": ["state.sticker"]},
    )
    result = repair_semantic(model(candidate), req, reference=model(old))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert len(patch.edits) == 1 and patch.edits[0].path == (
        "setup",
        "left",
        "state",
        "seal",
    )
    assert yaml.safe_load(patch.source)["setup"]["left"]["state"] == {
        "seal": 1,
        "sticker": 2,
    }


def test_a_missing_override_restores_the_reference_default_and_protects_other_seats():
    old, candidate = vocabulary(False), vocabulary(True)
    del old["setup"]["east"]["state"]["marker"]
    candidate["setup"]["left"]["state"]["seal"] = 3
    candidate["setup"]["right"] = {"contribution": {"stock": 4}}
    req = reference_request(
        alignment=names(),
        reference_policy={
            "required": ["state.marker"],
            "allowed": ["contribution.work"],
        },
    )
    result = repair_semantic(model(candidate), req, reference=model(old))
    assert result.status == "CANDIDATES"
    changed = yaml.safe_load(result.candidates[0].source)
    assert changed["setup"]["left"]["state"]["seal"] == 0
    assert changed["setup"]["right"]["contribution"]["stock"] == 4


def test_global_reward_and_renamed_contribution_initial_values_are_executable_edits():
    old, candidate = vocabulary(False), vocabulary(True)
    old["reward"]["initial"] = 2
    old["contribution"]["work"]["initial"] = 2
    request = reference_request(alignment=names())
    result = repair_semantic(model(candidate), request, reference=model(old))
    assert result.status == "CANDIDATES"
    patch = result.candidates[0]
    assert {e.path for e in patch.edits} == {
        ("reward", "initial"),
        ("contribution", "stock", "initial"),
    }
    e = Engine(compile_model(patch.source))
    assert e.snapshot(e.initial, "right")["contribution"]["stock"] == 2
    assert e.snapshot(e.initial, "left")["contribution"]["stock"] == 1


def test_dynamic_actor_comparison_tracks_the_current_holder_without_renaming_raw_enum_values():
    old, candidate = vocabulary(False), vocabulary(True)
    for data in (old, candidate):
        del data["actions"][0]["actors"]
    old["actions"][0]["guard"] = "active_player == wind"
    old["actions"][0]["effects"].append({"set": "wind", "value": "'west'"})
    candidate["actions"][0]["guard"] = True
    candidate["actions"][0]["effects"].append({"set": "breeze", "value": "'west'"})
    q = reference_request(alignment=names())
    result = repair_semantic(model(candidate), q, reference=model(old))
    assert result.status == "CANDIDATES"
    e = Engine(compile_model(result.candidates[0].source))
    sequence = [
        Move(a, "record", (("paid", False),))
        for a in ["right", "left", "left", "right"]
    ]
    steps = e.replay(sequence).steps
    assert [s.allowed for s in steps] == [False, True, False, True]
    assert e.snapshot(steps[-1].after, "right")["state"]["breeze"] == "west"


def test_new_setup_inserts_only_required_observations():
    old, candidate = vocabulary(False), vocabulary(True)
    del candidate["setup"]
    request = reference_request(
        alignment=names(),
        reference_policy={
            "required": ["state.marker"],
            "allowed": ["contribution.work"],
        },
    )
    result = repair_semantic(model(candidate), request, reference=model(old))
    assert result.status == "CANDIDATES"
    fixed = Engine(compile_model(result.candidates[0].source))
    view = fixed.snapshot(fixed.initial, "left")
    assert view["state"]["seal"] == 1 and view["contribution"]["stock"] == 0

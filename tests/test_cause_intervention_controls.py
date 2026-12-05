"""Independent small games for retaining normal plays and existing obligations."""

from __future__ import annotations

from typing import Any

import pytest
import yaml
from rulebreak.dsl.compiler import Compiled, compile_model
from rulebreak.engine import Engine, Move
from rulebreak.verify.board_types import BoardMove
from rulebreak.verify.cause_analysis import analyze_causes
from rulebreak.verify.cause_preservation import _active
from rulebreak.verify.semantic_checks import Checks
from rulebreak.verify.semantic_types import SemanticProperty, SemanticRequest
from rulebreak.verify.semantic_v2 import semantic_trace


def _garden(actions: list[dict[str, Any]], duties: list[dict[str, Any]]) -> Compiled:
    control = {"id": "shade", "effects": [{"set": "shaded", "value": "not shaded"}]}
    tree = {
        "schema_version": 1,
        "id": "Garden",
        "actors": ["player"],
        "state": {
            k: {"type": "bool", "initial": False}
            for k in ("ready", "ink", "tag", "shaded")
        },
        "reward": {"min": 0, "max": 1, "initial": 0},
        "contribution": {"visits": {"min": 0, "max": 1, "initial": 0}},
        "actions": [*actions, control],
        "normal_actions": ["shade"],
        "obligations": duties,
    }
    return compile_model(yaml.safe_dump(tree, sort_keys=False))


def _duty(action: str, expect: str) -> SemanticRequest:
    return SemanticRequest(
        mode="intent",
        properties=[
            SemanticProperty(
                id="required_mark", kind="transition", action=action, expect=expect
            )
        ],
    )


def test_upstream_copy_rechecks_from_other_reachable_positions() -> None:
    model = _garden(
        [
            {
                "id": "plant",
                "effects": [
                    {"set": "ink", "value": False},
                    {"set": "ready", "value": True},
                ],
            },
            {
                "id": "record",
                "guard": "ready",
                "effects": [{"set": "tag", "value": "ink"}],
            },
        ],
        [
            {
                "kind": "transition",
                "id": "copy",
                "action": "record",
                "expect": "post_tag == pre_ink",
            }
        ],
    )
    request = _duty("record", "post_tag")
    witness = semantic_trace(
        model,
        request,
        [BoardMove(actor="player", action=s) for s in ("plant", "record")],
    )
    assert witness
    answer = analyze_causes(model, request, witness)
    assert answer.complete
    assert [[site.path for site in group] for group in answer.minimal_sets] == [
        [["actions", 0, "effects", 0, "value"]]
    ]
    assert (
        answer.protected_checked == 0
        and answer.interventions[0].protected_scenarios > 0
    )
    assert [m.action for m in answer.predecessors] == ["plant"]


def test_forged_value_is_rejected_before_interventions() -> None:
    model = _garden([{"id": "record", "effects": [{"set": "tag", "value": False}]}], [])
    request = _duty("record", "post_tag")
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness
    result = analyze_causes(
        model, request, witness.model_copy(update={"actual": "forged"})
    )
    assert (
        not result.complete
        and not result.minimal_sets
        and not result.interventions_tested
    )


@pytest.mark.parametrize(
    "duty",
    [
        {"kind": "invariant", "id": "existing", "when": "not tag", "expect": True},
        {
            "kind": "response",
            "id": "existing",
            "when": True,
            "expect": True,
            "exempt_when": "tag",
            "within": 2,
        },
    ],
)
def test_existing_model_precondition_and_response_exemption_stay_exercised(
    duty: dict[str, Any],
) -> None:
    model = _garden(
        [{"id": "record", "effects": [{"set": "tag", "value": False}]}], [duty]
    )
    request = _duty("record", "post_tag")
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness
    answer = analyze_causes(model, request, witness)
    assert answer.interventions_tested and not answer.minimal_sets


def test_pending_response_preserves_exemption_after_trigger_ends() -> None:
    duty = {
        "kind": "response",
        "id": "existing",
        "when": "ready",
        "expect": "ink",
        "exempt_when": "tag",
        "within": 3,
    }
    begin = {"id": "begin", "effects": [{"set": "ready", "value": True}]}

    def model(tag: bool) -> Engine:
        return Engine(
            _garden(
                [
                    begin,
                    {
                        "id": "record",
                        "effects": [
                            {"set": "ready", "value": False},
                            {"set": "tag", "value": tag},
                        ],
                    },
                ],
                [duty],
            )
        )

    old, new = model(False), model(True)
    request = _duty("record", "post_tag")
    checks = Checks(old, request)
    slots = list(checks.initial_slots)
    checks.state(old.initial, slots, None)
    moves = (Move("player", "begin"), Move("player", "record"))
    a, b = old.replay(moves).steps, new.replay(moves).steps
    checks.edge(a[0], slots)
    checks.state(a[0].after, slots, a[0].move)
    assert not _active(old, new, checks, a[1], b[1], tuple(slots))
    assert _active(old, new, checks, a[1], b[1], checks.initial_slots)


def test_cutoff_keeps_only_interventions_already_verified(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from rulebreak.verify import cause_analysis

    model = _garden(
        [
            {
                "id": "record",
                "effects": [
                    {"set": "tag", "value": False},
                    {"set": "ink", "value": False},
                ],
            }
        ],
        [],
    )
    request = _duty("record", "post_tag or post_ink")
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness
    cancelled = analyze_causes(model, request, witness, cancelled=lambda: True)
    assert not cancelled.complete and not cancelled.interventions_tested
    monkeypatch.setattr(cause_analysis, "MAX_INTERVENTIONS", 1)
    partial = analyze_causes(model, request, witness)
    assert (
        partial.candidates
        and not partial.complete
        and len(partial.minimal_sets) == len(partial.interventions) == 1
        and partial.minimal_sets[0][0].path == partial.interventions[0].edits[0].path
        and partial.interventions[0].protected_scenarios == 2
    )
    assert "intervention_limit" in partial.scope


def test_permission_cannot_erase_action_and_preserves_scoped_choices() -> None:
    action = {
        "id": "record",
        "guard": True,
        "params": {"seat": {"type": "bool", "initial": False}},
        "effects": [{"set": "tag", "value": True}],
    }
    model = _garden([action], [])
    move = BoardMove(actor="player", action="record", params={"seat": False})
    examples: tuple[tuple[bool | str, bool], ...] = ((True, False), ("not seat", True))
    for when, valid in examples:
        request = SemanticRequest(
            mode="intent",
            properties=[
                SemanticProperty(
                    id="seat_gate",
                    kind="permission",
                    action="record",
                    when=when,
                    expect=False,
                )
            ],
        )
        witness = semantic_trace(model, request, [move])
        assert witness
        result = analyze_causes(model, request, witness)
        assert bool(result.minimal_sets) is valid


def test_noop_and_denial_alone_cannot_certify_a_normal_scenario() -> None:
    from rulebreak.patch.scenarios import GoldenCase

    tree = _garden(
        [{"id": "record", "effects": [{"set": "tag", "value": False}]}], []
    ).model.model_dump(by_alias=True, exclude_none=True)
    tree["actions"][-1].update(guard=False)
    model = compile_model(yaml.safe_dump(tree))
    request = _duty("record", "post_tag")
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness

    def case(allowed: bool) -> GoldenCase:
        return GoldenCase(
            "shade_entry",
            "player",
            (Move("player", "shade"),),
            (allowed,),
            0,
            (("visits", 0),),
            (),
        )

    denied = analyze_causes(model, request, witness, (case(False),))
    assert denied.protected_checked == 1 and not denied.minimal_sets
    invalid = analyze_causes(model, request, witness, (case(True),))
    assert invalid.protected_checked == 1 and not invalid.interventions_tested


@pytest.mark.parametrize(
    "target,values,duty,expected",
    [
        (
            "signal",
            {"type": "int", "min": -9, "max": 9, "initial": 0},
            "post_signal == 6",
            True,
        ),
        (
            "signal",
            {"type": "int", "min": 0, "max": 1000, "initial": 0},
            "post_signal == 64",
            True,
        ),
        (
            "signal",
            {"type": "int", "min": 0, "max": 1000, "initial": 0},
            "post_signal > 63",
            False,
        ),
        (
            "color",
            {"type": "enum", "values": ["cobalt", "ochre"], "initial": "cobalt"},
            "post_color == 'ochre'",
            True,
        ),
    ],
)
def test_finite_domains_and_explicit_domain_cutoff(
    target: str, values: dict[str, Any], duty: str, expected: bool
) -> None:
    tree = _garden([{"id": "record", "effects": []}], []).model.model_dump(
        by_alias=True, exclude_none=True
    )
    tree["state"][target] = values
    model = compile_model(yaml.safe_dump(tree))
    request = _duty("record", duty)
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness
    result = analyze_causes(model, request, witness)
    assert bool(result.minimal_sets) is expected
    if expected:
        assert result.minimal_sets[0][0].path == ["actions", 0, "effects"]
        assert result.interventions[0].edits[0].after
    if values.get("max") == 1000:
        assert not result.complete and "value_domain_limit" in result.scope


@pytest.mark.parametrize("postcondition", ["post_reward == 1", "post_visits == 1"])
def test_missing_ledger_effect_restores_a_single_accepted_choice(
    postcondition: str,
) -> None:
    model = _garden(
        [
            {
                "id": "record",
                "guard": "not ready",
                "effects": [{"set": "ready", "value": True}],
            }
        ],
        [],
    )
    request = _duty("record", postcondition)
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness
    result = analyze_causes(model, request, witness)
    assert result.complete
    assert result.interventions[0].edits[0].path == ["actions", 0, "effects", 1]


def test_permission_guard_only_denies_the_selected_actor_and_argument() -> None:
    from rulebreak.patch.scenarios import GoldenCase

    action = {
        "id": "record",
        "guard": True,
        "params": {"front": {"type": "bool", "initial": False}},
        "effects": [{"set": "tag", "value": True}],
    }
    tree = _garden([action], []).model.model_dump(by_alias=True, exclude_none=True)
    tree["actors"] = ["one", "two"]
    model = compile_model(yaml.safe_dump(tree))
    request = SemanticRequest(
        mode="intent",
        properties=[
            SemanticProperty(
                id="seat_gate",
                kind="permission",
                action="record",
                actor="one",
                params={"front": True},
                expect=False,
            ),
        ],
    )
    witness = semantic_trace(
        model,
        request,
        [BoardMove(actor="one", action="record", params={"front": True})],
    )
    assert witness

    def golden(actor: str, front: bool) -> GoldenCase:
        return GoldenCase(
            actor,
            actor,
            (Move(actor, "record", (("front", front),)),),
            (True,),
            0,
            (("visits", 0),),
            (("tag", True),),
        )

    result = analyze_causes(
        model, request, witness, (golden("two", True), golden("one", False))
    )
    assert result.protected_checked == 2 and result.complete
    assert [g[0].path for g in result.minimal_sets] == [["actions", 0, "guard"]]


def test_selected_outcomes_in_supplied_replays_observe_each_concrete_edit() -> None:
    from rulebreak.patch.scenarios import GoldenCase

    model = _garden(
        [
            {
                "id": "record",
                "effects": [
                    {"set": "ink", "value": False},
                    {"set": "tag", "value": False},
                ],
            }
        ],
        [],
    )
    request = _duty("record", "post_ink or post_tag")
    witness = semantic_trace(
        model, request, [BoardMove(actor="player", action="record")]
    )
    assert witness

    def keep(name: str) -> GoldenCase:
        return GoldenCase(
            name,
            "player",
            (Move("player", "record"),),
            (True,),
            0,
            (("visits", 0),),
            ((name, False),),
        )

    one = analyze_causes(model, request, witness, (keep("ink"),))
    assert [g[0].path for g in one.minimal_sets] == [
        ["actions", 0, "effects", 1, "value"]
    ]
    both = analyze_causes(model, request, witness, (keep("ink"), keep("tag")))
    assert both.protected_checked == 2 and both.candidates and not both.minimal_sets

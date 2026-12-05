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

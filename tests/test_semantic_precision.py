"""Small paired controls and violations for the verifier's binding boundaries."""

import pytest
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
from test_semantic_v2 import game, req


@pytest.mark.parametrize("mode", ["rules", "intent"])
@pytest.mark.parametrize("actor,other", [("first", "second"), ("second", "first")])
@pytest.mark.parametrize("scoped", [False, True])
def test_global_resource_condition_reads_actor_and_scoped_condition_reads_choice(
    actor, other, mode, scoped
):
    # Only moves naming the other seat are accepted.
    action = {
        "id": "take",
        "actors": [actor],
        "params": {
            "active_player": {
                "type": "enum",
                "values": ["first", "second"],
                "initial": other,
            }
        },
        "guard": f"active_player == '{other}'",
        "effects": [{"add_reward": 1}],
    }
    prop = {
        "id": "supply",
        "kind": "resource_growth",
        "when": "active_player == 'first'",
        "fields": ["reward"],
        **({"action": "take"} if scoped else {}),
    }
    model = game([action], obligations=[prop] if mode == "rules" else [])
    request = req() if mode == "rules" else req(prop)
    result = verify_semantic(model, request)
    if (other if scoped else actor) == "first":
        assert result.status == "CONFIRMED"
        assert result.witness.moves[0].actor == actor
        assert replay_semantic_witness(model, request, result.witness)
    else:
        assert result.reason == "unexercised_property" and not result.findings


@pytest.mark.parametrize(
    "policy",
    [
        {"required": ["*"]},
        {"required": ["terminal", "permission"]},
        {"required": ["*"], "allowed": ["state.switch"]},
    ],
)
def test_reference_links_only_decision_inputs_and_keeps_required_witnesses(policy):
    fields = {
        name: {"type": "bool", "scope": "shared", "initial": False}
        for name in ("switch", "paint")
    }

    def edition(flip):
        return game(
            [
                {
                    "id": "press",
                    "effects": [
                        {"set": "paint", "value": flip},
                        {"set": "switch", "value": flip},
                    ],
                }
            ],
            fields,
            terminal="switch",
        )

    candidate, reference = edition(True), edition(False)
    q = SemanticRequest(mode="reference", reference_policy=policy)
    result = verify_semantic(candidate, q, reference=reference)
    if policy == {"required": ["*"]}:
        assert set(result.dependent_observations) == {
            "terminal[first]",
            "terminal[second]",
            "permission[first.press]",
            "permission[second.press]",
        }
        assert all(
            inputs == ["state.switch"]
            for inputs in result.dependent_observations.values()
        )
    else:
        decisions = [
            i
            for i, w in enumerate(result.findings)
            if w.kind in {"terminal", "permission"}
        ]
        assert {result.findings[i].kind for i in decisions} == {
            "terminal",
            "permission",
        }
        assert all(
            result.reference_context[i] == {"state.switch": 1} for i in decisions
        )
        for i in decisions:
            w = result.findings[i]
            assert w.certainty == "CONFIRMED"
            assert replay_semantic_witness(candidate, q, w, reference=reference)


@pytest.mark.parametrize("initial", [0, 1])
def test_unscoped_resource_balance_reads_real_field_named_pre_x(initial):
    field = {"type": "int", "scope": "shared", "min": 0, "max": 1}
    model = game(
        [{"id": "bank", "effects": [{"add_reward": 1}]}],
        {
            "x": {**field, "initial": 1 - initial},
            "pre_x": {**field, "initial": initial},
        },
    )
    request = req(
        {
            "id": "flow",
            "kind": "resource_conservation",
            "fields": ["reward"],
            "balance": "pre_x",
        }
    )
    result = verify_semantic(model, request)
    if initial:
        assert result.status == "PROVEN"
    else:
        assert (result.witness.expected, result.witness.actual) == (0, 1)
        assert replay_semantic_witness(model, request, result.witness)


def test_incompatible_required_projection_keeps_both_decisions_replayable():
    def edition(value):
        fields = {
            "x": {"type": "bool", "scope": "shared", "initial": bool(value)},
            "paint": {
                "type": "int",
                "scope": "shared",
                "min": value,
                "initial": value,
                "max": value,
            },
        }
        return game([{"id": "idle", "effects": []}], fields, terminal="x")

    candidate, reference = edition(1), edition(0)
    q = SemanticRequest(mode="reference", reference_policy={"required": ["*"]})
    r = verify_semantic(candidate, q, reference=reference)
    assert sorted(w.kind for w in r.findings) == [
        "permission",
        "permission",
        "state",
        "state",
        "terminal",
    ]
    assert all(
        replay_semantic_witness(candidate, q, w, reference=reference)
        for w in r.findings
    )
    assert [ctx for ctx in r.reference_context if ctx] == [{"state.x": 0}] * 3


def test_alternative_inputs_for_the_same_guard_replay_without_other_search_branches():
    fields = {
        k: {"type": "bool", "scope": "shared", "initial": False}
        for k in ("a", "b", "done")
    }

    def edition(candidate):
        return game(
            [
                *[
                    {
                        "id": "open_" + k,
                        "guard": "not done",
                        "effects": [
                            {"set": k, "value": candidate},
                            {"set": "done", "value": True},
                        ],
                    }
                    for k in ("a", "b")
                ],
                {"id": "use", "guard": "a or b", "effects": []},
            ],
            fields,
        )

    candidate, reference = edition(True), edition(False)
    q = SemanticRequest(mode="reference", reference_policy={"required": ["*"]})
    r = verify_semantic(candidate, q, reference=reference)
    decisions = [w for w in r.findings if w.kind == "permission"]
    assert {w.actor for w in decisions} == {"first", "second"}
    for i, w in enumerate(r.findings):
        if w.kind == "permission":
            assert r.reference_context[i] == {"state." + w.moves[0].action[-1]: 1}
        assert replay_semantic_witness(candidate, q, w, reference=reference)


def test_permitted_edition_change_alone_never_confirms_or_explains_a_defect():
    def edition(value):
        return game([{"id": "press", "effects": [{"set": "x", "value": value}]}])

    candidate, reference = edition(1), edition(0)
    q = SemanticRequest(
        mode="reference", reference_policy={"required": ["*"], "allowed": ["state.x"]}
    )
    r = verify_semantic(candidate, q, reference=reference)
    assert r.status == "PROVEN" and not r.reference_context and not r.findings
    r = verify_semantic(
        candidate, SemanticRequest(mode="reference"), reference=reference
    )
    assert [w.certainty for w in r.findings] == [
        "NEEDS_INTENT"
    ] and not r.reference_context


@pytest.mark.parametrize("applicable", [True, False])
def test_missing_action_arguments_select_attempt_but_cannot_override_state(applicable):
    model = game([{"id": "wait", "effects": []}])
    request = req(
        {
            "id": "missing",
            "kind": "permission",
            "action": "absent",
            "params": {"x": 1, "pre_x": 2},
            "when": "x == 0 and pre_x == 0" if applicable else "x == 1",
            "expect": True,
        }
    )
    result = verify_semantic(model, request)
    if applicable:
        assert result.status == "CONFIRMED"
        w = result.witness
        assert w.moves[-1].params == {"x": 1, "pre_x": 2}
        assert w.trace[-1].reason == "UNKNOWN_ACTION" and w.observed["x"] == 0
        assert replay_semantic_witness(model, request, w)
    else:
        assert result.reason == "unexercised_property" and not result.findings

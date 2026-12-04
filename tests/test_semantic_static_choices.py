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


def test_a_conditionally_written_selector_is_not_constant():
    bit = {"type": "int", "min": 0, "max": 1, "initial": 0}
    model = game(
        [
            {"id": "open", "effects": [{"set": "slot", "value": 1, "if": "x == 0"}]},
            {
                "id": "take",
                "params": {"pin": dict(bit)},
                "guard": "pin == slot and pin == 1",
                "effects": [{"set": "x", "value": 1}],
            },
        ],
        actors=["p"],
        state={"slot": dict(bit), "x": dict(bit)},
        invariants=["x == 0"],
    )
    r = verify_semantic(model, req())
    assert [m.action for m in r.witness.moves] == ["open", "take"]
    assert replay_semantic_witness(model, req(), r.witness)


def test_short_circuit_order_preserves_guard_and_terminal_errors():
    overflow = "(2147483647 + seat) > 0"
    false = "pick != pick"
    failed = verify_semantic(selector(f"{overflow} and {false}"), req())
    assert failed.search_extent == "evaluation_error" and "32-bit" in failed.reason
    shorted = verify_semantic(selector(f"{false} and {overflow}"), req())
    assert shorted.status == "PROVEN"
    terminal = verify_semantic(selector(false, terminal=overflow), req())
    assert terminal.search_extent == "evaluation_error" and "32-bit" in terminal.reason


def test_search_does_not_specialize_choices_without_expansion(monkeypatch):
    from rulebreak.verify.semantic_checks import Checks

    def unexpected(*args):
        raise AssertionError("no position needs expansion")

    monkeypatch.setattr(Checks, "search_choices", unexpected)
    assert verify_semantic(selector(), req(bounds={"depth": 0})).transitions == 0
    result = verify_semantic(
        selector(), req({"id": "impossible", "kind": "invariant", "expect": False})
    )
    assert result.status == "CONFIRMED" and result.transitions == 0


def test_each_players_fixed_field_uses_their_setup():
    model = game(
        [
            {
                "id": "visit",
                "params": {"site": {"type": "int", "min": 0, "max": 1, "initial": 0}},
                "guard": "site == home",
                "effects": [{"add_reward": 1}],
            }
        ],
        state={"home": {"type": "int", "min": 0, "max": 1, "initial": 0}},
        setup={"second": {"state": {"home": 1}}},
    )
    for actor, site in [("first", 0), ("second", 1)]:
        q = req(
            {"id": "cap", "kind": "invariant", "actor": actor, "expect": "reward == 0"},
            bounds={"transitions": 2},
        )
        r = verify_semantic(model, q)
        assert r.witness.actor == actor and r.witness.moves[-1].params == {"site": site}
        assert replay_semantic_witness(model, q, r.witness)


def test_edition_keeps_bindings_live_on_the_other_side():
    closed, allowed = selector("pick != pick"), selector("pick == 0")
    from rulebreak.verify.semantic_v2 import SemanticRequest

    request = SemanticRequest(
        mode="reference", reference_policy={"required": ["permission"]}
    )
    result = verify_semantic(closed, request, reference=allowed)
    assert result.witness.kind == "permission" and not result.witness.actual
    assert replay_semantic_witness(closed, request, result.witness, reference=allowed)

"""Sidecar evidence is replayable without granting a new edition obligation."""

import pytest
import yaml
from pydantic import ValidationError
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify import semantic_v2
from rulebreak.verify.semantic_types import SemanticRequest


def game(actions, fields, **extra):
    return compile_model(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "table",
                "actors": ["player"],
                "state": {
                    k: {"type": "int", "min": 0, "max": 5, "initial": v}
                    for k, v in fields.items()
                },
                "reward": {"min": 0, "initial": 0, "max": 10},
                "actions": actions,
                "normal_actions": [],
                "contribution": {"visits": {"min": 0, "max": 5, "initial": 0}},
                **extra,
            }
        )
    )


def compare(c, r, mode="focused", **contract):
    req = SemanticRequest.model_validate(
        {
            "mode": "reference",
            "state_observation_mode": mode,
            **contract,
        }
    )
    return semantic_v2.verify_semantic(c, req, reference=r)


def assign(action, field, value, **kw):
    return {"id": action, "effects": [{"set": field, "value": value}], **kw}


def test_renamed_field_replays_on_one_sided_move_and_honors_permission_exception():
    r = game(
        [assign("remove", "left", 1, guard="right < 2 and left > 0")],
        {"left": 2, "right": 2},
    )
    c = game([assign("take", "stock", 1)], {"stock": 2, "right": 2})
    kw = {"alignment": {"fields": {"left": "stock"}, "actions": {"remove": "take"}}}
    off = compare(c, r, "off", **kw)
    result = compare(c, r, **kw)
    (o,) = result.state_observations
    assert (o.field, o.candidate_field, o.reference_before, o.candidate_before) == (
        "left",
        "stock",
        2,
        2,
    )
    assert (o.reference_after, o.candidate_after, o.context) == (2, 1, {"right": 2})
    assert [m.action for m in o.moves] == ["take"]
    assert [m.action for m in o.reference_moves] == ["remove"]
    assert (o.reference_allowed, o.candidate_allowed) == (False, True)
    assert result.model_dump(exclude={"state_observations"}) == off.model_dump()
    assert result.status == "NEEDS_INTENT"
    for mode in ("all", "focused"):
        for exception in ("state.left", "permission"):
            assert not compare(
                c, r, mode, reference_policy={"allowed": [exception]}, **kw
            ).state_observations
    assert (
        compare(c, r, reference_policy={"required": ["permission"]}, **kw).status
        == "CONFIRMED"
    )


def test_short_circuited_finish_read_and_scoring_on_a_later_prefix():
    def model(n):
        return game(
            [
                assign("place", "stones", n, guard="stones == 0"),
                {
                    "id": "count",
                    "guard": "stones > 0",
                    "effects": [{"add_reward": "stones"}],
                },
            ],
            {"stones": 0, "gate": 0},
            terminal="gate == 1 and stones == 4",
        )

    r, c = model(1), model(2)
    (o,) = compare(c, r).state_observations
    assert o.read_by == ["reward"]
    assert [m.action for m in o.moves] == ["place"]
    assert [m.action for m in o.read_moves] == ["place", "count"]
    assert o.reference_read_moves == o.read_moves
    result = compare(c, r, reference_policy={"required": ["state.stones"]})
    assert result.status == "CONFIRMED" and not result.state_observations


def test_renamed_ledger_has_one_aligned_consumer():
    def make(value, ledger):
        return game(
            [
                assign("write", "n", value),
                {
                    "id": "tally",
                    "effects": [{"add_contribution": ledger, "value": "n"}],
                },
            ],
            {"n": 0},
            contribution={ledger: {"min": 0, "max": 5, "initial": 0}},
        )

    result = compare(
        make(2, "tokens"), make(1, "tally"), alignment={"fields": {"tally": "tokens"}}
    )
    assert result.state_observations[0].read_by == ["contribution.tally"]


def test_initial_only_diff_has_one_sample_and_no_focused_claim():
    r = game([assign("advance", "y", 1)], {"x": 0, "y": 0})
    c = game([assign("advance", "y", 1)], {"x": 1, "y": 0})
    assert not compare(c, r).state_observations
    (o,) = compare(c, r, "all").state_observations
    assert (
        o.basis,
        o.moves,
        o.candidate_before,
        o.reference_after,
        o.candidate_allowed,
    ) == ("initial", [], 1, 0, None)
    with pytest.raises(ValidationError):
        SemanticRequest(mode="rules", state_observation_mode="focused")


def test_expired_optional_processing_cannot_change_any_primary_witness(monkeypatch):
    r = game([assign("choose", "n", 1, guard="n == 4")], {"n": 0})
    c = game([assign("choose", "n", 1)], {"n": 0})
    contract = {"reference_policy": {"required": ["permission"]}}
    expected = compare(c, r, "off", **contract).model_dump()
    assert expected["status"] == "CONFIRMED"
    now = [0.0]
    monkeypatch.setattr(semantic_v2, "monotonic", lambda: now[0])
    real = semantic_v2.StateObserver.inspect

    def slow(self, *args, **kw):
        now[0] += 10
        return real(self, *args, **kw)

    monkeypatch.setattr(semantic_v2.StateObserver, "inspect", slow)
    result = compare(c, r, **contract)
    assert (
        result.model_dump(exclude={"state_observations", "state_observation_limits"})
        == expected
    )
    assert result.state_observation_limits == ["timeout"]


def test_state_budget_keeps_already_attempted_split_edge():
    r = game([assign("flip", "n", 1, guard=False)], {"n": 0})
    c = game([assign("flip", "n", 1)], {"n": 0})
    result = compare(c, r, bounds={"states": 1, "transitions": 1, "depth": 1})
    assert (result.states, result.transitions) == (1, 1)
    assert result.state_observations[0].candidate_after == 1


def test_outcome_and_terminal_reads_at_divergence_use_the_same_recorded_word():
    def model(value):
        return game(
            [assign("move", "position", value)],
            {"position": 0},
            terminal="position == 5",
            outcomes=[
                {"id": "crossing", "when": "position == 2", "result": "win"},
            ],
        )

    result = compare(model(2), model(1))
    (item,) = result.state_observations
    assert item.read_by == ["outcome", "terminal"]
    assert (
        item.moves
        == item.reference_moves
        == item.read_moves
        == item.reference_read_moves
    )
    assert [move.action for move in item.moves] == ["move"]


@pytest.mark.parametrize(
    "cap,tag", [("REPORT_LIMIT", "report_limit"), ("SITE_LIMIT", "site_limit")]
)
def test_optional_truncation_is_separate_from_contract_extent(monkeypatch, cap, tag):
    from rulebreak.verify import state_observations

    def pair(value):
        return game(
            [
                {
                    "id": "play",
                    "effects": [
                        {"set": "count", "value": value},
                        {"set": "stock", "value": value},
                    ],
                }
            ],
            {"count": 0, "stock": 0},
        )

    c, r = pair(2), pair(1)
    baseline = compare(c, r, "off")
    monkeypatch.setattr(state_observations, cap, 1)
    result = compare(c, r)
    assert len(result.state_observations) == 1
    assert result.state_observation_limits == [tag]
    assert result.findings == baseline.findings
    assert (result.status, result.reason, result.search_extent) == (
        baseline.status,
        baseline.reason,
        baseline.search_extent,
    )


def test_search_releases_prior_steps_before_the_first_required_difference(monkeypatch):
    import weakref

    from rulebreak.engine import Engine, Step

    class TrackedStep(Step):
        pass

    # A row of admitted no-ops precedes the only required permission split.
    # Sample live candidate steps at that split, before its proof or optional reads.
    actions = [assign(f"keep{i}", "x", "x") for i in range(8)]
    c = game([*actions, assign("split", "x", 1)], {"x": 0})
    r = game([*actions, assign("split", "x", 1, guard=False)], {"x": 0})
    original = Engine.step
    earlier = []
    live_at_split = []

    def track(engine, state, move):
        step = original(engine, state, move)
        if engine.compiled is c and not live_at_split:
            if move.action == "split":
                live_at_split.append(sum(ref() is not None for ref in earlier))
            else:
                step = TrackedStep(
                    step.before,
                    step.after,
                    step.move,
                    step.allowed,
                    step.reason,
                    step.detail,
                    step.guard,
                    step.effects,
                )
                earlier.append(weakref.ref(step))
        return step

    monkeypatch.setattr(Engine, "step", track)
    result = compare(c, r, reference_policy={"required": ["permission"]})
    assert result.witness.property_id == "permission"
    assert len(earlier) == 8 and live_at_split == [0]
    assert [o.field for o in result.state_observations] == ["x"]


@pytest.mark.parametrize("limit, expected", [(1, []), (2, ["n"])])
def test_observations_stop_at_the_last_completed_choice(limit, expected):
    actions = [assign("a", "n", 0), assign("b", "n", 2), assign("c", "z", 2)]
    r = game(
        [assign(k, f, 0) for k, f in [("a", "n"), ("b", "n"), ("c", "z")]],
        {"n": 0, "z": 0},
    )
    c = game(actions, {"n": 0, "z": 0})
    result = compare(c, r, bounds={"transitions": limit})
    assert result.transitions == limit and result.reason == "transition_limit"
    assert [item.field for item in result.state_observations] == expected

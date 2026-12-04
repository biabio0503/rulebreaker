"""Exercise bounded register semantics independently of the translator."""

from collections import deque

import pytest
from rulebreak.drafts.templates import draft_text
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine


@pytest.mark.parametrize(
    ("base", "initial"),
    [
        (
            "Heat ranges from one to seven. Raise heat by three. Lower heat by two. Reject moves outside the range. The game ends when heat is exactly six.",
            "Heat starts at three.",
        ),
        (
            "온도의 범위는 하나부터 일곱까지다. 온도를 셋만큼 높인다. 온도를 둘만큼 낮춘다. 범위를 벗어나는 행동은 할 수 없다. 온도가 정확히 여섯이면 게임이 끝난다.",
            "온도는 셋에서 시작한다.",
        ),
    ],
)
def test_named_register_missing_initial_and_signed_options_match_graph(base, initial):
    missing = draft_text(base)
    assert not missing.candidates and missing.questions
    assert len(missing.clarification_clauses) == 7
    source = base + "\n" + initial
    draft = draft_text(source)
    assert len(draft.candidates) == 1, draft.message
    c = draft.candidates[0]
    assert any(source[m.start : m.end] == initial.rstrip(".") for m in c.mapping)
    e = Engine(compile_model(c.source))
    todo = deque([(3, e.initial)])
    seen = set()
    while todo:
        x, state = todo.popleft()
        if x in seen:
            continue
        seen.add(x)
        assert e.terminal(state, "p1") == (x == 6)
        outcomes = []
        for move in e.moves:
            step = e.step(state, move)
            if step.allowed:
                val = e.snapshot(step.after, "p1")["state"]["level"]
                outcomes.append(val)
                todo.append((val, step.after))
        assert sorted(outcomes) == sorted(
            y for y in (x + 3, x - 2) if x != 6 and 1 <= y <= 7
        )
    assert seen == set(range(1, 8))


def test_missing_boundary_matters_only_when_a_reachable_choice_would_cross_it():
    initial = "Depth ranges from zero to seven. Depth starts at two. Increase it by one. The game ends when depth is exactly seven."
    draft = draft_text(initial)
    assert len(draft.candidates) == 1
    ambiguity = initial.replace("by one", "by three")
    result = draft_text(ambiguity)
    assert not result.candidates and len(result.clarification_clauses) == 2
    for selected, expected in zip(result.clarification_clauses, [[], [7]], strict=True):
        choice = draft_text(ambiguity + " " + selected)
        assert len(choice.candidates) == 1
        e = Engine(compile_model(choice.candidates[0].source))
        at_five = next(
            s.after for move in e.moves if (s := e.step(e.initial, move)).allowed
        )
        possible = [
            e.snapshot(s.after, "p1")["state"]["level"]
            for move in e.moves
            if (s := e.step(at_five, move)).allowed
        ]
        assert possible == expected


@pytest.mark.parametrize(
    "extra",
    [
        "Lower a different track by two.",
        "Unless it is winter, lower it by two.",
        "Raise it by two and lose a turn.",
        "Your opponent scores a point.",
    ],
)
def test_register_does_not_swallow_unknown_conditions(extra):
    source = "Heat ranges from 0 to 3. Heat starts at 1. Increase heat by 1. " + extra
    assert not draft_text(source).candidates


@pytest.mark.parametrize(
    ("text", "bounds", "terminal"),
    [
        (
            "Pressure starts at 2. Raise pressure by 2 or 3. The game ends when pressure is at least 7.",
            (2, 9),
            {7, 8, 9},
        ),
        (
            "압력은 2에서 시작한다. 압력을 2 또는 3만큼 높인다. 압력이 7 이상이면 게임이 끝난다.",
            (2, 9),
            {7, 8, 9},
        ),
        (
            "Heat starts at 9. Lower it by 2. The game ends when heat is exactly 1.",
            (1, 9),
            {1},
        ),
    ],
)
def test_unrestricted_transition_closure_derives_storage_bounds_without_imposing_a_rule(
    text, bounds, terminal
):
    draft = draft_text(text)
    assert len(draft.candidates) == 1, draft.message
    model = compile_model(draft.candidates[0].source)
    field = model.model.state["level"]
    assert (field.min, field.max) == bounds
    engine = Engine(model)
    seen = set()
    endings = set()
    todo = [engine.initial]
    while todo:
        st = todo.pop()
        x = engine.snapshot(st, "p1")["state"]["level"]
        if x in seen:
            continue
        seen.add(x)
        if engine.terminal(st, "p1"):
            endings.add(x)
        else:
            for move in engine.moves:
                step = engine.step(st, move)
                assert step.allowed
                todo.append(step.after)
    assert endings == terminal


def test_unbounded_integer_rule_is_not_clipped_at_numeric_search_limit():
    text = "Pressure starts at 2. Raise pressure by 3. The game ends when pressure is exactly 7."
    draft = draft_text(text)
    assert not draft.candidates
    assert draft.questions and "range" in draft.questions[0].lower()

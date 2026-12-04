"""Development rules. The reference transition uses inventory arithmetic, not the compiler."""

from collections import deque

import pytest
from rulebreak.drafts.templates import draft_text
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine


@pytest.mark.parametrize(
    "source",
    [
        (
            "At setup, place four red beads in the oak bowl. At setup, place one red bead in the tin. "
            "From the oak bowl, you may transfer two of them into the tin. "
            "On your turn, from the tin remove one red bead. The game ends when the oak bowl is empty."
        ),
        (
            "준비할 때 나무 그릇에 빨간 구슬 네 개를 놓는다. 준비할 때 통에 빨간 구슬 한 개를 놓는다. "
            "나무 그릇에서 통으로 그중 두 개를 옮긴다. 자기 차례에 통에서 빨간 구슬 한 개를 꺼낸다. "
            "나무 그릇이 비면 게임이 끝난다."
        ),
    ],
)
def test_reordered_named_roles_match_all_reachable_choices(source):
    draft = draft_text(source)
    assert len(draft.candidates) == 1, (draft.message, draft.questions)
    candidate = draft.candidates[0]
    engine = Engine(compile_model(candidate.source))
    seen = set()
    pending = deque([((4, 1), engine.initial)])
    while pending:
        (oak, tin), state = pending.popleft()
        if (oak, tin) in seen:
            continue
        seen.add((oak, tin))
        observed = engine.snapshot(state, "p1")["state"]
        assert (observed["pile_1"], observed["pile_2"]) == (oak, tin)
        assert engine.terminal(state, "p1") == (oak == 0)
        outcomes = []
        for move in engine.moves:
            step = engine.step(state, move)
            if step.allowed:
                result = engine.snapshot(step.after, "p1")["state"]
                pair = (result["pile_1"], result["pile_2"])
                outcomes.append(pair)
                pending.append((pair, step.after))
        assert sorted(outcomes) == sorted(
            ([(oak - 2, tin + 2)] if oak >= 2 else [])
            + ([(oak, tin - 1)] if oak and tin else [])
        )
    assert len(seen) == 10
    assert all(source[m.start : m.end].strip() for m in candidate.mapping)


@pytest.mark.parametrize(
    "source",
    [
        "At setup, place three amber stones in the tray. At setup, place five amber stones in the jar. Remove two of them.",
        "준비할 때 쟁반에 호박돌 세 개를 놓는다. 준비할 때 병에 호박돌 다섯 개를 놓는다. 그중 두 개를 꺼낸다.",
    ],
)
def test_unresolved_source_is_a_designer_choice_with_traceable_effect(source):
    draft = draft_text(source)
    assert not draft.candidates and len(draft.clarification_clauses) == 2
    outcomes = set()
    for answer in draft.clarification_clauses:
        clarified = source + "\n" + answer
        response = draft_text(clarified)
        assert len(response.candidates) == 1, response.message
        suggestion = response.candidates[0]
        assert any(
            clarified[m.start : m.end] == answer.rstrip(".") for m in suggestion.mapping
        )
        engine = Engine(compile_model(suggestion.source))
        assert len(engine.moves) == 1
        step = engine.step(engine.initial, engine.moves[0])
        values = engine.snapshot(step.after, "p1")["state"]
        outcomes.add((values["pile_1"], values["pile_2"]))
    assert outcomes == {(1, 5), (3, 3)}


@pytest.mark.parametrize(
    "action",
    [
        "Unless it is raining, remove one of them.",
        "Move one stone from the jar to there unless the host agrees.",
        "From the jar take two of them and double the balance.",
        "From the jar take half of them.",
        "Each opponent must take one stone from the jar.",
        "Place six stones in the box.",
    ],
)
def test_unrepresented_modifiers_and_setup_outside_setup_context_are_rejected(action):
    source = "At setup, place five stones in the jar. " + action
    assert not draft_text(source).candidates


@pytest.mark.parametrize(
    ("source", "cause", "object_name"),
    [
        (
            "Whenever the Night Watch makes you discard the Silver Key, you are out of this round.",
            "Night Watch",
            "Silver Key",
        ),
        (
            "You are eliminated from the round if you are forced to discard the Silver Key by the Night Watch.",
            "Night Watch",
            "Silver Key",
        ),
        (
            '당신이 "밤 경비대"의 지시로 "은 열쇠"를 버려야 할 때 이번 라운드에서 탈락한다.',
            "밤 경비대",
            "은 열쇠",
        ),
        (
            '이번 라운드에서 탈락한다, "은 열쇠"를 "밤 경비대"의 지시로 버려야 하는 경우.',
            "밤 경비대",
            "은 열쇠",
        ),
    ],
)
def test_forced_event_voice_and_word_order_preserve_both_roles(
    source, cause, object_name
):
    result = draft_text(source)
    assert len(result.candidates) == 1, result.message
    candidate = result.candidates[0]
    engine = Engine(compile_model(candidate.source))
    labels = {
        m.field: source[m.start : m.end]
        for m in candidate.mapping
        if ".labels." in m.field
    }
    assert set(labels.values()) == {cause, object_name}
    for move in engine.moves:
        arguments = dict(move.params)
        step = engine.step(engine.initial, move)
        assert step.allowed
        eliminated = engine.snapshot(step.after, "p1")["state"]["eliminated"]
        assert eliminated == (
            arguments["cause"] == "specified"
            and arguments["card"] == "specified"
            and arguments["forced"]
        )


@pytest.mark.parametrize(
    "source",
    [
        "You are out of this round if you choose to discard the Key near the Night Watch.",
        "You are eliminated from the round if you are forced to discard the Key by the Night Watch except on a tie.",
        "The other player is eliminated from the round if the Night Watch forces you to discard the Key.",
        '"밤 경비대"의 지시로 "은 열쇠"를 버려도 될 때 이번 라운드에서 탈락한다.',
    ],
)
def test_optional_discards_exceptions_and_other_player_do_not_ground_to_self_elimination(
    source,
):
    assert not draft_text(source).candidates


@pytest.mark.parametrize(
    "detail",
    [
        (
            "At setup, put five green tiles in the tray. Take one or two green tiles from the tray. "
            "Whenever you take two green tiles from the tray, gain three points. "
            "The game ends when the tray is empty."
        ),
        (
            "준비할 때 쟁반에 초록 타일 다섯 개를 둔다. 자기 차례에 쟁반에서 초록 타일 한 개 또는 두 개를 꺼낸다. "
            "쟁반에서 초록 타일 두 개를 꺼낼 때마다 3점을 얻는다. 쟁반이 비면 게임이 끝난다."
        ),
    ],
)
def test_resource_action_triggers_rewards_in_the_same_game(detail):
    result = draft_text(detail)
    assert len(result.candidates) == 1, result.message
    candidate = result.candidates[0]
    engine = Engine(compile_model(candidate.source))
    assert any(
        detail[m.start : m.end].strip() and m.field.endswith(".add_reward")
        for m in candidate.mapping
    )
    pending = deque([(5, 0, engine.initial)])
    visited = set()
    while pending:
        stock, score, state = pending.popleft()
        if (stock, score) in visited:
            continue
        visited.add((stock, score))
        assert engine.terminal(state, "p1") == (stock == 0)
        assert engine.snapshot(state, "p1")["reward"] == score
        assert not engine.invariants(state)
        following = []
        for move in engine.moves:
            result = engine.step(state, move)
            if result.allowed:
                after = engine.snapshot(result.after, "p1")
                pair = after["state"]["pile_1"], after["reward"]
                following.append(pair)
                pending.append((*pair, result.after))
        assert sorted(following) == sorted(
            ([(stock - 1, score)] if stock else [])
            + ([(stock - 2, score + 3)] if stock >= 2 else [])
        )


def test_reward_clause_cannot_create_an_undeclared_action():
    source = "The bin holds four stones. Take one stone. Whenever you take two stones from the bin, earn three points."
    result = draft_text(source)
    assert not result.candidates

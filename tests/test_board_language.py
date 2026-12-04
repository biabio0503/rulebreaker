"""Original prose fixtures; expected transitions are specified without the translator."""

import pytest
from rulebreak.drafts.templates import draft_text
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move

TAKE = (
    "공용 창고에는 돌 7개가 있다. 한 번에 돌을 1개 또는 3개 가져간다. "
    "남은 돌보다 많이 가져갈 수 없다. 마지막 돌을 가져가면 게임이 끝난다."
)
TRANSFER = (
    "상자에 구슬 5개가 있다. 주머니에 구슬 1개가 있다. "
    "상자에서 주머니로 구슬 2개를 옮긴다. 주머니에서 상자로 구슬 1개를 옮긴다. "
    "주머니의 구슬은 항상 4개 이하여야 한다. 주머니의 구슬이 5개 이상이면 게임이 끝난다."
)
TRACK = (
    "플레이어 2명이 1번부터 차례대로 행동한다. 말은 0번 칸에서 출발한다. "
    "7번 칸이 도착점이다. 한 번에 2칸 또는 3칸 전진한다. "
    "도착점을 넘는 이동은 할 수 없다. 도착점에 도착한 사람이 승리한다."
)


def translated(text):
    result = draft_text(text)
    assert len(result.candidates) == 1, result.message
    candidate = result.candidates[0]
    model = compile_model(candidate.source)
    assert candidate.sha256 == model.digest
    assert all(text[m.start : m.end].strip() for m in candidate.mapping)
    return Engine(model)


def test_original_removal_prose_has_exact_legal_moves_and_terminal():
    engine = translated(TAKE)
    trace = engine.replay(
        [
            Move("p1", name)
            for name in ["take_3", "take_3", "take_3", "take_1", "take_1"]
        ]
    )
    assert [step.allowed for step in trace.steps] == [True, True, False, True, False]
    assert [
        engine.snapshot(step.after, "p1")["state"]["pile_1"] for step in trace.steps
    ] == [4, 1, 1, 0, 0]
    assert engine.terminal(trace.final, "p1")
    assert not engine.invariants(trace.final)


@pytest.mark.parametrize(
    "source",
    [
        "말은 0번 칸에서 출발한다. 3번 칸이 도착점이다. 한 번에 2칸 전진한다. 도착점에 도달하면 게임이 끝난다.",
        "The piece starts on space zero. Space three is the finish. Advance two spaces per turn. The game ends when a piece reaches the finish.",
    ],
)
def test_user_can_resolve_missing_overshoot_policy_in_either_language(
    legacy_lab, source
):
    client, _ = legacy_lab

    def request(text):
        return client.post("/api/v1/draft", json={"text": text}).json()

    incomplete = request(source)
    assert incomplete["text"] == source and not incomplete["candidates"]
    assert incomplete["questions"] and len(incomplete["clarification_clauses"]) == 2
    endings = []
    for clarification in incomplete["clarification_clauses"]:
        text = source + "\n" + clarification
        complete = request(text)
        assert len(complete["candidates"]) == 1
        assert not complete["clarification_clauses"]
        candidate = complete["candidates"][0]
        assert any(
            text[m["start"] : m["end"]] == clarification.rstrip(".")
            for m in candidate["mapping"]
        )
        engine = Engine(compile_model(candidate["source"]))
        first = engine.step(engine.initial, Move("p1", "advance_2"))
        assert (
            first.allowed
            and engine.snapshot(first.after, "p1")["state"]["position"] == 2
        )
        available = [
            s for m in engine.moves if (s := engine.step(first.after, m)).allowed
        ]
        endings.append(
            [
                (
                    engine.snapshot(s.after, "p1")["state"]["position"],
                    engine.terminal(s.after, "p1"),
                )
                for s in available
            ]
        )
    assert [] in endings and [(3, True)] in endings
    unsupported = request(source + " An unknown game master may override the goal.")
    assert not unsupported["candidates"] and not unsupported["clarification_clauses"]


def test_transfers_compile_independent_upper_bound_as_a_check():
    engine = translated(TRANSFER)
    trace = engine.replay([Move("p1", "move_1_2_2")] * 2)
    assert all(s.allowed for s in trace.steps)
    first, last = (engine.snapshot(s.after, "p1")["state"] for s in trace.steps)
    assert (first["pile_1"], first["pile_2"]) == (3, 3)
    assert (last["pile_1"], last["pile_2"]) == (1, 5)
    assert not engine.invariants(trace.steps[0].after)
    assert engine.invariants(trace.final)
    assert engine.terminal(trace.final, "p1")


def test_exact_track_rejects_wrong_actor_overshoot_and_post_win():
    engine = translated(TRACK)
    moves = [
        ("p2", 3),
        ("p1", 3),
        ("p1", 2),
        ("p2", 2),
        ("p1", 3),
        ("p2", 3),
        ("p1", 2),
        ("p1", 3),
        ("p2", 2),
        ("p1", 2),
    ]
    trace = engine.replay([Move(a, f"advance_{n}_{a}") for a, n in moves])
    assert [s.allowed for s in trace.steps] == [
        False,
        True,
        False,
        True,
        True,
        True,
        False,
        False,
        False,
        False,
    ]
    assert engine.snapshot(trace.final, "p1")["state"]["position"] == 6
    assert engine.snapshot(trace.final, "p2")["state"]["position"] == 5
    winning = engine.replay(
        [
            Move(a, f"advance_{n}_{a}")
            for a, n in [
                ("p1", 2),
                ("p2", 2),
                ("p1", 2),
                ("p2", 2),
                ("p1", 3),
                ("p2", 2),
            ]
        ]
    )
    assert [s.allowed for s in winning.steps] == [True] * 5 + [False]
    assert engine.snapshot(winning.final, "p2")["state"]["winner"] == "p1"
    assert all(engine.terminal(winning.final, a) for a in ("p1", "p2"))


def test_same_rule_in_english_means_same_reachable_transitions():
    english = (
        "The supply contains 7 stones. Take 1 or 3 stones at a time. "
        "You cannot take more stones than remain. The game ends when the last stone is taken."
    )
    a, b = translated(TAKE), translated(english)
    assert a.compiled.digest == b.compiled.digest


@pytest.mark.parametrize(
    "raw,fragment",
    [
        (TAKE + " 밤에는 다시 한 번 행동한다.", "밤에는"),
        (TAKE.replace("돌을 1개", "꽃을 1개"), "꽃"),
        (TRACK.replace("도착점을 넘는 이동은 할 수 없다. ", ""), "도착점"),
        (TRANSFER.replace("주머니에 구슬 1개가 있다. ", ""), "주머니"),
        (TAKE.replace("창고에는 돌 7개", "창고에는 돌 -7개"), "-7"),
        ("2명이 동시에 비밀 카드를 교환한다.", "비밀"),
    ],
)
def test_unknown_terms_and_omitted_information_never_return_partial_models(
    raw, fragment
):
    draft = draft_text(raw)
    assert not draft.candidates
    assert fragment in " ".join([draft.message, *draft.questions])


def test_single_turn_count_limit_and_unmodeled_external_outcome():
    en = "On a turn you may ring the bell up to two times."
    ko = "한 차례에 종을 최대 두 번 울릴 수 있다."
    a, b = translated(en), translated(ko)
    assert a.compiled.digest == b.compiled.digest
    trace = a.replay([Move("p1", "perform")] * 3)
    assert [s.allowed for s in trace.steps] == [True, True, False]
    assert [a.snapshot(s.after, "p1")["state"]["used"] for s in trace.steps] == [
        1,
        2,
        2,
    ]
    assert "결과" in draft_text(ko).message


def test_matching_group_precondition_uses_own_pile_before_the_action():
    text = (
        "You may take three matching tiles only if at least five remain "
        "in that pile before you take them."
    )
    engine = translated(text)
    for left in range(9):
        for right in range(9):
            setup = engine.step(
                engine.initial, Move("p1", "set_context", (("a", left), ("b", right)))
            )
            assert setup.allowed
            for name, n, other in [("a", left, right), ("b", right, left)]:
                step = engine.step(setup.after, Move("p1", "take_" + name))
                assert step.allowed == (n >= 5)
                snap = engine.snapshot(step.after, "p1")["state"]
                assert snap["stock_" + name] == n - (3 if n >= 5 else 0)
                assert snap["stock_" + ("b" if name == "a" else "a")] == other
                assert not engine.invariants(step.after)


def test_sorting_models_equal_smaller_and_larger_without_inventing_tie_order():
    ko = "공개된 타일은 숫자가 작은 것부터 차례로 배치한다."
    en = "Place the revealed tiles in ascending numerical order."
    engine = translated(ko)
    assert translated(en).compiled.digest == engine.compiled.digest
    for a in range(1, 4):
        for b in range(1, 4):
            context = engine.step(
                engine.initial, Move("p1", "set_context", (("a", a), ("b", b)))
            )
            for action, ok in [("place_a", a <= b), ("place_b", b <= a)]:
                first = engine.step(context.after, Move("p1", action))
                assert first.allowed == ok
                if ok:
                    assert not engine.step(first.after, Move("p1", action)).allowed
                    other = "place_b" if action == "place_a" else "place_a"
                    last = engine.step(first.after, Move("p1", other))
                    assert last.allowed and engine.terminal(last.after, "p1")
                    assert not engine.invariants(last.after)


@pytest.mark.parametrize(
    "bad",
    [
        TAKE.replace("1개 또는 3개", "3개까지"),
        TAKE.replace("1개 또는 3개", "1칸 또는 3칸"),
        TRACK.replace("2칸 또는 3칸", "2장 또는 3장"),
        "On a turn you may ring the bell up to two times if the gate is closed.",
    ],
)
def test_underspecified_maximum_or_mixed_units_does_not_change_semantics(bad):
    assert not draft_text(bad).candidates


def test_post_multiplier_bonus_is_outside_multiplication_for_signed_subtotals():
    ko = "수집함에 조각이 다섯 개 이상이면 점수 배수를 적용한 뒤 7점을 더한다."
    en = "A collection with at least five tiles earns seven extra points after applying its score multiplier."
    engine = translated(ko)
    assert engine.compiled.digest == translated(en).compiled.digest
    for total in (-4, 0, 3):
        for factor in (1, 2, 3):
            for count in (4, 5, 6):
                step = engine.step(
                    engine.initial,
                    Move(
                        "p1",
                        "score",
                        (("subtotal", total), ("factor", factor), ("count", count)),
                    ),
                )
                assert step.allowed and step.reward_delta == total * factor + (
                    7 if count >= 5 else 0
                )
                assert not engine.invariants(step.after)
                assert engine.terminal(step.after, "p1")


def test_last_landing_in_own_location_grants_one_usable_extra_turn():
    en = "Take another turn when the last bead lands in your own vault."
    ko = "마지막 구슬이 자기 금고에 들어가면 한 번 더 차례를 갖는다."
    engine = translated(ko)
    assert engine.compiled.digest == translated(en).compiled.digest
    for last in (True, False):
        for target in ("own", "other", "ordinary"):
            landing = engine.step(
                engine.initial, Move("p1", "land", (("last", last), ("target", target)))
            )
            assert landing.allowed
            use = engine.step(landing.after, Move("p1", "use_extra_turn"))
            assert use.allowed == (last and target == "own")
            assert not engine.step(use.after, Move("p1", "use_extra_turn")).allowed
            assert not engine.invariants(use.after)


def test_elimination_requires_the_specified_cause_card_and_coercion():
    en = "If the Keeper forces you to discard the Lantern, you are eliminated from the round."
    ko = "문지기의 효과로 등불을 버리면 그 라운드에서 탈락한다."
    engine = translated(ko)
    assert engine.compiled.digest == translated(en).compiled.digest
    for forced in (True, False):
        for cause in ("specified", "other"):
            for card in ("specified", "other"):
                step = engine.step(
                    engine.initial,
                    Move(
                        "p1",
                        "discard",
                        (("forced", forced), ("cause", cause), ("card", card)),
                    ),
                )
                assert step.allowed
                state = engine.snapshot(step.after, "p1")["state"]
                assert state["discarded"] is True
                assert state["eliminated"] == (
                    forced and cause == "specified" and card == "specified"
                )
                assert not engine.invariants(step.after)


def test_deleting_transport_quantity_causes_real_conservation_witness():
    import yaml

    source = translated(TRANSFER).compiled.model.model_dump(
        by_alias=True, exclude_unset=True
    )
    source["actions"][0]["effects"][1]["value"] = "pile_2 + 1"
    buggy = Engine(compile_model(yaml.safe_dump(source)))
    step = buggy.step(buggy.initial, Move("p1", "move_1_2_2"))
    assert step.allowed
    state = buggy.snapshot(step.after, "p1")["state"]
    assert (state["pile_1"], state["pile_2"]) == (3, 2)
    assert buggy.invariants(step.after)


@pytest.mark.parametrize(
    ("condition", "action", "yes", "no"),
    [
        (
            "the last coin arrives in an opposing harbor",
            "land",
            {"last": True, "target": "other"},
            {"last": True, "target": "own"},
        ),
        (
            "a guardian requires you to discard a torch",
            "discard",
            {"forced": True, "cause": "specified", "card": "specified"},
            {"forced": False, "cause": "specified", "card": "specified"},
        ),
        ("a shelf has at most 2 books", "score", {"count": 2}, {"count": 3}),
    ],
)
@pytest.mark.parametrize(
    ("effect", "observed"),
    [
        ("gain 4 bonus points", "reward"),
        ("take another turn", "extra_available"),
        ("you are eliminated from the round", "eliminated"),
    ],
)
def test_event_and_effect_compose_independently(
    condition, action, yes, no, effect, observed
):
    raw = f"When {condition}, {effect}."
    engine = translated(raw)
    for params, matched in [(yes, True), (no, False)]:
        step = engine.step(engine.initial, Move("p1", action, tuple(params.items())))
        assert step.allowed and not engine.invariants(step.after)
        if observed == "reward":
            assert step.reward_delta == (4 if matched else 0)
        else:
            assert engine.snapshot(step.after, "p1")["state"][observed] is matched
        if observed == "extra_available":
            next_step = engine.step(step.after, Move("p1", "use_extra_turn"))
            assert next_step.allowed is matched


def test_bonus_order_and_boundary_are_observable():
    template = "If a tray contains exactly 3 pieces, add 5 bonus points {} applying the multiplier."
    for order, expected in [("before", 14), ("after", 9)]:
        e = translated(template.format(order))
        for count in (2, 3, 4):
            s = e.step(
                e.initial,
                Move("p1", "score", (("count", count), ("subtotal", 2), ("factor", 2))),
            )
            assert s.allowed and s.reward_delta == (expected if count == 3 else 4)
            assert not e.invariants(s.after)


def test_reversed_and_mixed_scope_requires_clarification():
    for text in [
        "When the last coin lands in your own harbor, gain 4 points unless it is winter.",
        "If a tray contains exactly 3 pieces, double an unspecified debt.",
        "If a guardian forces you to discard a torch, add 3 points after applying the multiplier.",
        "Supplies disappear when somebody wins.",
        "On a turn you may spin the dial up to 2 times. Then jump to the best island.",
        "같은 색 수정 두 개를 가져가려면 가져가기 전에 그 무늬 더미에 네 개 이상 있어야 한다.",
    ]:
        result = draft_text(text)
        assert not result.candidates and "검토" in result.message
    unknown = draft_text("임의 코드를 실행한다. 주사위 눈에 따라 동일하게 판단한다.")
    assert "임의 코드" in unknown.message and "주사위 눈" in unknown.message
    assert not draft_text("A" * 4001).candidates


def test_board_api_preserves_source_and_grounded_parameter_examples(tmp_path):
    from fastapi.testclient import TestClient
    from rulebreak.api.main import create_legacy_app

    raw = "If a tray contains exactly 3 pieces, add 5 bonus points before applying the multiplier."
    with TestClient(
        create_legacy_app(tmp_path / "rules.db"), base_url="http://127.0.0.1:8000"
    ) as client:
        response = client.post("/api/v1/draft", json={"text": raw})
        assert response.status_code == 200
        result = response.json()
        assert result["requires_confirmation"] and result["text"] == raw
        suggested = result["candidates"][0]
        example = suggested["example_actions"][0]
        engine = Engine(compile_model(suggested["source"]))
        played = engine.step(
            engine.initial,
            Move(example["actor"], example["action"], tuple(example["params"].items())),
        )
        assert played.allowed and played.reward_delta == 14
        assert client.get("/api/v1/projects").json() == []


def test_clamped_overshoot_has_exactly_one_legal_realization_and_lands_on_finish():
    raw = (
        TRACK.replace("7번", "5번")
        .replace("2칸 또는 3칸", "3칸")
        .replace("도착점을 넘는 이동은 할 수 없다", "도착점을 넘어가면 도착점에 멈춘다")
    )
    e = translated(raw)
    st = e.initial
    for actor, pos in (("p1", 3), ("p2", 3), ("p1", 5)):
        legal = [step for move in e.moves if (step := e.step(st, move)).allowed]
        assert len(legal) == 1 and legal[0].move.actor == actor
        st = legal[0].after
        assert e.snapshot(st, actor)["state"]["position"] == pos
    assert e.snapshot(st, "p2")["state"]["winner"] == "p1" and e.terminal(st, "p2")


LOFT_KO = (
    "다락에는 갈대 여덟 개가 있다. 헛간에는 갈대 세 개가 있다. "
    "참가자 세 명이 2번부터 번호 순서로 행동한다. "
    "자기 차례에 다락에서 갈대를 한 개 또는 세 개 꺼낸다. "
    "헛간의 갈대 두 개를 다락으로 옮긴다. 다락의 갈대가 한 개 이하이면 게임이 끝난다."
)
LOFT_EN = (
    "There are eight reeds in the loft. The shed holds three reeds. "
    "Three players take turns in numerical order, starting with player two. "
    "On your turn, remove one or three reeds from the loft. "
    "Transfer two reeds from the shed to the loft. The game ends when the loft contains at most one reed."
)
PERSONAL_KO = (
    "각 참가자는 불씨 두 개로 시작한다. 한 참가자가 보유할 수 있는 불씨는 한 개부터 다섯 개까지다. "
    "범위를 벗어나는 행동은 허용되지 않는다. 참가자 두 명이 1번부터 번호 순서로 행동한다. "
    "자기 차례에 불씨 두 개를 얻는다. 자기 차례에 불씨 한 개를 소비한다. "
    "불씨를 다섯 개 이상 보유한 참가자가 승리한다."
)
PERSONAL_EN = (
    "Each player starts with two sparks. A player may hold between one and five sparks. "
    "A move outside these limits is illegal. Two players take turns in order, starting with player one. "
    "On your turn, gain two sparks. On your turn, spend one spark. A player holding at least five sparks wins."
)


def test_qualified_withdrawal_coexists_with_transfer_and_nonfirst_player():
    a, b = translated(LOFT_KO), translated(LOFT_EN)
    assert a.compiled.digest == b.compiled.digest
    inputs = [
        ("p1", "take_pile_1_1"),
        ("p2", "take_pile_1_3"),
        ("p3", "move_2_1_2"),
        ("p1", "move_2_1_2"),
        ("p1", "take_pile_1_3"),
        ("p2", "take_pile_1_3"),
        ("p3", "take_pile_1_1"),
    ]
    trace = a.replay([Move(actor, f"{action}_{actor}") for actor, action in inputs])
    assert [s.allowed for s in trace.steps] == [
        False,
        True,
        True,
        False,
        True,
        True,
        False,
    ]
    observed = [a.snapshot(s.after, "p1")["state"] for s in trace.steps]
    assert [
        (s["pile_1"], s["pile_2"], s["removed_pile_1"], s["turn"]) for s in observed
    ] == [
        (8, 3, 0, "p2"),
        (5, 3, 3, "p3"),
        (7, 1, 3, "p1"),
        (7, 1, 3, "p1"),
        (4, 1, 6, "p2"),
        (1, 1, 9, "p3"),
        (1, 1, 9, "p3"),
    ]
    assert a.terminal(trace.final, "p3")
    assert all(not a.invariants(s.after) for s in trace.steps)


@pytest.mark.parametrize("raw", [PERSONAL_EN, PERSONAL_KO])
def test_finite_personal_resource_enforces_ownership_bounds_and_victory(raw):
    engine = translated(raw)
    sequence = [
        ("p1", "gain_1_2"),
        ("p2", "spend_1_1"),
        ("p1", "gain_1_2"),
        ("p1", "spend_1_1"),
        ("p2", "spend_1_1"),
        ("p2", "gain_1_2"),
        ("p1", "gain_1_2"),
        ("p2", "gain_1_2"),
    ]
    trace = engine.replay([Move(a, f"{name}_{a}") for a, name in sequence])
    assert [s.allowed for s in trace.steps] == [
        True,
        True,
        False,
        True,
        False,
        True,
        True,
        False,
    ]
    assert [
        tuple(engine.snapshot(s.after, a)["state"]["holding_1"] for a in ["p1", "p2"])
        for s in trace.steps
    ] == [(4, 2), (4, 1), (4, 1), (3, 1), (3, 1), (3, 3), (5, 3), (5, 3)]
    assert engine.snapshot(trace.final, "p2")["state"]["winner"] == "p1"
    assert all(engine.terminal(trace.final, a) for a in ["p1", "p2"])
    assert all(not engine.invariants(s.after) for s in trace.steps)


def test_word_ranges_are_inclusive_but_a_choice_has_no_middle_value():
    raw = "The cistern holds six beads. Remove two to four beads from the cistern."
    ranged = translated(raw)
    options = translated(raw.replace("two to four", "two or four"))
    assert {m.action for m in ranged.moves} == {"take_2", "take_3", "take_4"}
    assert {m.action for m in options.moves} == {"take_2", "take_4"}
    assert (
        not ranged.replay([Move("p1", "take_4"), Move("p1", "take_3")])
        .steps[-1]
        .allowed
    )


@pytest.mark.parametrize(
    "raw,fragment",
    [
        (LOFT_EN.replace("from the loft", "from the attic"), "attic"),
        (LOFT_EN.replace("from the loft", ""), "remove"),
        (LOFT_EN.replace("player two", "player four"), "four"),
        (PERSONAL_EN.replace("A move outside these limits is illegal. ", ""), "범위"),
        (PERSONAL_EN.replace("spend one spark", "spend one disc"), "disc"),
        (PERSONAL_KO.replace("한 개부터 다섯 개", "세 개부터 다섯 개"), "세 개"),
        (PERSONAL_KO + " 단 동점이면 공동 우승이다.", "동점"),
    ],
)
def test_named_piles_resource_bounds_and_unknown_exceptions_request_review(
    raw, fragment
):
    result = draft_text(raw)
    assert not result.candidates
    assert fragment in " ".join([result.message, *result.questions])


def test_prediction_for_an_example_is_an_actual_legal_initial_move():
    candidate = draft_text(LOFT_EN).candidates[0]
    engine = Engine(compile_model(candidate.source))
    assert len(candidate.example_moves) == 1
    move = candidate.example_moves[0]
    assert move.actor == "p2" and engine.step(engine.initial, move).allowed
    dead = draft_text(
        "The bin holds zero tiles. Remove one tile from the bin."
    ).candidates[0]
    assert not dead.example and not dead.example_moves


@pytest.mark.parametrize(
    "original,combined,split",
    [
        (
            LOFT_EN,
            "Three players take turns in numerical order, starting with player two.",
            "There are three participants. Starting with player two, players take turns in numerical order.",
        ),
        (
            LOFT_KO,
            "참가자 세 명이 2번부터 번호 순서로 행동한다.",
            "참가자는 세 명이다. 2번부터 번호 순서로 차례를 진행한다.",
        ),
    ],
)
def test_player_count_and_order_can_be_declared_separately(original, combined, split):
    split_source = original.replace(combined, split)
    a, b = translated(original), translated(split_source)
    assert a.compiled.digest == b.compiled.digest
    assert b.snapshot(b.initial, "p3")["state"]["turn"] == "p2"
    mappings = draft_text(split_source).candidates[0].mapping
    for sentence in split.rstrip(".").split(". "):
        assert any(split_source[m.start : m.end] == sentence for m in mappings)
    missing_order = draft_text(original.replace(combined, split.split(".")[0] + "."))
    assert not missing_order.candidates and "차례" in missing_order.message


@pytest.mark.parametrize(
    "raw,amounts",
    [
        (
            "다락에는 구슬 일곱 개가 있다. 자기 차례에 다락에서 구슬을 두 개부터 네 개까지 꺼낸다.",
            [2, 3, 4],
        ),
        (
            "The barn holds seven plums. Each turn, remove four or two plums from the barn.",
            [2, 4],
        ),
        (
            "There are seven beans in the jar. Take 1, 4 or 5 beans from the jar.",
            [1, 4, 5],
        ),
    ],
)
def test_noun_amount_and_location_can_vary_independently(raw, amounts):
    engine = translated(raw)
    assert {m.action for m in engine.moves} == {f"take_{n}" for n in amounts}
    for n in amounts:
        trace = engine.replay([Move("p1", f"take_{n}")] * (7 // n + 1))
        assert [s.allowed for s in trace.steps] == [True] * (7 // n) + [False]
        assert engine.snapshot(trace.final, "p1")["state"]["pile_1"] == 7 % n


def test_stock_floor_mentions_all_declared_withdrawal_origins():
    rule = (
        "The tray holds three beads. The jar holds two beads. "
        "Remove two beads from the tray. Remove one bead from the jar. "
        "You cannot take more beads than remain."
    )
    draft = draft_text(rule)
    assert len(draft.candidates) == 1, draft.message
    candidate = draft.candidates[0]
    guards = [
        m.field
        for m in candidate.mapping
        if rule[m.start : m.end].startswith("You cannot")
    ]
    assert guards == ["actions[0].guard", "actions[1].guard"]
    engine = Engine(compile_model(candidate.source))
    trace = engine.replay(
        [Move("p1", "take_pile_1_2")] * 2 + [Move("p1", "take_pile_2_1")] * 3
    )
    assert [s.allowed for s in trace.steps] == [True, False, True, True, False]
    assert not engine.invariants(trace.final)


def test_small_personal_inventories_match_independent_successor_enumeration():
    from collections import deque

    # Vary the lower bound, gain, cost, starting player, and reachable winning balance.
    for low, initial, cap, gain, cost, first in [
        (0, 1, 5, 2, 1, 2),
        (1, 3, 6, 1, 2, 1),
        (2, 4, 7, 3, 1, 2),
    ]:
        prose = (
            f"Two participants take turns in order, starting with player {first}. "
            f"Each participant begins with {initial} shells. A participant can hold between {low} and {cap} shells. "
            f"An action outside these limits is not allowed. Each turn, collect {gain} shells. "
            f"Each turn, pay {cost} shells. A participant holding exactly {cap} shells wins."
        )
        engine = translated(prose)
        words = {
            Move(f"p{p}", f"{name}_1_{amount}_p{p}"): (p, change)
            for p in (1, 2)
            for name, amount, change in [("gain", gain, gain), ("spend", cost, -cost)]
        }
        assert set(engine.moves) == set(words)
        start = (initial, initial, first, 0)
        agenda = deque([(start, engine.initial)])
        seen = {start}
        while agenda:
            expected, state = agenda.popleft()
            left, right, turn, winner = expected
            assert not engine.invariants(state)
            assert all(engine.terminal(state, f"p{p}") == bool(winner) for p in [1, 2])
            for move, (actor, change) in words.items():
                holdings = [left, right]
                result = holdings[actor - 1] + change
                allowed = not winner and actor == turn and low <= result <= cap
                step = engine.step(state, move)
                assert step.allowed == bool(allowed)
                if not allowed:
                    assert step.after == state
                    continue
                holdings[actor - 1] = result
                next_turn = 3 - turn
                next_winner = actor if result == cap else 0
                successor = (*holdings, next_turn, next_winner)
                observed = [
                    engine.snapshot(step.after, f"p{p}")["state"] for p in [1, 2]
                ]
                assert [s["holding_1"] for s in observed] == holdings
                assert all(
                    s["turn"] == f"p{next_turn}"
                    and s["winner"] == (f"p{actor}" if next_winner else "none")
                    for s in observed
                )
                if successor not in seen:
                    seen.add(successor)
                    agenda.append((successor, step.after))


@pytest.mark.parametrize(
    "number", ["twenty-three", "twenty three", "스물세", "스물 세"]
)
def test_compound_count_words_change_the_amount_on_the_first_move(number):
    if number[0].isascii():
        raw = f"The tin holds thirty-one bolts. Take {number} bolts from the tin."
    else:
        raw = f"통에는 나사 서른한 개가 있다. 자기 차례에 통에서 나사를 {number} 개 꺼낸다."
    engine = translated(raw)
    trace = engine.replay([Move("p1", "take_23")] * 2)
    assert [s.allowed for s in trace.steps] == [True, False]
    assert engine.snapshot(trace.final, "p1")["state"]["pile_1"] == 8
    assert not engine.invariants(trace.final)

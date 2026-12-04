"""Representative V1 evidence for a completed game and distinct blocked guards."""

from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt
from test_semantic_v2 import game


def counter(maximum):
    return {"type": "int", "initial": 0, "min": 0, "max": maximum}


def action(name, guard, **writes):
    return {
        "id": name,
        "guard": guard,
        "effects": [{"set": field, "value": value} for field, value in writes.items()],
    }


def test_terminal_witness_retains_the_first_failure_as_a_prefix():
    engine = Engine(
        game(
            [
                action("start", "phase == 0", phase=1),
                action("finish", "phase == 1", phase=2, tally="phase"),
            ],
            state={"phase": counter(2), "tally": counter(2)},
            actors=["p"],
            endpoint=False,
            terminal="phase == 2",
            invariants=["phase == 0"],
        )
    )
    r = run_hunt(engine, Bounds(depth=2))
    first = r.shortest_violations["p.invariants.0"]
    final = r.violations["p.invariants.0"]
    assert [m.action for m in first] == ["start"]
    assert [m.action for m in final] == ["start", "finish"]
    assert engine.terminal(engine.replay(final).final, "p")
    assert run_hunt(engine, Bounds(depth=1)).violations["p.invariants.0"] == first


def test_distinct_guard_blockers_keep_shortest_deadlock_witnesses():
    engine = Engine(
        game(
            [
                action("alpha", "stage == 0", stage=1),
                action("beta", "stage == 0", stage=2),
                action("duplicate", "stage == 0", stage=1, marker=1),
                action("exit", "stage > 0 and stage != 1 and stage != 2", stage=3),
            ],
            state={"stage": counter(3), "marker": counter(1)},
            actors=["p"],
            endpoint=False,
            terminal="stage == 3",
        )
    )
    r = run_hunt(engine, Bounds(depth=2))
    blocked = [f.moves for f in r.progress_findings if f.kind == "deadlock"]
    assert [[m.action for m in word] for word in blocked] == [["alpha"], ["beta"]]
    for word in blocked:
        state = engine.replay(word).final
        assert not engine.terminal(state, "p")
        assert all(not engine.step(state, m).allowed for m in engine.moves)


def test_unrelated_or_short_circuited_final_writes_keep_first_breach():
    # End the game and change a published field. The value uses only its
    # literal first operand despite the syntactic reference to 'phase'.
    engine = Engine(
        game(
            [
                action("start", "phase == 0", phase=1),
                action("finish", "phase == 1", phase=2, published="true or phase == 1"),
            ],
            state={
                "phase": counter(2),
                "published": {"type": "bool", "initial": False},
            },
            actors=["p"],
            endpoint=False,
            terminal="phase == 2",
            invariants=["phase == 0"],
        )
    )
    r = run_hunt(engine, Bounds(depth=2))
    assert r.violations == r.shortest_violations


def test_other_actor_can_publish_shared_but_not_private_inputs():
    for scope in ("shared", "actor"):
        start = action("start", "not ready", level=1, ready=True) | {"actors": ["a"]}
        finish = action("finish", "ready", done=True, tally="level + 1") | {
            "actors": ["b"]
        }
        engine = Engine(
            game(
                [start, finish],
                state={
                    "level": counter(2) | {"scope": scope},
                    "tally": counter(2),
                    "ready": {"type": "bool", "initial": False, "scope": "shared"},
                    "done": {"type": "bool", "initial": False, "scope": "shared"},
                },
                actors=["a", "b"],
                endpoint=False,
                terminal="done",
                invariants=["level == 0"],
            )
        )
        r = run_hunt(engine, Bounds(depth=2))
        assert len(r.violations["a.invariants.0"]) == (2 if scope == "shared" else 1)


def test_terminal_edge_can_supply_evidence_at_an_already_visited_state():
    engine = Engine(
        game(
            [
                action("start", "phase == 0", phase=1),
                action("constant", "phase == 1", phase=2, tally=1),
                action("copy", "phase == 1", phase=2, tally="phase"),
            ],
            state={"phase": counter(2), "tally": counter(2)},
            actors=["p"],
            endpoint=False,
            terminal="phase == 2",
            invariants=["phase == 0"],
        )
    )
    r = run_hunt(engine, Bounds(depth=2))
    assert r.visited == 3 and [m.action for m in r.violations["p.invariants.0"]] == [
        "start",
        "copy",
    ]


def test_recovery_breaks_the_link_to_the_original_witness():
    engine = Engine(
        game(
            [
                action("start", "turn == 0", turn=1, x=1),
                action("heal", "turn == 1", turn=2, x=0),
                action("retry", "turn == 2", turn=3, x=1),
                action("finish", "turn == 3", turn=4, tally="x"),
            ],
            state={"turn": counter(4), "x": counter(1), "tally": counter(1)},
            actors=["p"],
            endpoint=False,
            terminal="turn == 4",
            invariants=["x == 0"],
        )
    )
    r = run_hunt(engine, Bounds(depth=4))
    assert r.violations == r.shortest_violations


def test_unread_assertion_branch_and_zero_reward_effect_are_not_propagation():
    finish = action("finish", "phase == 1", phase=2, total="unread + 1")
    finish["effects"].extend([{"add_reward": "phase - phase"}, {"add_reward": 1}])
    engine = Engine(
        game(
            [action("start", "phase == 0", phase=1), finish],
            state={"phase": counter(2), "unread": counter(1), "total": counter(2)},
            actors=["p"],
            endpoint=False,
            terminal="phase == 2",
            invariants=["phase == 0 or (false and unread == 0)"],
        )
    )
    r = run_hunt(engine, Bounds(depth=2))
    assert r.violations == r.shortest_violations


def test_completed_first_deadlock_survives_cancellation_during_classification():
    engine = Engine(
        game(
            [action("advance", False, x=1)],
            state={"x": counter(1)},
            actors=["p"],
            endpoint=False,
            terminal="x == 1",
        )
    )
    calls = 0

    def cancelled():
        nonlocal calls
        calls += 1
        return calls >= 3

    r = run_hunt(engine, Bounds(depth=1), cancelled=cancelled)
    assert r.cutoff == "CANCELLED"
    assert [(f.kind, f.moves) for f in r.progress_findings] == [("deadlock", ())]

"""Independent tiny tabletop board. Printed arrows are the transition oracle."""

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt

# A ranger at a crossroads may enter either sealed room, one of two independent
# rotating tracks, or the exit. A second trail and a shortcut revisit known rooms.
ARROWS = {
    0: {
        "a_cellar": 1,
        "b_pier": 2,
        "c_hub": 3,
        "d_return": 4,
        "e_dial": 5,
        "finish": 6,
        "shortcut": 7,
        "z_cellar": 1,
    },
    1: {},
    2: {},
    3: {"swing": 4, "swing_again": 4},
    4: {"reset": 3},
    5: {"tick": 5},
    6: {},
    7: {"arrive_late": 1},
}


def board(actions, maximum):
    model = {
        "schema_version": 1,
        "id": "signal-trails",
        "actors": ["hiker"],
        "state": {
            "tile": {
                "type": "int",
                "min": 0,
                "max": maximum,
                "initial": 0,
                "scope": "shared",
            }
        },
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"stones": {"min": 0, "max": 0, "initial": 0}},
        "terminal": f"tile == {maximum}",
        "actions": actions,
        "normal_actions": [actions[-1]["id"]],
    }
    return Engine(compile_model(yaml.safe_dump(model)))


def trails():
    actions = [
        {
            "id": name,
            "guard": f"tile == {tile}",
            "effects": [{"set": "tile", "value": dest}],
        }
        for tile, arrows in ARROWS.items()
        for name, dest in arrows.items()
    ]
    # 6 is the real exit. 7 is a playable shortcut, not the declared finish.
    engine = board(actions, 7)
    model = engine.model.model_dump(by_alias=True, exclude_none=True)
    model["terminal"] = "tile == 6"
    return Engine(compile_model(yaml.safe_dump(model)))


def oracle(depth):
    best = {}
    todo = [((0,), ())]
    while todo:
        path, word = todo.pop()
        tile = path[-1]
        jam = not ARROWS[tile] and tile != 6 and len(word) < depth
        keys = [("deadlock", frozenset([tile]))] if jam else []
        for i, seen in enumerate(path[:-1]):
            ring = path[i:-1]
            if (
                seen == tile
                and len(set(ring)) == len(ring)
                and all(
                    set(ARROWS[a].values()) == {b}
                    for a, b in zip(ring, path[i + 1 :], strict=True)
                )
            ):
                keys.append(("closed_cycle", frozenset(ring)))
        for key in keys:
            if key not in best or (len(word), word) < (len(best[key]), best[key]):
                best[key] = word
        if len(word) < depth:
            todo.extend(
                ((*path, dst), (*word, action)) for action, dst in ARROWS[tile].items()
            )
    return best


def test_both_jammed_rooms_and_both_forced_tracks_have_the_shortest_distinct_replay():
    engine = trails()
    for depth in range(5):
        hunt = run_hunt(engine, Bounds(depth=depth))
        seen = {}
        for finding in hunt.progress_findings:
            trace = engine.replay(finding.moves)
            assert all(s.allowed for s in trace.steps)
            tiles = [0, *[s.after.shared[0] for s in trace.steps]]
            if finding.kind == "deadlock":
                key = finding.kind, frozenset([tiles[-1]])
            else:
                assert finding.loop_start is not None
                lap = tiles[finding.loop_start :]
                assert lap[0] == lap[-1]
                key = finding.kind, frozenset(lap)
            assert key not in seen
            seen[key] = tuple(m.action for m in finding.moves)
        assert seen == oracle(depth)
        assert hunt.status == "COMPLETE"
        if depth >= 3:
            assert [p.kind for p in hunt.progress_findings[:2]] == [
                "deadlock",
                "closed_cycle",
            ]


def test_multiple_options_keep_the_bound_and_lexical_winners_under_pressure():
    engine = board(
        [
            {
                "id": "choose",
                "guard": "tile == 0",
                "params": {"spot": {"type": "int", "min": 1, "max": 24, "initial": 1}},
                "effects": [{"set": "tile", "value": "spot"}],
            },
            {"id": "whirl", "guard": "tile > 12 and tile <= 24", "effects": []},
        ],
        25,
    )
    hunt = run_hunt(engine, Bounds(depth=2))
    for kind, start in [("deadlock", 1), ("closed_cycle", 13)]:
        result = [f for f in hunt.progress_findings if f.kind == kind]
        assert [dict(f.moves[0].params)["spot"] for f in result] == list(
            range(start, start + 8)
        )
    assert hunt.progress_truncated
    limited = run_hunt(engine, Bounds(depth=2, max_states=2))
    assert limited.cutoff == "STATE_LIMIT" and not limited.progress_findings
    assert run_hunt(engine, Bounds(), cancelled=lambda: True).cutoff == "CANCELLED"


def test_progress_remains_partial_when_its_time_limit_interrupts_a_tile_scan(
    monkeypatch,
):
    from rulebreak.search import hunt as implementation

    engine = trails()
    ticks = iter(range(10000))
    monkeypatch.setattr(implementation.time, "monotonic", lambda: next(ticks) * 0.01)
    result = run_hunt(engine, Bounds(depth=8, timeout_s=0.05))
    assert result.status == "PARTIAL" and result.cutoff == "TIMEOUT"
    assert not result.progress_findings

"""Independent small-graph oracle for reachable deadlocks and forced closed laps."""

from itertools import product

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt


def graph_model(masks):
    # Every road is executable by either actor. Distinct schedules and normal
    # policies therefore compete for search budget despite identical board states.
    actions = [
        {
            "id": f"road_{start}_{end}",
            "guard": f"space == {start}",
            "effects": [{"set": "space", "value": end}],
        }
        for start, mask in enumerate(masks)
        for end in range(3)
        if mask & (1 << end)
    ]
    if not actions:
        actions = [{"id": "wait", "guard": False, "effects": []}]
    raw = {
        "schema_version": 1,
        "id": "roads",
        "actors": ["a", "b"],
        "state": {
            "space": {
                "type": "int",
                "min": 0,
                "max": 2,
                "initial": 0,
                "scope": "shared",
            }
        },
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"visits": {"min": 0, "max": 0, "initial": 0}},
        "actions": actions,
        "normal_actions": [actions[0]["id"]],
        "terminal": "space == 2",
    }
    return Engine(compile_model(yaml.safe_dump(raw)))


def successors(masks, node):
    return [] if node == 2 else [i for i in range(3) if masks[node] & (1 << i)]


def expected_kinds(masks, depth):
    # Enumerate paths without memoization and independently inspect every option
    # on the suffix between two occurrences of the same board position.
    paths = [(0,)]
    found = set()
    while paths:
        path = paths.pop()
        node = path[-1]
        future = successors(masks, node)
        for i, previous in enumerate(path[:-1]):
            if previous == node and all(
                successors(masks, p) == [q]
                for p, q in zip(path[i:-1], path[i + 1 :], strict=True)
            ):
                found.add("closed_cycle")
        if len(path) - 1 < depth:
            if not future and node != 2:
                found.add("deadlock")
            paths.extend((*path, n) for n in future)
    return found


def test_progress_against_all_two_live_node_graphs():
    for masks in product(range(8), repeat=2):
        engine = graph_model(masks)
        for depth in range(4):
            hunt = run_hunt(engine, Bounds(depth=depth))
            assert hunt.status == "COMPLETE"
            assert {f.kind for f in hunt.progress_findings} == expected_kinds(
                masks, depth
            )
            for finding in hunt.progress_findings:
                trace = engine.replay(finding.moves)
                assert all(step.allowed for step in trace.steps)
                boards = [0, *(step.after.shared[0] for step in trace.steps)]
                assert len(finding.moves) <= depth
                if finding.kind == "deadlock":
                    assert boards[-1] != 2 and not successors(masks, boards[-1])
                else:
                    start = finding.loop_start
                    assert start is not None and start < len(boards) - 1
                    assert boards[start] == boards[-1]
                    for p, q in zip(boards[start:-1], boards[start + 1 :], strict=True):
                        assert successors(masks, p) == [q]


def test_schedule_budget_does_not_turn_unexamined_exit_into_a_forced_loop():
    # 0 loops to itself but may also exit to 2. Grounded moves for 'a' precede
    # those of 'b'. Run out of room before all the available exits are examined.
    for limit in range(1, 5):
        hunt = run_hunt(graph_model((5, 0)), Bounds(depth=4, max_states=limit))
        assert hunt.cutoff == "STATE_LIMIT"
        assert not hunt.progress_findings


def test_undefined_action_expression_never_certifies_progress():
    model = graph_model((1, 0)).model.model_dump(by_alias=True, exclude_none=True)
    model["actions"][0]["guard"] = "space + 2147483647 + 1 > 0"
    result = run_hunt(Engine(compile_model(yaml.safe_dump(model))))
    assert result.status == "PARTIAL"
    assert result.cutoff == "PREDICATE_ERROR"
    assert not result.progress_findings


def test_open_ended_models_can_spell_constant_false_two_ways():
    model = graph_model((1, 0)).model.model_dump(by_alias=True, exclude_none=True)
    for terminal in (False, "1 == 0"):
        model["terminal"] = terminal
        result = run_hunt(Engine(compile_model(yaml.safe_dump(model))), Bounds(depth=2))
        assert not result.progress_findings

"""Check bounded board exploration where reward endpoints are absent or undefined."""

import pytest
import yaml

from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine
from rulebreak.search import Bounds, run_hunt


def table(endpoint, *, guard="stones < 7"):
    model = {
        "schema_version": 1,
        "id": "draw_table",
        "actors": ["north", "east", "south", "west"],
        "state": {
            "stones": {
                "type": "int",
                "scope": "shared",
                "initial": 0,
                "min": 0,
                "max": 7,
            }
        },
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"draws": {"min": 0, "max": 0, "initial": 0}},
        "actions": [
            {
                "id": "draw",
                "guard": guard,
                "effects": [{"set": "stones", "value": "stones + 1"}],
            },
            {"id": "wait", "effects": []},
        ],
        "normal_actions": ["wait"],
        "normal_paths": [["draw", "wait"]],
        "endpoint": endpoint,
        "terminal": False,
        "invariants": ["stones < 7"],
    }
    return Engine(compile_model(yaml.safe_dump(model)))


@pytest.mark.parametrize("endpoint", [False, "2 < 1"])
def test_endpoint_free_table_reaches_each_physical_position_within_its_state_budget(
    endpoint,
):
    engine = table(endpoint)
    hunt = run_hunt(engine, Bounds(depth=8, max_states=8))
    assert (hunt.status, hunt.visited) == ("COMPLETE", 8)
    assert not hunt.baselines and not hunt.pairs and hunt.missing_baseline == 0
    assert set(hunt.violations) == {f"{actor}.invariants.0" for actor in engine.actors}
    for path in hunt.violations.values():
        assert [m.action for m in path] == ["draw"] * 7
        trace = engine.replay(path)
        assert all(s.allowed for s in trace.steps) and trace.final.shared == (7,)
    assert run_hunt(engine, Bounds(depth=8, max_states=7)).cutoff == "STATE_LIMIT"


def test_open_ended_table_reports_an_undefined_legal_move_test():
    engine = table(False, guard="stones + 2147483647 >= 0")
    hunt = run_hunt(engine, Bounds(depth=3))
    assert (hunt.status, hunt.cutoff) == ("PARTIAL", "PREDICATE_ERROR")
    assert not hunt.progress_findings


def test_undefined_constant_endpoint_is_not_treated_as_ordinary_false():
    hunt = run_hunt(table("2147483647 + 1 == 0"), Bounds(depth=1))
    assert (hunt.status, hunt.cutoff) == ("PARTIAL", "PREDICATE_ERROR")

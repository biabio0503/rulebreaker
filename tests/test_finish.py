"""Direct graph enumeration for AG EF terminal, including a branching closed region."""

from itertools import product

from regression.test_progress_oracle import graph_model, successors
from rulebreak.search import Bounds
from rulebreak.verify.finish import check_finish


def reachable(masks, start):
    seen = {start}
    todo = [start]
    while todo:
        for target in successors(masks, todo.pop()):
            if target not in seen:
                seen.add(target)
                todo.append(target)
    return seen


def test_finish_in_every_reachable_position_against_all_graphs():
    for masks in product(range(8), repeat=2):
        engine = graph_model(masks)
        expected = {s for s in reachable(masks, 0) if 2 not in reachable(masks, s)}
        result = check_finish(engine, Bounds(depth=4))
        assert (result.status == "CONFIRMED") == bool(expected)
        if expected:
            last = engine.replay(result.moves).final
            assert last.shared[0] in expected
            assert result.trapped == len(expected)
        else:
            assert result.status == "PROVEN"


def test_frontier_cannot_prove_a_closed_region():
    e = graph_model((2, 4))
    assert check_finish(e, Bounds(depth=1)).status == "BOUNDED_NO_FINDING"
    assert check_finish(e, Bounds(depth=4, max_states=1)).status == "INCONCLUSIVE"
    assert check_finish(e, Bounds(), cancelled=lambda: True).status == "INCONCLUSIVE"

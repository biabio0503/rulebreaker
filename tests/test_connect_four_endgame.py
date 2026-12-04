"""Compare every repaired continuation against an independent 7-by-6 grid."""

from collections import Counter

from rulebreak.api.examples import load_example
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.patch.scenarios import GoldenCase
from rulebreak.patch.semantic_v2 import repair_semantic
from rulebreak.verify.semantic_types import SemanticRequest
from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic


def winner(board):
    for x in range(7):
        for y in range(len(board[x])):
            who = board[x][y]
            for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
                if all(
                    0 <= x + i * dx < 7
                    and 0 <= y + i * dy < len(board[x + i * dx])
                    and board[x + i * dx][y + i * dy] == who
                    for i in (1, 2, 3)
                ):
                    return who
    return None


def test_catalog_example_repairs_turn_with_every_remaining_legal_game_intact():
    source, goldens = load_example("connect-four-endgame")
    original = compile_model(source)
    request = SemanticRequest(mode="rules")
    report = verify_semantic(original, request)
    assert report.status == "CONFIRMED"
    w = report.findings[0]
    assert len(w.moves) == 1 and w.moves[0].actor == "gold"
    assert replay_semantic_witness(original, request, w)
    cases = tuple(GoldenCase.from_data(g.model_dump(), "red") for g in goldens)
    candidates = repair_semantic(original, request, goldens=cases).candidates
    fixed = Engine(
        compile_model(next(p.source for p in candidates if p.verification == "PROVEN"))
    )
    grid = [[] for _ in range(7)]
    for i, raw in enumerate("71533511564417345262367264762253234715"):
        assert winner(grid) is None
        grid[int(raw) - 1].append(("red", "gold")[i % 2])
    ends = Counter()

    def visit(state, turn):
        victor = winner(grid)
        full = all(len(col) == 6 for col in grid)
        if victor or full:
            ends[victor or "draw"] += 1
        for actor in ("red", "gold"):
            expected = (
                ("win" if victor == actor else "loss")
                if victor
                else "draw"
                if full
                else None
            )
            assert fixed.outcome(state, actor) == expected
            for col in (1, 4, 6, 7):
                step = fixed.step(
                    state, Move(actor, "drop_" + actor, (("column", f"c{col}"),))
                )
                legal = actor == turn and not victor and len(grid[col - 1]) < 6
                assert step.allowed == bool(legal)
                if legal:
                    grid[col - 1].append(actor)
                    visit(step.after, "gold" if turn == "red" else "red")
                    grid[col - 1].pop()

    visit(fixed.initial, "red")
    assert ends == {"red": 7, "gold": 4, "draw": 8}

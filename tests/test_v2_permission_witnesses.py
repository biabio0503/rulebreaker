"""Same forbidden move can be blocked by different rules along different paths."""

from rulebreak.verify.semantic_v2 import (
    SemanticRequest,
    replay_semantic_witness,
    verify_semantic,
)
from test_semantic_v2 import game


def test_keep_two_replayable_reasons_for_the_same_permission_difference():
    def edition(guard):
        return game(
            [
                {
                    "id": "advance",
                    "guard": "x == 0",
                    "effects": [{"set": "x", "value": 1}],
                },
                {"id": "use", "guard": guard, "effects": [{"set": "x", "value": "x"}]},
            ],
            actors=["p"],
        )

    open_edition = edition(True)
    guarded = edition("x > 0 and x < 1")
    demand = SemanticRequest(
        mode="reference", reference_policy={"required": ["permission"]}
    )
    for candidate, reference in ((open_edition, guarded), (guarded, open_edition)):
        report = verify_semantic(candidate, demand, reference=reference)
        proofs = [w for w in report.findings if w.property_id == "permission"]
        assert [[m.action for m in w.moves] for w in proofs] == [
            ["use"],
            ["advance", "use"],
        ]
        assert report.states == 2 and report.transitions == 4
        assert all(
            replay_semantic_witness(candidate, demand, w, reference=reference)
            for w in proofs
        )

    same_reason = edition("x > 2 and x < 4")
    report = verify_semantic(open_edition, demand, reference=same_reason)
    assert len(report.findings) == 1

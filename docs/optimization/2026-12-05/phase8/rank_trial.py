"""Two rulebooks yield the same original receipt and require opposite source edits."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tests"))
from test_semantic_v2 import game, req
from rulebreak.verify.semantic_v2 import verify_semantic


def observe(credit, debit):
    unit = {"type": "int", "min": 0, "max": 3, "initial": 1}
    model = game(
        [
            {
                "id": "settle",
                "guard": "not done",
                "effects": [
                    {"set": "paid", "value": credit},
                    {"set": "held", "value": debit},
                    {"set": "done", "value": True},
                ],
            }
        ],
        {
            "paid": dict(unit),
            "held": dict(unit),
            "done": {"type": "bool", "initial": False},
        },
        actors=["p"],
    )
    request = req(
        {"id": "net", "kind": "resource_conservation", "fields": ["paid", "held"]}
    )
    return verify_semantic(model, request)


result = observe(2, 1)
assert len(result.findings) == 1
# Both designs satisfy the identical balance contract. One expects a transfer,
# the other preserves both values. The independently judged changed site differs.
assert not observe(2, 0).findings
assert not observe(1, 1).findings
predicted = [s.path for s in result.witness.causes]
print(
    json.dumps(
        {
            "ranked": predicted,
            "matches_transfer": predicted == [["actions", 0, "effects", 1, "value"]],
            "matches_hold": predicted == [["actions", 0, "effects", 0, "value"]],
        }
    )
)

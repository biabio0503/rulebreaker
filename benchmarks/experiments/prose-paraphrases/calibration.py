"""Independent one-pile rules for the published control, outside the fresh sample."""

import gzip
import json
from pathlib import Path

from score_protocol import Model

HERE = Path(__file__).resolve().parent


def inspect(source):
    game = Model(source)
    states = game.closure()
    if len(game.choices) != 2:
        return False, len(states), len(game.choices)
    for projection in game.projections((7,), False):
        piles = {s: game.read(s, projection)[0] for s in states}
        if set(piles.values()) != set(range(8)):
            continue
        if any(game.ended(s) != (left == 0) for s, left in piles.items()):
            continue
        for amounts in ((1, 3), (3, 1)):
            matches = True
            for s, left in piles.items():
                for i, amount in enumerate(amounts):
                    n, accepted = game.edge(s, i)
                    matches &= accepted == (left >= amount)
                    matches &= piles[n] == (left - amount if accepted else left)
            if matches:
                return True, len(states), len(game.choices)
    return False, len(states), len(game.choices)


if __name__ == "__main__":
    for version in ("baseline", "candidate"):
        raw = json.loads(
            gzip.decompress((HERE / f"calibration-{version}.json.gz").read_bytes())
        )
        result = raw["outputs"]["new/known-published-pile"]
        evaluations = []
        for compiled, c in zip(
            result["compiled"], result["response"]["candidates"], strict=True
        ):
            assert compiled["ok"]
            evaluations.append(inspect(c["source"]))
        print(
            version,
            "http",
            result["http"],
            "(semantics, reachable states, concrete moves)",
            evaluations,
        )
        assert any(matched for matched, _, _ in evaluations)

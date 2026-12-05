"""Hand-written game-position rules for the two new public panels."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from collections import deque

import yaml
from evaluation_common import key
from oracle import Reference, expression
from panels import new_positions


def verify():
    seen_editions = set()
    edges = 0
    for trial in new_positions():
        if trial.reference in seen_editions:
            continue
        seen_editions.add(trial.reference)
        oracle = Reference(yaml.safe_load(trial.reference))
        choices = list(oracle.grounded())
        allowed = (
            {"queen": 4, "rook": 3, "bishop": 2, "knight": 1}
            if trial.game == "chess"
            else {"left": 2, "right": 6}
        )
        rook_only = trial.key == "chess_training_edition"
        queue = deque([oracle.initial])
        seen = {key(oracle.initial)}
        while queue:
            board = queue.popleft()
            row = board["table"]
            for m in choices:
                edges += 1
                name = m["action"]
                legal = row["turn"] == 0 and (not rook_only or name == "rook")
                next_row = dict(row)
                if legal:
                    next_row.update(turn=1, rank=8)
                    if trial.game == "chess":
                        next_row["piece"] = allowed[name]
                    else:
                        next_row.update(crowned=True, file=allowed[name])
                after, actual = oracle.step(board, m)
                assert actual == legal and key(after) == key({"table": next_row})
                assert bool(expression(oracle.model["terminal"], after["table"])) == (
                    next_row["turn"] == 1
                )
                if legal and key(after) not in seen:
                    seen.add(key(after))
                    queue.append(after)
    return {"editions": len(seen_editions), "independently_checked_transitions": edges}


if __name__ == "__main__":
    print(verify())

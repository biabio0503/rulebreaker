"""Independent finite-word oracle for the synthetic club-attendance contract."""

import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from itertools import product
from typing import Literal

Scope = Literal["membership", "lifetime"]
Word = tuple[str, ...]
ACTIONS = ("attend", "join", "leave")
DEPTH = 8


@dataclass(frozen=True)
class Outcome:
    """One valid path ending in an active membership."""

    attended: int
    reward: int
    normal: bool
    path: Word


def classify(word: Word, scope: Scope) -> tuple[bool, Outcome | None]:
    """Use a language of membership periods and a closed-form scoring rule."""
    symbols = {"attend": "A", "join": "J", "leave": "L"}
    periods = "".join(symbols[action] for action in word).split("L")

    def valid_period(period: str) -> bool:
        return period.startswith("J") and set(period[1:]) <= {"A"}

    if any(not valid_period(period) for period in periods[:-1]):
        return False, None
    if not periods[-1]:  # The trace ends outside the club.
        return True, None
    if not valid_period(periods[-1]):
        return False, None
    attended = word.count("attend")
    bonuses = sum("A" in period for period in periods)
    if scope == "lifetime":
        bonuses = int(attended > 0)
    return True, Outcome(
        attended, 10 * attended + 20 * bonuses, len(periods) == 1, word
    )


def enumerate_club(scope: Scope, depth: int = DEPTH) -> dict:
    """Evaluate every word including the empty word, with no memoization."""
    if not 0 <= depth <= DEPTH:
        raise ValueError(f"This reference enumerates at most {DEPTH} actions")
    groups: dict[tuple[int, bool], list[Outcome]] = defaultdict(list)
    raw = legal = endpoints = 0
    for length in range(depth + 1):
        for word in product(ACTIONS, repeat=length):
            raw += 1
            valid, outcome = classify(word, scope)
            legal += int(valid)
            if outcome:
                endpoints += 1
                groups[outcome.attended, outcome.normal].append(outcome)

    rows = []
    for attended in sorted({count for count, _ in groups}):
        row = {"attended": attended}
        for normal, name in [(True, "normal"), (False, "alternative")]:
            paths = groups.get((attended, normal), [])
            if paths:
                best = min(paths, key=lambda p: (-p.reward, len(p.path), p.path))
                row[name] = asdict(best)
            else:
                row[name] = None
        rows.append(row)
    return {
        "scope": scope,
        "depth": depth,
        "words": raw,
        "legal": legal,
        "joined_endpoints": endpoints,
        "rows": rows,
    }


if __name__ == "__main__":
    print(
        json.dumps([enumerate_club("membership"), enumerate_club("lifetime")], indent=2)
    )

"""Protected user scenarios shared by candidate scoring and independent verification."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from rulebreak.dsl.expressions import Scalar
from rulebreak.engine import Engine, Move


@dataclass(frozen=True)
class GoldenCase:
    id: str
    actor: str
    moves: tuple[Move, ...]
    allowed: tuple[bool, ...]
    reward: int
    contribution: tuple[tuple[str, int], ...]
    state: tuple[tuple[str, Scalar], ...]

    terminal: bool | None = None
    outcome: str | None = None

    @classmethod
    def from_data(cls, data: dict[str, Any], default_actor: str) -> GoldenCase:
        """Bind string action IDs to an explicit actor and copy expectation values."""
        actor = data.get("actor") or default_actor
        moves = tuple(
            Move(actor, a)
            if isinstance(a, str)
            else Move(a["actor"], a["action"], tuple(a.get("params", {}).items()))
            for a in data["actions"]
        )
        expected = data["expected"]
        if len(moves) != len(expected["allowed"]):
            raise ValueError("Provide one expected decision per step.")
        return cls(
            data["id"],
            actor,
            moves,
            tuple(expected["allowed"]),
            expected["reward"],
            tuple(sorted(expected["contribution"].items())),
            tuple(sorted(expected.get("state", {}).items())),
            expected.get("terminal"),
            expected.get("outcome"),
        )


@dataclass(frozen=True)
class GoldenResult:
    id: str
    passed: bool
    reward_loss: int
    actual: dict[str, Any]
    expected: dict[str, Any]


def evaluate_goldens(
    engine: Engine, cases: tuple[GoldenCase, ...]
) -> tuple[GoldenResult, ...]:
    """Compare per-step decisions and exact reward/ledger plus protected state fields."""
    results = []
    for case in cases:
        expected = {
            "allowed": list(case.allowed),
            "reward": case.reward,
            "contribution": dict(case.contribution),
            "state": dict(case.state),
        }
        if case.terminal is not None:
            expected["terminal"] = case.terminal
        if case.outcome is not None:
            expected["outcome"] = case.outcome
        if case.actor not in engine.actors:
            results.append(
                GoldenResult(
                    case.id,
                    False,
                    abs(case.reward),
                    {"error": "UNKNOWN_ACTOR"},
                    expected,
                )
            )
            continue
        trace = engine.replay(case.moves)
        snapshot = engine.snapshot(trace.final, case.actor)
        actual: dict[str, Any] = {
            "allowed": [s.allowed for s in trace.steps],
            "reward": snapshot["reward"],
            "contribution": snapshot["contribution"],
            "state": {key: snapshot["state"].get(key) for key, _ in case.state},
        }
        try:
            if case.terminal is not None:
                actual["terminal"] = engine.terminal(trace.final, case.actor)
            if case.outcome is not None:
                actual["outcome"] = (
                    engine.outcome(trace.final, case.actor) or "undecided"
                )
        except ValueError as exc:
            actual["error"] = str(exc)
        match = actual == expected and all(
            type(actual["state"][k]) is type(v) for k, v in case.state
        )
        known = all(
            s.reason
            not in {
                "UNKNOWN_ACTION",
                "UNKNOWN_ACTOR",
                "STALE_REVISION",
                "EVALUATION_ERROR",
            }
            for s in trace.steps
        )
        results.append(
            GoldenResult(
                case.id,
                match and known,
                abs(snapshot["reward"] - case.reward),
                actual,
                expected,
            )
        )
    return tuple(results)

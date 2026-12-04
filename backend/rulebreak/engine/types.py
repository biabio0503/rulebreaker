"""Value types for pure transitions and auditable, revision-bound traces."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

from rulebreak.dsl.expressions import Scalar


@dataclass(frozen=True, slots=True, order=True)
class Move:
    """A grounded action. Named parameters have a canonical order."""

    actor: str
    action: str
    params: tuple[tuple[str, Scalar], ...] = ()

    def __post_init__(self) -> None:
        if self.params:
            object.__setattr__(
                self, "params", tuple(sorted(self.params, key=lambda item: item[0]))
            )


@dataclass(frozen=True, slots=True)
class State:
    """Shared fields and independent actor rows in the engine's declared sorted layout."""

    revision_hash: str
    shared: tuple[Scalar, ...]
    local: tuple[tuple[Scalar, ...], ...]
    rewards: tuple[int, ...]
    contributions: tuple[tuple[int, ...], ...]


class Snapshot(TypedDict):
    """A named view of a single actor's fields, including all shared fields."""

    state: dict[str, Scalar]
    reward: int
    contribution: dict[str, int]


@dataclass(frozen=True, slots=True)
class EffectResult:
    """Condition and committed changes for one evaluated effect in source order."""

    rule_id: str
    condition: bool | None
    fired: bool
    reward_delta: int = 0
    contribution_delta: tuple[tuple[str, int], ...] = ()
    assignment: tuple[str, Scalar] | None = None


@dataclass(frozen=True, slots=True)
class Step:
    """Accepted or rejected action. All deltas describe committed changes."""

    before: State
    after: State
    move: Move
    allowed: bool
    reason: str
    detail: str
    guard: bool | None
    effects: tuple[EffectResult, ...]

    @property
    def reward_delta(self) -> int:
        """Return the actor's reward change attributed to this step."""
        return sum(effect.reward_delta for effect in self.effects)


@dataclass(frozen=True, slots=True)
class Trace:
    """The ordered steps and the final immutable state."""

    steps: tuple[Step, ...]
    final: State

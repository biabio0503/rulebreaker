"""Opt-in evidence retained from the semantic verifier's original BFS."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from rulebreak.engine import Step

from .board_types import Choice, World
from .semantic_graph import Edges

EdgeRef = tuple[int, int]


@dataclass
class GraphCapture:
    """Rows before expanded are fully examined, including denied choices."""

    worlds: list[World] = field(default_factory=list)
    parents: list[tuple[int, Choice] | None] = field(default_factory=list)
    edges: Edges = field(default_factory=list)
    choices: tuple[Choice, ...] = ()
    expanded: int = 0
    actions: dict[str, EdgeRef] = field(default_factory=dict)
    branches: dict[tuple[str, bool], EdgeRef] = field(default_factory=dict)
    rejections: Counter[tuple[str, str]] = field(default_factory=Counter)

    def accepted(self, step: Step, node: int) -> None:
        """Record a concrete labeled edge only after its destination was retained."""
        edge = (node, len(self.edges[node]) - 1)
        self.actions.setdefault(step.move.action, edge)
        for effect in step.effects:
            self.branches.setdefault((effect.rule_id, effect.fired), edge)

"""Test source substitutions against a single observed edition difference."""

from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from itertools import combinations
from typing import Any

from rulebreak.dsl.compiler import Compiler
from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import Model
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, State

from .board_types import Location, location, precise
from .semantic_types import SemanticWitness


def _differences(left: Any, right: Any, path: Path) -> Iterator[Path]:
    """Compare typed values, treating structural list changes as one substitution."""
    if (
        isinstance(left, dict)
        and isinstance(right, dict)
        and left.keys() == right.keys()
    ):
        for key in sorted(left):
            yield from _differences(left[key], right[key], (*path, key))
    elif isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
        for i, (a, b) in enumerate(zip(left, right, strict=True)):
            yield from _differences(a, b, (*path, i))
    elif type(left) is not type(right) or left != right:
        yield path


def _at(tree: Any, path: Path) -> Any:
    for key in path:
        tree = tree[key]
    return tree


def observable(
    engine: Engine, state: State, actor: str, kind: str, field: str
) -> Scalar:
    """Read one edition observable in the queried actor's state."""
    if kind == "terminal":
        return engine.terminal(state, actor)
    if kind == "outcome":
        return engine.outcome(state, actor) or "undecided"
    snapshot = engine.snapshot(state, actor)
    if kind == "state":
        return snapshot["state"][field]
    if kind == "contribution":
        return snapshot["contribution"][field]
    return snapshot["reward"]


class EditionAttribution:
    """Compare like-named clauses in the two supplied editions, without edit metadata."""

    def __init__(self, candidate: Engine, reference: Engine):
        self.engine = candidate
        self.left = candidate.model.model_dump(by_alias=True)
        self.right = reference.model.model_dump(by_alias=True)
        for tree in (self.left, self.right):
            tree.setdefault("setup", {})
            tree.setdefault("outcomes", [])
        self.cache: dict[tuple[Path, ...], Engine | None] = {}
        self.paths: list[Path] = []
        # Actions have IDs. Never compare different actions at the same list index.
        order = [a.id for a in candidate.model.actions]
        other = {a["id"]: a for a in self.right["actions"]}
        aligned = set(order) == other.keys()
        if aligned:
            self.right["actions"] = [other[name] for name in order]
        self.action_names = order

        def add(path: Path) -> None:
            # An implicit YAML default has no source coordinate. Substituting an
            # enclosing clause means testing the entire clause from both models.
            while path and path not in candidate.compiled.spans:
                path = path[:-1]
            if path and all(path[: len(p)] != p for p in self.paths):
                self.paths = [p for p in self.paths if p[: len(path)] != path]
                self.paths.append(path)

        for key in ("state", "reward", "contribution", "setup", "terminal", "outcomes"):
            if key in self.left and key in self.right:
                for path in _differences(self.left[key], self.right[key], (key,)):
                    add(path)
        if not aligned:
            add(("actions",))
            return
        for i, (left, right) in enumerate(
            zip(self.left["actions"], self.right["actions"], strict=True)
        ):
            for key in ("actors", "params", "guard", "effects"):
                for path in _differences(left[key], right[key], ("actions", i, key)):
                    add(path)

    def hybrid(self, paths: tuple[Path, ...]) -> Engine | None:
        """Compile the exact clause substitutions before testing the witness."""
        if paths not in self.cache:
            data = deepcopy(self.left)
            for path in paths:
                _at(data, path[:-1])[path[-1]] = _at(self.right, path)
            try:
                model = Model.model_validate(data)
                result: Engine | None = Engine(Compiler(model, {}).run())
            except ValueError:
                result = None
            if len(self.cache) < 16:
                self.cache[paths] = result
            return result
        return self.cache[paths]

    def restores(
        self, paths: tuple[Path, ...], moves: list[Move], w: SemanticWitness
    ) -> bool:
        """Require the original legal prefix and the reference's endpoint decision or value."""
        engine = self.hybrid(paths)
        if engine is None:
            return False
        state = engine.initial
        try:
            for i, move in enumerate(moves, 1):
                step = engine.step(state, move)
                if step.reason == "EVALUATION_ERROR":
                    return False
                if i == len(moves) and w.kind == "permission":
                    return step.reason == w.observed.get("reference_reason")
                if not step.allowed:
                    return False
                state = step.after
            value = observable(
                engine, state, w.actor, w.kind, w.property_id.partition(".")[2]
            )
            return precise(value) == precise(w.expected)
        except ValueError:
            return False

    def explain(self, w: SemanticWitness) -> list[list[Location]]:
        """Find inclusion-minimal tested groups with a legal prefix and restored endpoint."""
        moves = [Move(m.actor, m.action, tuple(m.params.items())) for m in w.moves]
        executed = {m.action for m in moves}
        available = [
            p
            for p in self.paths
            if len(p) < 2
            or p[0] != "actions"
            or self.action_names[int(p[1])] in executed
        ]
        # Bound post-processing per witness. Larger slices keep their ordinary
        # provenance. Do not select an arbitrary prefix of possible differences.
        if (
            not 1 <= len(available) <= 4
            or len(moves) * (2 ** len(available) - 1) > 1024
        ):
            return []
        groups: list[tuple[Path, ...]] = []
        for size in range(1, len(available) + 1):
            for subset in combinations(available, size):
                if any(all(p in subset for p in group) for group in groups):
                    continue
                if self.restores(subset, moves, w):
                    groups.append(subset)
        return [
            [location(self.engine.compiled, "candidate", p) for p in subset]
            for subset in groups
        ]

"""Derive explicit expression reads, effect writes, and action triggers from the AST."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TypedDict

from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.dsl.schema import (
    ContributionEffect,
    Effect,
    Model,
    RewardEffect,
    SemanticProperty,
)
from rulebreak.dsl.source import Path
from rulebreak.engine import Trace


class Node(TypedDict):
    id: str
    label: str
    kind: str
    line: int
    column: int
    path: list[str | int]
    highlighted: bool


class Edge(TypedDict):
    source: str
    target: str
    kind: str
    highlighted: bool


class Graph(TypedDict):
    nodes: list[Node]
    edges: list[Edge]
    cycles: list[list[str]]
    truncated: bool


def _finish_order(adjacency: dict[str, list[str]]) -> list[str]:
    seen: set[str] = set()
    order = []
    for node in adjacency:
        stack = [(node, False)]
        while stack:
            current, leaving = stack.pop()
            if leaving:
                order.append(current)
            elif current not in seen:
                seen.add(current)
                stack.append((current, True))
                stack.extend((other, False) for other in adjacency[current])
    return order


def _cycles(nodes: Iterable[str], edges: list[Edge]) -> list[list[str]]:
    # Iterative Kosaraju traversal also handles graphs deeper than Python's call stack.
    forward: dict[str, list[str]] = {n: [] for n in nodes}
    reverse: dict[str, list[str]] = {n: [] for n in forward}
    for edge in edges:
        a, b = edge["source"], edge["target"]
        forward[a].append(b)
        reverse[b].append(a)
    seen: set[str] = set()
    result = []
    for node in reversed(_finish_order(forward)):
        if node in seen:
            continue
        members = []
        pending = [node]
        seen.add(node)
        while pending:
            current = pending.pop()
            members.append(current)
            for other in reverse[current]:
                if other not in seen:
                    seen.add(other)
                    pending.append(other)
        if len(members) > 1 or node in forward[node]:
            result.append(sorted(members))
    return sorted(result)


class _Builder:
    def __init__(
        self, compiled: Compiled, active: set[str], node_limit: int, edge_limit: int
    ):
        self.compiled, self.active = compiled, active
        self.node_limit, self.edge_limit = node_limit, edge_limit
        self.nodes: dict[str, Node] = {}
        self.edges: dict[tuple[str, str, str], Edge] = {}
        self.truncated = False

    def node(self, key: str, label: str, kind: str, path: Path) -> None:
        if len(self.nodes) == self.node_limit:
            self.truncated = True
            return
        line, column = self.compiled.spans[path]
        self.nodes[key] = Node(
            id=key,
            label=label,
            kind=kind,
            path=list(path),
            line=line,
            column=column,
            highlighted=key in self.active,
        )

    def edge(self, source: str, target: str, kind: str, owner: str) -> None:
        key = (source, target, kind)
        if key in self.edges:
            return
        if (
            source not in self.nodes
            or target not in self.nodes
            or len(self.edges) == self.edge_limit
        ):
            self.truncated = True
            return
        highlighted = owner in self.active
        self.edges[key] = Edge(
            source=source, target=target, kind=kind, highlighted=highlighted
        )
        if highlighted:
            self.nodes[source]["highlighted"] = self.nodes[target]["highlighted"] = True

    def reads(self, scope: dict[str, str], target: str, path: Path) -> None:
        self.read_names(scope, target, self.compiled.expressions[path].refs)

    def read_names(
        self, scope: dict[str, str], target: str, names: Iterable[str]
    ) -> None:
        # Undeclared required moves and the default undecided result have no YAML node.
        for ref in sorted(set(names) & scope.keys()):
            source = scope[ref]
            if source == "actor:active_player" and source not in self.nodes:
                self.node(source, "active_player", "actor", ("actors",))
            self.edge(source, target, "read", target)


def action_references(duty: SemanticProperty) -> set[str]:
    """Collect the trigger, fulfillment, reset, and prerequisite action names."""
    return {
        name
        for name in (
            duty.action,
            duty.reset_action,
            duty.fulfill_action,
            *duty.prerequisite_actions,
        )
        if name is not None
    }


def effect_target(effect: Effect) -> tuple[str, str, str]:
    """Return the written field, value expression key, and visible clause label."""
    if isinstance(effect, RewardEffect):
        return "reward", "add_reward", "add_reward"
    if isinstance(effect, ContributionEffect):
        return effect.add_contribution, "value", f"add {effect.add_contribution}"
    return effect.set, "value", f"set {effect.set}"


def _obligations(graph: _Builder, model: Model, variables: dict[str, str]) -> None:
    binder = PropertyBinder(model)
    for i, duty in enumerate(model.obligations):
        target = f"obligations.{i}"
        graph.node(target, duty.id, "constraint", ("obligations", i))
        for name in sorted(action_references(duty)):
            if name in binder.actions:
                graph.edge(f"action:{name}", target, "trigger", target)

        action = binder.actions.get(duty.action or "")
        scope = variables.copy()
        if duty.action:
            scope.update(
                {
                    prefix + name: value
                    for name, value in variables.items()
                    for prefix in ("pre_", "post_")
                }
            )
        if action:
            scope.update({name: f"param:{action.id}:{name}" for name in action.params})
        bound = binder.bind(duty)
        reads = set(duty.fields)
        if duty.rotation:
            reads.add(duty.rotation.field)
        reads.update(bound.exempt.refs)
        scoped_reads = set(duty.params) if action else set()
        if duty.kind == "response":
            reads.update(bound.when.refs | bound.expect.refs)
        else:
            scoped_reads.update(bound.when.refs | bound.expect.refs)
        scoped_reads.update(bound.balance.refs)
        graph.read_names(variables, target, reads)
        graph.read_names(scope, target, scoped_reads)


def build_graph(
    compiled: Compiled,
    trace: Trace | None = None,
    *,
    max_nodes: int = 256,
    max_edges: int = 1024,
) -> Graph:
    """Return the visible dependency graph with SCCs and original YAML locations.

    A highlighted edge belongs to an observed action guard or a fired effect. Read
    edges enumerate the expression's static references; an individual Boolean
    operand may short-circuit during evaluation. Cycles describe the visible graph.
    """
    if (
        type(max_nodes) is not int
        or type(max_edges) is not int
        or not 1 <= max_nodes <= 4096
        or not 1 <= max_edges <= 16384
    ):
        raise ValueError("Use 1..4096 nodes and 1..16384 edges.")
    if trace is not None and trace.final.revision_hash != compiled.digest:
        raise ValueError("Trace and graph belong to different rule revisions.")
    active: set[str] = set()
    if trace is not None:
        for step in trace.steps:
            if step.guard is not None:
                active.add(f"action:{step.move.action}")
            active.update(event.rule_id for event in step.effects if event.fired)
    graph = _Builder(compiled, active, max_nodes, max_edges)
    model = compiled.model
    variables = {"reward": "reward", "active_player": "actor:active_player"}
    graph.node("reward", "reward", "reward", ("reward",))
    for kind, names in (
        ("state", sorted(model.state)),
        ("contribution", sorted(model.contribution)),
    ):
        for name in names:
            key = f"{kind}:{name}"
            variables[name] = key
            graph.node(key, name, kind, (kind, name))
    for i, action in enumerate(model.actions):
        path: Path = ("actions", i)
        action_id = f"action:{action.id}"
        graph.node(action_id, action.id, "action", path)
        scope = variables.copy()
        for name in sorted(action.params):
            scope[name] = f"param:{action.id}:{name}"
            graph.node(scope[name], name, "parameter", (*path, "params", name))
        graph.reads(scope, action_id, (*path, "guard"))
        for j, effect in enumerate(action.effects):
            rule = f"{action.id}.effects.{j}"
            effect_path = (*path, "effects", j)
            name, field, label = effect_target(effect)
            graph.node(rule, label, "rule", effect_path)
            graph.edge(action_id, rule, "trigger", rule)
            graph.reads(scope, rule, (*effect_path, "if"))
            graph.reads(scope, rule, (*effect_path, field))
            graph.edge(rule, scope[name], "write", rule)
            if isinstance(effect, (RewardEffect, ContributionEffect)):
                graph.edge(scope[name], rule, "read", rule)
    constraints: list[tuple[str, Path]] = [
        (f"invariants.{i}", ("invariants", i)) for i in range(len(model.invariants))
    ]
    constraints.extend(
        (name, (name,))
        for name in ("endpoint", "terminal")
        if (name,) in compiled.spans
    )
    for key, path in constraints:
        graph.node(key, key, "constraint", path)
        graph.reads(variables, key, path)
    for i, outcome in enumerate(model.outcomes):
        key = f"outcomes.{i}"
        graph.node(key, outcome.id, "constraint", ("outcomes", i))
        graph.reads(variables, key, ("outcomes", i, "when"))
    if model.outcomes and "game_result" not in variables:
        variables["game_result"] = "view:outcome"
        graph.node("view:outcome", "승패", "constraint", ("outcomes",))
        for i in range(len(model.outcomes)):
            graph.edge(f"outcomes.{i}", "view:outcome", "read", "view:outcome")
    _obligations(graph, model, variables)
    nodes, edges = list(graph.nodes.values()), list(graph.edges.values())
    return Graph(
        nodes=nodes,
        edges=edges,
        cycles=_cycles(graph.nodes, edges),
        truncated=graph.truncated,
    )

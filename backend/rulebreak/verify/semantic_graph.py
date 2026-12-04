"""Closed-component and reachability certificates for completely enumerated game graphs."""

from __future__ import annotations

import hashlib
import json
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from dataclasses import astuple

from .board_types import Choice, World
from .semantic_types import GraphCertificate

Edges = list[list[tuple[int, Choice]]]


def sinks(edges: Edges, check_time: Callable[[], None]) -> Iterator[set[int]]:
    """Iterative Kosaraju decomposition. Require closure, including every branching exit."""
    reverse: list[list[int]] = [[] for _ in edges]
    for i, row in enumerate(edges):
        check_time()
        for j, _ in row:
            reverse[j].append(i)
    order: list[int] = []
    seen: set[int] = set()
    for root in range(len(edges)):
        if root in seen:
            continue
        stack = [(root, 0)]
        seen.add(root)
        while stack:
            check_time()
            node, k = stack[-1]
            if k == len(edges[node]):
                order.append(node)
                stack.pop()
                continue
            dst = edges[node][k][0]
            stack[-1] = (node, k + 1)
            if dst not in seen:
                seen.add(dst)
                stack.append((dst, 0))
    seen.clear()
    for root in reversed(order):
        if root in seen:
            continue
        pending = [root]
        members = {root}
        seen.add(root)
        while pending:
            check_time()
            for node in reverse[pending.pop()]:
                if node not in seen:
                    members.add(node)
                    seen.add(node)
                    pending.append(node)
        if all(dst in members for node in members for dst, _ in edges[node]):
            yield members


def _lap(
    edges: Edges, start: int, budget: int, check_time: Callable[[], None]
) -> list[Choice] | None:
    """Recover a shortest nonempty cycle from an entry to a closed SCC."""
    pending = deque([(start, 0)])
    prev: dict[int, tuple[int, Choice]] = {}
    while pending:
        check_time()
        node, length = pending.popleft()
        for dst, choice in edges[node]:
            if dst == start:
                path = [choice]
                while node != start:
                    node, choice = prev[node]
                    path.append(choice)
                return path[::-1]
            if length + 1 < budget and dst not in prev:
                prev[dst] = (node, choice)
                pending.append((dst, length + 1))
    return None


def shortest_lasso(
    edges: Edges,
    components: list[set[int]],
    depths: list[int],
    limit: int,
    check_time: Callable[[], None],
) -> tuple[int, list[Choice], set[int]] | None:
    """Minimize prefix plus cycle length across all closed nonterminal components."""
    component = {node: group for group in components for node in group}
    best = None
    # Node IDs follow BFS discovery order, hence nondecreasing prefix lengths.
    for node in sorted(component):
        check_time()
        budget = limit - depths[node]
        if budget < 1:
            break
        cycle = _lap(edges, node, budget, check_time)
        if cycle is not None:
            best = (node, cycle, component[node])
            limit = depths[node] + len(cycle) - 1
    return best


def certificate(
    worlds: list[World],
    edges: Edges,
    members: Iterable[int],
    check_time: Callable[[], None],
) -> GraphCertificate:
    """Digest complete monitor states and their labeled successor rows in BFS order."""
    digest = hashlib.sha256()
    count = n_edges = 0
    for node in sorted(members):
        check_time()
        state, _, memory = worlds[node]
        row = [(dst, astuple(choice.candidate)) for dst, choice in edges[node]]
        digest.update(
            json.dumps(
                (node, astuple(state), memory, row), separators=(",", ":")
            ).encode()
        )
        digest.update(b"\n")
        count += 1
        n_edges += len(row)
    return GraphCertificate(members=count, edges=n_edges, digest=digest.hexdigest())

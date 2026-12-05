"""Independent finite-graph oracle. Only the historical evaluator, never the product, is imported."""

from __future__ import annotations

import ast
import json
import sys
from collections import deque
from functools import cached_property
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[3]
sys.path[:0] = [str(ROOT / "benchmarks"), str(ROOT / "benchmarks/v2")]
import evidence
from oracle import Reference, expression, move

LEGACY_EVIDENCE = evidence


def key(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def same(left, right):
    return key(left) == key(right)


def load(path):
    return json.loads(path.read_bytes())


def read_model(ident):
    return load(BASE / "inputs/models" / (ident + ".json"))


def read_contract(ident):
    return load(BASE / "inputs/contracts" / (ident + ".json"))


def names(source):
    if not isinstance(source, str):
        return set()
    return {
        n.id
        for n in ast.walk(ast.parse(source, mode="eval"))
        if isinstance(n, ast.Name) and n.id not in {"true", "false", "True", "False"}
    }


def terminal(ref, pos):
    return all(
        expression(ref.model.get("terminal", False), row) for row in pos.values()
    )


def views(ref, pos):
    return {
        actor: {
            "state": {k: v[k] for k in ref.model["state"]},
            "reward": v["reward"],
            "contribution": {k: v[k] for k in ref.model["contribution"]},
            "terminal": bool(expression(ref.model.get("terminal", False), v)),
        }
        for actor, v in pos.items()
    }


class Graph:
    """Close every reachable board with every grounded legal decision. Keep shortest prefixes."""

    def __init__(self, model):
        self.ref = Reference(model)
        if len(model["actors"]) != 1 or model.get("setup") or model.get("outcomes"):
            raise ValueError(
                "The preregistered scalar event oracle supports one actor without setup/outcomes"
            )
        self.choices = sorted(
            self.ref.grounded(),
            key=lambda m: (m["actor"], m["action"], key(m["params"])),
        )
        self.initial = key(self.ref.initial)
        self.positions = {self.initial: self.ref.initial}
        self.words = {self.initial: []}
        self.edges = {}
        self.terminals = set()
        todo = deque([self.initial])
        while todo:
            node = todo.popleft()
            pos = self.positions[node]
            if terminal(self.ref, pos):
                self.terminals.add(node)
            self.edges[node] = {}
            for m in self.choices:
                following, ok = self.ref.step(pos, m)
                if not ok:
                    continue
                dst = key(following)
                self.edges[node][m["action"]] = dst
                if dst not in self.positions:
                    if len(self.positions) >= 12000:
                        raise ValueError(
                            "Independent closure exceeds registered 12000 states"
                        )
                    self.positions[dst] = following
                    self.words[dst] = self.words[node] + [m["action"]]
                    todo.append(dst)

    @cached_property
    def sinks(self):
        # A nonempty SCC is closed iff every reachable node can also return to it.
        reverse = {k: set() for k in self.positions}
        for s, row in self.edges.items():
            for d in row.values():
                reverse[d].add(s)

        def reach(start, edges):
            reached = {start}
            pending = [start]
            while pending:
                new = set(edges[pending.pop()]) - reached
                reached.update(new)
                pending.extend(new)
            return reached

        edges = {k: set(row.values()) for k, row in self.edges.items()}
        unseen = set(edges)
        sinks = []
        while unseen:
            k = next(iter(unseen))
            forward = reach(k, edges)
            component = forward & reach(k, reverse)
            unseen.difference_update(component)
            if (
                forward == component
                and edges[k]
                and component.isdisjoint(self.terminals)
            ):
                sinks.append(component)
        return sinks

    def graph_breach(self, t, pos=None):
        kind = t["kind"]
        if kind in {"unreachable", "reachability"}:
            return not any(
                expression(t["expect"], p[self.ref.default])
                for p in self.positions.values()
            )
        if kind == "deadlock":
            nodes = [key(pos)] if pos is not None else self.positions
            return any(k not in self.terminals and not self.edges[k] for k in nodes)
        if kind == "closed_cycle":
            return any(pos is None or key(pos) in group for group in self.sinks)
        raise ValueError(kind)

    def shortest_breach(self, t):
        if t["kind"] in {"unreachable", "reachability"}:
            return [] if self.graph_breach(t) else None
        if t["kind"] in {"deadlock", "closed_cycle", "state", "invariant"}:
            for k, pos in self.positions.items():
                if target_edge(self, t, pos, None, pos, True):
                    return self.words[k]
            return None
        for k, pos in self.positions.items():
            for m in self.choices:
                following, ok = self.ref.step(pos, m)
                if target_edge(self, t, pos, m, following, ok):
                    return self.words[k] + [m["action"]]
        return None


def env(ref, pos, m, after):
    actor = m["actor"] if m else ref.default
    pre = {"active_player": actor, **pos[actor]}
    post = {"active_player": actor, **after[actor]}
    old = pre | {"pre_" + k: v for k, v in pre.items()} | (m["params"] if m else {})
    new = old | post | {"post_" + k: v for k, v in post.items()}
    return old, new


def target_edge(graph, t, before, m, after, ok):
    kind = t["kind"]
    if kind in {"closed_cycle", "unreachable", "reachability", "deadlock"}:
        return graph.graph_breach(t, after)
    old, new = env(graph.ref, before, m, after)
    if kind in {"state", "invariant"}:
        return bool(
            expression(t.get("when", True), new) and not expression(t["expect"], new)
        )
    if (
        m is None
        or m["action"] != t["action"]
        or not expression(t.get("when", True), old)
    ):
        return False
    if kind == "transition":
        return ok and not expression(t["expect"], new)
    if kind == "permission":
        # Terminal closure globally disables all event actions; permissions concern live events.
        if terminal(graph.ref, before):
            return False
        expected = bool(expression(t["expect"], old))
        return expected != ok and not (
            t.get("criterion") == "precondition" and expected
        )
    raise ValueError("Unsupported target kind " + kind)


def target_word(graph, t, word, *, clean=False):
    states, allowed = graph.ref.replay(word)
    if not clean and not all(allowed[:-1]):
        return False
    m = move(word[-1], graph.ref.default) if word else None
    return target_edge(
        graph,
        t,
        states[-2] if word else states[0],
        m,
        states[-1],
        allowed[-1] if word else True,
    )


def protected(graph, item):
    states, decisions = graph.ref.replay(item["actions"])
    expected = item["expected"]
    observed = views(graph.ref, states[-1])[graph.ref.default]
    tests = [same(decisions, expected.get("allowed", [True] * len(decisions)))]
    for name, value in expected.items():
        if name == "allowed":
            continue
        if name in {"state", "contribution"}:
            tests += [same(observed[name].get(k), v) for k, v in value.items()]
        else:
            tests.append(name in observed and same(observed[name], value))
    return {
        "actions": item["actions"],
        "expected": expected,
        "allowed": decisions,
        "final": observed,
        "passed": all(tests),
    }


def opportunities(graph, p):
    """Count distinct applicable board/choice pairs; a state measured once, including the initial board."""
    kind = p["kind"]
    if kind in {"closed_cycle", "deadlock"}:
        return len(graph.positions) - (
            len(graph.terminals) if kind == "deadlock" else 0
        )
    applications = 0
    for pos in graph.positions.values():
        row = pos[graph.ref.default]
        if kind in {"invariant", "terminal", "reachability"}:
            applications += bool(expression(p.get("when", True), row))
            continue
        if kind not in {
            "transition",
            "permission",
            "resource_growth",
            "resource_conservation",
            "action_limit",
        }:
            raise ValueError("Unregistered coverage kind " + kind)
        if p.get("prerequisite_actions"):
            raise ValueError("Unregistered history-sensitive contract")
        for m in graph.choices:
            if p.get("action", m["action"]) != m["action"]:
                continue
            after, ok = graph.ref.step(pos, m)
            if not ok and kind != "permission":
                continue
            old, _ = env(graph.ref, pos, m, after)
            if not expression(p.get("when", True), old):
                continue
            if p.get("criterion") in {"ownership", "precondition"} and expression(
                p["expect"], old
            ):
                continue
            applications += 1
    return applications

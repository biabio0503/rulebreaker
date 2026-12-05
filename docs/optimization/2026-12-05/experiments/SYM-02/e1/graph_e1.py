"""Recompute a closed-cycle certificate with the independent v1 game interpreter."""

import hashlib
import json
from collections import deque

from collect_e1 import canonical


def cycle_claim(oracle, states, allowed, witness, terminal, revision):
    # synthetic-v1 contains no declared temporal monitors. Do not silently
    # collapse future models with live response counters into board states.
    if oracle.model.get("obligations"):
        raise ValueError("closed-cycle scorer only supports monitor-free v1 models")
    moves = sorted(
        oracle.grounded(),
        key=lambda m: (
            m["actor"],
            m["action"],
            tuple((n, type(v).__name__, v) for n, v in sorted(m["params"].items())),
        ),
    )
    positions = [oracle.initial]
    ids = {canonical(positions[0]): 0}
    edges = []
    for position in positions:
        row = []
        for m in moves:
            following, ok = oracle.step(position, m)
            if ok:
                key = canonical(following)
                if key not in ids:
                    ids[key] = len(positions)
                    positions.append(following)
                row.append(
                    (ids[key], (m["actor"], m["action"], sorted(m["params"].items())))
                )
        edges.append(row)
    start = witness.get("loop_start")
    if not (
        type(start) is int
        and 0 <= start < len(allowed)
        and all(allowed)
        and canonical(states[start]) == canonical(states[-1])
    ):
        return False
    origin = ids[canonical(states[start])]
    pending = deque([origin])
    members = {origin}
    while pending:
        for dest, _ in edges[pending.popleft()]:
            if dest not in members:
                pending.append(dest)
                members.add(dest)
    # All nodes reachable from the loop must return to it.
    returning = {origin}
    while True:
        old = len(returning)
        returning.update(
            node
            for node in members
            if any(dest in returning for dest, _ in edges[node])
        )
        if len(returning) == old:
            break
    if returning != members or any(
        terminal(oracle, positions[node]) for node in members
    ):
        return False
    actors = sorted(oracle.model["actors"])
    fields = oracle.model["state"]
    shared = sorted(k for k, d in fields.items() if d.get("scope") == "shared")
    local = sorted(set(fields) - set(shared))
    counters = sorted(oracle.model["contribution"])
    digest = hashlib.sha256()
    for node in sorted(members):
        view = positions[node]
        layout = [
            revision,
            [view[actors[0]][k] for k in shared],
            [[view[a][k] for k in local] for a in actors],
            [view[a]["reward"] for a in actors],
            [[view[a][k] for k in counters] for a in actors],
        ]
        digest.update(
            json.dumps([node, layout, [], edges[node]], separators=(",", ":")).encode()
            + b"\n"
        )
    cert = {
        "members": len(members),
        "edges": sum(len(edges[i]) for i in members),
        "digest": digest.hexdigest(),
    }
    return (
        canonical(witness.get("certificate")) == canonical(cert)
        and witness.get("first_violation_step") is None
        and witness.get("expected") == "progress exit"
        and witness.get("actual") == "closed nonterminal component"
        and canonical(witness.get("observed"))
        == canonical({"component_states": len(members)})
    )

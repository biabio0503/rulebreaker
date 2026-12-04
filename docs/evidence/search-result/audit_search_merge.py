"""Independent development models. Compare exact search with unmerged words and raw history.

Run with PYTHONPATH=backend .venv/bin/python <this script> from the repository.
The oracle imports only the compiler, request type and public verification entry point.
"""

from __future__ import annotations

import hashlib
import json
from itertools import product

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic


def model(actors, state, actions, ceiling, initial=0):
    return compile_model(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "courier",
                "actors": actors,
                "state": state,
                "reward": {"min": 0, "max": ceiling, "initial": initial},
                "contribution": {
                    "tokens": {"min": 0, "max": ceiling, "initial": initial}
                },
                "actions": actions,
                "normal_actions": [],
            },
            sort_keys=False,
        )
    )


def pack(result):
    # Includes initial state, all trace frames, timings, causes and source locations.
    wire = result.model_dump_json()
    return hashlib.sha256(wire.encode()).hexdigest()


def guards(depth):
    return {"depth": depth, "states": 12_000, "transitions": 100_000, "seconds": 3}


def monitor_case(players, renamed, reversed_declaration, initial_exception, depth):
    actors = ["elm", "ash", "oak"][:players]
    signal, inspect, redeem, clear = (
        ("ping", "peek", "pay", "clear")
        if not renamed
        else ("request", "review", "collect", "release")
    )
    field = "holiday" if not renamed else "paused"
    actions = [signal, inspect, redeem, clear]
    ordered = actions[::-1] if reversed_declaration else actions
    dut = model(
        actors[::-1] if reversed_declaration else actors,
        {field: {"type": "bool", "initial": initial_exception, "scope": "shared"}},
        [{"id": a, "effects": []} for a in ordered],
        8,
    )
    duties = [
        {
            "id": "timely",
            "kind": "response",
            "criterion": "required_action",
            "action": signal,
            "fulfill_action": clear,
            "expect": True,
            "exempt_when": field,
            "within": 2,
        },
        {
            "id": "quota",
            "kind": "action_limit",
            "action": inspect,
            "reset_action": clear,
            "limit": 1,
        },
        {
            "id": "combo",
            "kind": "transition",
            "criterion": "interaction",
            "action": redeem,
            "prerequisite_actions": [signal, inspect],
            "reset_action": clear,
            "expect": False,
        },
        {"id": "safety", "kind": "invariant", "expect": True},
    ]
    request = SemanticRequest(
        mode="intent",
        properties=duties[::-1] if reversed_declaration else duties,
        bounds=guards(depth),
    )
    choices = tuple(sorted(product(actors, actions)))
    visits = 0
    worlds = set()
    expected = {}
    first_layer_hits = set()
    for length in range(depth + 1):
        for word in product(choices, repeat=length):
            visits += 1
            observations = []
            memories = []
            for actor in sorted(actors):
                # Interpret a complete history independently. No product monitor, traversal,
                # transition function, memoization, or early pruning is used.
                boundary = max(
                    (t for t, m in enumerate(word) if m == (actor, clear)), default=-1
                )
                since_reset = [
                    (j, a)
                    for j, (who, a) in enumerate(word)
                    if who == actor and j > boundary
                ]
                signals = [j for j, a in since_reset if a == signal]
                covered = bool(
                    signals
                    and any(j > signals[0] and a == inspect for j, a in since_reset)
                )
                age = (
                    -1
                    if initial_exception or not signals
                    else min(2, length - 1 - signals[0])
                )
                quota = min(2, sum(a == inspect for _, a in since_reset))
                memories.append((age, quota, int(bool(signals)) + int(covered)))
                if age == 2:
                    observations.append(("timely", actor, True, False))
                if word and word[-1] == (actor, inspect) and quota == 2:
                    observations.append(("quota", actor, 1, 2))
                if word and word[-1] == (actor, redeem) and covered:
                    observations.append(("combo", actor, True, False))
            worlds.add(tuple(memories))
            for key, actor, value, actual in observations:
                expected.setdefault(key, (word, actor, value, actual))
                if length <= 1:
                    first_layer_hits.add(key)
    result = verify_semantic(dut, request)
    assert len(worlds) == result.states, (len(worlds), result.states)
    actual = {
        w.property_id: (
            tuple((m.actor, m.action) for m in w.moves),
            w.actor,
            w.expected,
            w.actual,
        )
        for w in result.findings
    }
    assert expected == actual, (expected, actual)
    assert all(w.first_violation_step == len(w.moves) for w in result.findings)
    return {
        "family": "history",
        "players": players,
        "renamed": renamed,
        "reversed": reversed_declaration,
        "exempt": initial_exception,
        "depth": depth,
        "words": visits,
        "worlds": len(worlds),
        "physical_states": 1,
        "false_merge_lost": sorted(expected.keys() - first_layer_hits),
        "hits": {k: len(v[0]) for k, v in actual.items()},
        "reason": result.reason,
        "wire_sha256": pack(result),
    }


def paired_case(players, limit, initial, allowed, carrier, reversed_declaration, depth):
    actors = ["elm", "ash", "oak"][:players]
    field = "tokens" if carrier == "contribution" else "reward"
    policy = {
        "required": ["*"],
        "allowed": [("contribution.tokens" if carrier == "contribution" else "reward")],
    }
    if allowed:
        policy["allowed"].append("permission")
    q = SemanticRequest(mode="reference", reference_policy=policy, bounds=guards(depth))
    delta = (
        {"add_contribution": "tokens", "value": 1}
        if carrier == "contribution"
        else {"add_reward": 1}
    )

    # The two sides share the same admission rule. Only the reference advances its private ledger.
    def edition(reference):
        actions = [
            {
                "id": "load",
                "effects": [{**delta, "if": f"{field} < {limit}"}] if reference else [],
            },
            {"id": "inspect", "guard": f"{field} == {limit}", "effects": []},
        ]
        return model(
            actors,
            {},
            actions[::-1] if reversed_declaration else actions,
            limit,
            initial,
        )

    c, r = edition(False), edition(True)
    choices = sorted(product(actors, ("load", "inspect")))
    worlds, expected = set(), {}
    first_layer_hits = set()
    frontier = [()]
    attempts = denied = legal_words = 0
    for length in range(depth + 1):
        layer = []
        for word in frontier:
            legal_words += 1
            balance = tuple(
                min(limit, initial + word.count((actor, "load"))) for actor in actors
            )
            worlds.add(balance)
            if length == depth:
                continue
            for actor, action in choices:
                child = (*word, (actor, action))
                attempts += 1
                if action == "load" or initial == limit:
                    layer.append(child)
                else:
                    denied += 1
                    if balance[actors.index(actor)] == limit and not allowed:
                        expected.setdefault(actor, child)
                        if not word:
                            first_layer_hits.add(actor)
        frontier = layer
    result = verify_semantic(c, q, reference=r)
    actual = {
        w.actor: tuple((m.actor, m.action) for m in w.moves) for w in result.findings
    }
    assert all(
        w.property_id == "permission"
        and w.expected is True
        and w.actual is False
        and w.trace[-1].reason == "GUARD_FALSE"
        and w.reference_trace[-1].allowed
        for w in result.findings
    )
    assert expected == actual and len(worlds) == result.states, (
        expected,
        actual,
        len(worlds),
        result,
    )
    if (
        not actual
        and allowed
        and depth > players * (limit - initial)
        and initial < limit
    ):
        assert (
            result.status == "INCONCLUSIVE"
            and result.reason == "unmatched_edition_branch"
        )
    return {
        "family": "editions",
        "players": players,
        "limit": limit,
        "initial": initial,
        "allowed": allowed,
        "carrier": carrier,
        "reversed": reversed_declaration,
        "depth": depth,
        "words": legal_words,
        "worlds": len(worlds),
        "attempts": attempts,
        "denied": denied,
        "candidate_states": 1,
        "false_merge_lost": sorted(expected.keys() - first_layer_hits),
        "reason": result.reason,
        "hits": {k: len(v) for k, v in actual.items()},
        "wire_sha256": pack(result),
    }


if __name__ == "__main__":
    cases = [
        monitor_case(n, rename, reverse, exempt, depth)
        for n, rename, reverse, exempt in [
            (1, False, False, False),
            (2, True, True, False),
            (3, True, False, False),
            (2, False, True, True),
        ]
        for depth in [1, 2, 3, 4]
    ] + [
        paired_case(n, cap, initial, exc, carrier, reverse, depth)
        for n, cap, initial, exc, carrier, reverse in [
            (1, 3, 0, False, "contribution", False),
            (2, 3, 1, False, "contribution", True),
            (2, 2, 0, False, "reward", False),
            (1, 3, 1, True, "reward", True),
            (3, 3, 3, False, "contribution", True),
        ]
        for depth in [2, 3, 4, 5]
    ]
    print(json.dumps(cases, indent=2))

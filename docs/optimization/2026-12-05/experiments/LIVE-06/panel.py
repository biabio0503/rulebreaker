"""Frozen independent finite transition tables and separately specified DSL fixtures."""

from __future__ import annotations

import json


def set_place(value, when=True):
    return {"set": "p", "value": value, "if": when}


def action(name, guard=True, *effects):
    return {"id": name, "guard": guard, "effects": list(effects)}


def fixture(actions, terminal="p == 3", *, state=None, **extra):
    return {
        "schema_version": 1,
        "id": "tiny_board",
        "actors": ["seat"],
        "state": state
        or {
            "p": {"type": "int", "scope": "shared", "min": 0, "max": 4, "initial": 0},
            "locked": {"type": "bool", "initial": False},
        },
        "reward": {"min": 0, "max": 2, "initial": 0},
        "contribution": {"stamp": {"min": 0, "max": 1, "initial": 0}},
        "actions": actions,
        "normal_actions": [],
        "terminal": terminal,
        **extra,
    }


def row(
    name,
    model,
    edges,
    ends=(),
    *,
    depth=12,
    split="dev",
    query="p == 3",
    key="p",
    normal=False,
    outcomes=None,
    fired=None,
    risk=(),
    terminals=None,
    targets=None,
):
    return {
        "name": name,
        "source": json.dumps(model),
        "edges": edges,
        "ends": list(ends),
        "depth": depth,
        "split": split,
        "query": query,
        "key": key,
        "normal": normal,
        "outcomes": outcomes or {},
        "fired": fired or {},
        "risk": list(risk),
        "terminal_values": terminals,
        "targets": targets,
    }


def cases():
    return [
        row(
            "dormant",
            fixture(
                [
                    action("blocked", "p == 2"),
                    action("start", "p == 0", set_place(1)),
                    action(
                        "finish",
                        "p == 1",
                        set_place(3),
                        {"if": "p == 4", "add_reward": 1},
                    ),
                ]
            ),
            {0: {"start": 1}, 1: {"finish": 3}, 3: {}},
            [3],
            fired={"finish.effects.1": False},
        ),
        row(
            "initial_only",
            fixture(
                [
                    action("start", "p == 0", set_place(1)),
                    action("finish", "p == 1", set_place(3)),
                ]
            ),
            {0: {"start": 1}, 1: {"finish": 3}, 3: {}},
            [3],
            normal=True,
        ),
        row(
            "cycle_exit",
            fixture([action("wait"), action("finish", True, set_place(3))]),
            {0: {"wait": 0, "finish": 3}, 3: {}},
            [3],
            normal=True,
        ),
        row(
            "closed_ring",
            fixture(
                [
                    action("flip", "p == 0", set_place(1)),
                    action("back", "p == 1", set_place(0)),
                ]
            ),
            {0: {"flip": 1}, 1: {"back": 0}},
        ),
        row(
            "two_labels",
            fixture([action("red"), action("blue")]),
            {0: {"red": 0, "blue": 0}},
        ),
        row(
            "choice_of_trap",
            fixture(
                [
                    action("risk", "p == 0", set_place(1)),
                    action("loop", "p == 1"),
                    action("finish", "p == 0", set_place(3)),
                ]
            ),
            {0: {"risk": 1, "finish": 3}, 1: {"loop": 1}, 3: {}},
            [3],
        ),
        row(
            "shadowed_ending",
            fixture(
                [action("finish", True, set_place(3))],
                False,
                outcomes=[
                    {"id": "first", "when": "p == 3", "result": "win"},
                    {"id": "later", "when": "p == 3", "result": "draw"},
                ],
            ),
            {0: {"finish": 3}, 3: {}},
            [3],
            outcomes={"first": True, "later": False},
        ),
        row(
            "horizon",
            fixture([action("advance", "p < 3", set_place("p + 1"))]),
            {0: {"advance": 1}, 1: {"advance": 2}, 2: {"advance": 3}, 3: {}},
            [3],
            depth=2,
            split="validation",
        ),
        row(
            "frontier_exit",
            fixture(
                [
                    action("wait"),
                    action("go", "p < 2", set_place("p + 1")),
                    action("finish", "p == 2", set_place(3)),
                ]
            ),
            {
                0: {"wait": 0, "go": 1},
                1: {"wait": 1, "go": 2},
                2: {"wait": 2, "finish": 3},
                3: {},
            },
            [3],
            depth=1,
            split="validation",
        ),
        row(
            "ledger_key",
            fixture(
                [
                    action(
                        "stamp_it",
                        "stamp == 0",
                        {"add_contribution": "stamp", "value": 1},
                    ),
                    action("release", "stamp == 1", set_place(3)),
                ]
            ),
            {0: {"stamp_it": 1}, 1: {"release": 4}, 4: {}},
            [4],
            key="p+stamp",
            split="validation",
            normal=True,
        ),
        row(
            "rollback",
            fixture(
                [
                    action("invalid", True, set_place(1), {"add_reward": 3}),
                    action("finish", True, set_place(3)),
                ]
            ),
            {0: {"finish": 3}, 3: {}},
            [3],
            split="validation",
        ),
        row(
            "dead_end",
            fixture([action("enter", "p == 0", set_place(1))]),
            {0: {"enter": 1}, 1: {}},
            split="validation",
        ),
        row(
            "committed_branch",
            fixture([action("choose", "p == 0", set_place(3, "p == 0"))]),
            {0: {"choose": 3}, 3: {}},
            [3],
            normal=True,
            split="validation",
            fired={"choose.effects.0": True},
        ),
        row(
            "local_closed",
            fixture(
                [
                    action("enter", "p == 0", set_place(1)),
                    action("spin", "p == 1"),
                    action("go", "p == 0", set_place(2)),
                    action("next", "p == 2", set_place(4)),
                    action("finish", "p == 4", set_place(3)),
                ]
            ),
            {
                0: {"enter": 1, "go": 2},
                1: {"spin": 1},
                2: {"next": 4},
                4: {"finish": 3},
                3: {},
            },
            [3],
            depth=2,
            split="validation",
        ),
    ]

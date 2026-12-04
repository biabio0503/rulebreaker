"""Small finite models with one deliberately controlled difference per test dimension."""

from __future__ import annotations

from copy import deepcopy

TYPES = (
    "invariant",
    "resource_conservation",
    "resource_growth",
    "permission",
    "ownership",
    "action_limit",
    "precondition",
    "required_action",
    "action_order",
    "response",
    "turn_transition",
    "transition",
    "deadlock",
    "closed_cycle",
    "terminal",
    "victory",
    "reachability",
    "reward",
    "contradiction",
    "interaction",
)


def scenario(kind, *, defect=False, exception=False):
    """Return a structured model and independent obligations. All actions use shared state."""
    stage = {"type": "int", "scope": "shared", "min": 0, "max": 2, "initial": 0}
    owner = {
        "type": "enum",
        "scope": "shared",
        "values": ["east", "west"],
        "initial": "east",
    }
    prep = {
        "id": "prepare",
        "guard": "stage == 0",
        "effects": [{"set": "stage", "value": 1}],
    }
    close = {
        "id": "finish",
        "guard": "stage == 1",
        "effects": [
            {"set": "stage", "value": 2},
            {"set": "pieces", "value": 1},
            {"set": "bank", "value": 0},
            {"set": "turn", "value": "'west'"},
            {"add_reward": 1},
        ],
    }
    model = {
        "schema_version": 1,
        "id": "table",
        "actors": ["east"],
        "state": {
            "stage": stage,
            "pieces": deepcopy(stage),
            "bank": {**stage, "initial": 1},
            "turn": owner,
        },
        "reward": {"min": 0, "max": 3, "initial": 0},
        "contribution": {"work": {"min": 0, "max": 1, "initial": 0}},
        "actions": [prep, close],
        "normal_actions": [],
        "terminal": "stage == 2",
    }
    if exception:
        # A legitimate alternative ends play without preparing or taking the usual reward.
        model["actions"].append(
            {
                "id": "waive",
                "guard": "stage == 0",
                "effects": [{"set": "stage", "value": 2}],
            }
        )
    p = {"id": "duty", "kind": kind}
    props = [p]
    if kind == "invariant":
        p.update(expect="pieces <= 1")
    if kind in {"resource_conservation", "resource_growth"}:
        p.update(fields=["pieces", "bank"])
    if (
        kind
        in {
            "invariant",
            "resource_conservation",
            "resource_growth",
            "transition",
            "interaction",
        }
        and defect
    ):
        close["effects"][1]["value"] = 2
    if kind == "permission":
        p.update(action="finish", when="stage == 1", expect=True)
        if defect:
            close["guard"] = False
    if kind in {"ownership", "precondition"}:
        model["actors"].append("west")
        permit = "turn == active_player" if kind == "ownership" else "pieces == 0"
        p.update(kind="permission", criterion=kind, action="finish", expect=permit)
        if kind == "precondition":
            # Preparation changes the condition on a second reachable branch.
            model["actions"].append(
                {
                    "id": "reserve",
                    "guard": "stage == 0",
                    "effects": [
                        {"set": "pieces", "value": 1},
                        {"set": "stage", "value": 1},
                    ],
                }
            )
        if not defect:
            close["guard"] += " and " + permit
    if kind == "action_limit":
        p.update(action="finish", limit=1)
        if defect:
            close["effects"][0]["value"] = 1
    if kind in {"response", "required_action"}:
        p.update(kind="response", action="prepare", within=1, expect="stage == 2")
        if kind == "required_action":
            p.update(criterion=kind, fulfill_action="finish")
        if defect:
            # In the action case this reaches exactly the desired state via a different move.
            model["actions"].append(
                {
                    "id": "idle",
                    "guard": "stage == 1",
                    "effects": [
                        {"set": "stage", "value": 2 if kind == "required_action" else 1}
                    ],
                }
            )
    if kind == "action_order":
        p.update(
            kind="transition",
            criterion=kind,
            action="finish",
            prerequisite_actions=["prepare"],
        )
        if defect:
            close["guard"] = True
    if kind == "turn_transition":
        p.update(
            kind="transition",
            criterion=kind,
            action="finish",
            expect="post_turn != pre_turn",
        )
        if defect:
            close["effects"][3]["value"] = "'east'"
    if kind in {"transition", "interaction"}:
        p.update(
            kind="transition", action="finish", expect="post_pieces == pre_pieces + 1"
        )
        if kind == "interaction":
            p.update(criterion=kind, prerequisite_actions=["prepare"])
    if kind == "deadlock" and defect:
        close["guard"] = False
    if kind in {"closed_cycle", "reachability"} and defect:
        close["effects"] = []
    if kind == "reachability":
        p.update(expect="pieces == 1")
    if kind == "terminal":
        p.update(expect="stage == 2")
        if defect:
            model["terminal"] = False
    if kind == "victory":
        p.update(
            kind="invariant",
            criterion=kind,
            when="stage == 2",
            expect="game_result == 'win'",
        )
        model["outcomes"] = [
            {"id": "score", "when": "stage == 2", "result": "loss" if defect else "win"}
        ]
    if kind == "reward":
        p.update(
            kind="transition",
            criterion=kind,
            action="finish",
            expect="post_reward - pre_reward == 1",
        )
        if defect:
            close["effects"][-1]["add_reward"] = 2
    if kind == "contradiction":
        p.update(kind="permission", action="finish", when="stage == 1", expect=True)
        props.append(
            {
                "id": "other",
                "kind": "permission",
                "action": "finish",
                "when": "stage == 1" if defect else "stage == 0",
                "expect": False,
            }
        )
    return model, props

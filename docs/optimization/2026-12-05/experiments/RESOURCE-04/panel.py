"""Frozen supplementary corpus. Only rule text is sent to product workers."""

from __future__ import annotations

from dataclasses import dataclass

import yaml


@dataclass
class Case:
    identifier: str
    source: str
    weights: dict[str, int]
    target: str | None
    cause: tuple | None
    scenario: str


def cases(split):
    """Independent finite transfer specifications, including indistinguishable intent twins."""
    if split not in {"dev", "validation"}:
        raise ValueError(split)
    hold = split == "validation"
    names = ("oak", "clay", "flint") if hold else ("red", "blue", "amber")
    a, b, c = names
    u, v, t = ("frame", "wheel", "hinge") if hold else ("weave", "fold", "bind")
    k = 3 if hold else 2
    field = lambda initial: {
        "type": "int",
        "min": 0,
        "max": 18,
        "initial": initial,
        "scope": "shared",
    }

    def assign(name, value, gate=None):
        effect = {"set": name, "value": value}
        return effect if gate is None else dict(effect, **{"if": gate})

    def action(i, effects, guard=True):
        return {"id": i, "effects": effects, "guard": guard}

    def transfer(x, y, debit, credit, gate=None):
        return [assign(x, f"{x} - {debit}", gate), assign(y, f"{y} + {credit}", gate)]

    scenarios = (
        "transfer",
        "duplicate",
        "missing_debit",
        "missing_credit",
        "mint",
        "sink",
        "intentional_twin",
        "unrelated",
        "state_exchange",
        "conditional",
        "swap",
        "unreachable",
        "denied",
        "chain",
        "chain_leak",
        "two_outliers",
        "reward_penalty",
        "unlinked_omission",
        "unreachable_support",
    )
    for index, scenario in enumerate(scenarios):
        state = {a: field(6), b: field(2)}
        # Mixed shared and actor state, a single transition only changes the mover's local slot.
        state[b]["scope"] = "actor"
        guard = f"{a} >= {k} and {b} < 18"
        actions = [
            action(u, transfer(a, b, k, 1), guard),
            action(v, transfer(b, a, 1, k), f"{b} > 0 and {a} <= {18 - k}"),
        ]
        expected = {a: 1, b: k}
        target = cause = None
        if scenario in {"duplicate", "intentional_twin", "two_outliers"}:
            actions.append(action(t, transfer(a, b, k, 2), guard))
            if scenario != "intentional_twin":
                target, cause = t, ("actions", 2, "effects", 1, "value")
            if scenario == "two_outliers":
                actions += [
                    action("pour", transfer(a, b, k, 1), guard),
                    action("spill", transfer(a, b, k, 3), guard),
                ]
        elif scenario in {"missing_debit", "missing_credit", "unlinked_omission"}:
            losing = scenario == "missing_credit"
            effects = transfer(a, b, k, 1)
            actions.append(
                action(
                    t,
                    [effects[0 if losing else 1]],
                    True if scenario == "unlinked_omission" else guard,
                )
            )
            target, cause = t, ("actions", 2, "effects")
        elif scenario in {"mint", "sink"}:
            actions.append(
                action(t, [assign(b, f"{b} {'+' if scenario == 'mint' else '-'} 1")])
            )
        elif scenario == "reward_penalty":
            actions += [
                action(t, [{"add_reward": 1}]),
                action("tax", [{"add_reward": -1}]),
            ]
        elif scenario == "unrelated":
            state[c] = field(0)
            actions.append(action(t, [assign(c, f"{c} + 1")]))
        elif scenario == "state_exchange":
            actions = [
                action(u, [assign(a, 0), assign(b, f"{b} + {a}")]),
                action(v, [assign(a, f"{a} + {b}"), assign(b, 0)]),
                action(t, [assign(a, 0), assign(b, f"{b} + {a} + 1")]),
            ]
            expected, target, cause = (
                {a: 1, b: 1},
                t,
                ("actions", 2, "effects", 1, "value"),
            )
        elif scenario == "conditional":
            actions = [
                action(u, transfer(a, b, k, 1, f"{a} >= {k}")),
                action(v, transfer(b, a, 1, k, f"{b} > 0")),
                action(
                    t,
                    [
                        assign(a, f"{a} - {k}", f"{a} >= {k}"),
                        assign(b, f"{b} + 1", f"{a} < {k}"),
                    ],
                ),
            ]
            target, cause = t, ("actions", 2, "effects", 1, "if")
        elif scenario == "swap":
            actions = [
                action(u, [assign(a, b), assign(b, a)]),
                action(v, transfer(b, a, 1, 1)),
                action(t, transfer(a, b, 1, 1)),
            ]
            expected = {a: 1, b: 1}
        elif scenario in {"unreachable", "denied", "unreachable_support"}:
            actions.append(
                action(
                    t,
                    transfer(a, b, k, 3),
                    False if scenario == "unreachable" else guard,
                )
            )
            if scenario == "denied":
                actions[2]["effects"][1]["value"] = 19
            if scenario == "unreachable_support":
                actions[1]["guard"] = f"{a} < 0"
        elif scenario in {"chain", "chain_leak"}:
            state[c] = field(2)
            actions[1] = action(v, transfer(b, c, 1, 1))
            actions += [action("pack", transfer(c, a, 1, k))]
            expected[c] = k
            if scenario == "chain_leak":
                actions.append(action(t, transfer(a, b, k, 2), guard))
                target, cause = t, ("actions", 3, "effects", 1, "value")
        model = {
            "schema_version": 1,
            "id": "workshop",
            "actors": ["p", "q"] if hold else ["p"],
            "state": state,
            "reward": {"min": -5, "max": 5, "initial": 0},
            "contribution": {"marks": {"min": 0, "max": 5, "initial": 0}},
            "actions": actions,
            "normal_actions": [],
            "endpoint": True,
            "context": [],
            "invariants": [],
            "patch_allowlist": [],
        }
        yield Case(
            f"{split}-{index:02}",
            yaml.safe_dump(model, sort_keys=False),
            expected,
            target,
            cause,
            scenario,
        )

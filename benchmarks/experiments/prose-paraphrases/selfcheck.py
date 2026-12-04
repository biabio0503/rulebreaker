"""Tiny explicit-state mock AML games test the offline grader; they never enter the detector."""

import copy

import yaml
from design_oracle import CHOICES, INITIAL, terminal, transition
from score_protocol import matches_game


def table(name):
    initial = INITIAL[name]
    reachable = {initial}
    stack = [initial]
    while stack:
        p = stack.pop()
        for a in CHOICES[name]:
            n = transition(name, p, a)
            if n is not None and n not in reachable:
                reachable.add(n)
                stack.append(n)

    def cond(s):
        return "(" + " and ".join(f"v{i} == {v}" for i, v in enumerate(s)) + ")"

    raw = {
        "schema_version": 1,
        "id": "x",
        "actors": ["seat"],
        "state": {
            f"v{i}": {"type": "int", "min": 0, "max": 12, "initial": x}
            for i, x in enumerate(initial)
        },
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"turns": {"min": 0, "max": 0, "initial": 0}},
        "actions": [],
    }
    for i, a in enumerate(CHOICES[name]):
        pairs = [
            (s, transition(name, s, a))
            for s in sorted(reachable)
            if transition(name, s, a) is not None
        ]
        raw["actions"].append(
            {
                "id": f"choice_{i}",
                "guard": " or ".join(cond(s) for s, n in pairs),
                "effects": [
                    {"if": cond(s), "set": f"v{j}", "value": x}
                    for s, n in pairs
                    for j, x in enumerate(n)
                ],
            }
        )
    raw["terminal"] = " or ".join(
        cond(s) for s in sorted(reachable) if terminal(name, s)
    )
    return raw


def main():
    checked = 0
    for name in INITIAL:
        good = table(name)
        assert matches_game(name, yaml.safe_dump(good))
        # Loss of the terminal declaration cannot pass even if no actions remain.
        bad = copy.deepcopy(good)
        bad["terminal"] = False
        assert not matches_game(name, yaml.safe_dump(bad))
        # A newly available state-changing jump has no matching legal role.
        extra = copy.deepcopy(good)
        extra["actions"].append({"id": "jump", "effects": [{"set": "v0", "value": 11}]})
        assert not matches_game(name, yaml.safe_dump(extra))
        checked += 3
    bad = table("overshoot")
    bad["actions"][2]["guard"] = "v0 <= 1"
    assert not matches_game("overshoot", yaml.safe_dump(bad))
    print("new grader assertions", checked + 1)


if __name__ == "__main__":
    main()

"""Fixture contract interpreter for the three trusted, synthetic teaching models.

This purposely small reader understands only the declarations actually used here.
It imports no RuleBreak code and enumerates paths without pruning or state merging.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
CASES = ("club-attendance", "quest-receipt", "volunteer-points")


@dataclass
class Snapshot:
    state: dict[str, bool]
    reward: int
    contribution: dict[str, int]


class FixtureInterpreter:
    def __init__(self, model: dict):
        self.model = model
        self.actions = {action["id"]: action for action in model["actions"]}
        self.normal_actions = frozenset(model["normal_actions"])
        self.initial = Snapshot(
            {k: item["initial"] for k, item in model["state"].items()},
            model["reward"]["initial"],
            {k: item["initial"] for k, item in model["contribution"].items()},
        )

    @staticmethod
    def condition(text: str, snapshot: Snapshot) -> bool:
        # All three models use a conjunction of (possibly negated) boolean names.
        for term in text.split(" and "):
            if term.startswith("not "):
                if snapshot.state[term[4:]]:
                    return False
            elif not snapshot.state[term]:
                return False
        return True

    def step(self, before: Snapshot, name: str) -> Snapshot | None:
        action = self.actions[name]
        if not self.condition(action["guard"], before):
            return None
        after = Snapshot(before.state.copy(), before.reward, before.contribution.copy())
        for effect in action["effects"]:
            if "if" in effect and not self.condition(effect["if"], before):
                continue
            if "set" in effect:
                assert type(effect["value"]) is bool
                after.state[effect["set"]] = effect["value"]
            elif "add_reward" in effect:
                after.reward += effect["add_reward"]
            else:
                after.contribution[effect["add_contribution"]] += effect["value"]
        # The depth-8 examples have deliberately wide bounds except the one-off quest.
        # A model edit which invalidates that premise must change the contract review.
        assert (
            self.model["reward"]["min"] <= after.reward <= self.model["reward"]["max"]
        )
        for key, amount in after.contribution.items():
            limits = self.model["contribution"][key]
            assert limits["min"] <= amount <= limits["max"]
        return after

    def replay(self, actions: list[str]) -> tuple[Snapshot, list[bool]]:
        snapshot = self.initial
        allowed = []
        for name in actions:
            updated = self.step(snapshot, name)
            allowed.append(updated is not None)
            if updated is not None:
                snapshot = updated
        return snapshot, allowed

    def exhaustive(self, depth: int) -> tuple[int, int]:
        endpoints = {}
        paths = [(self.initial, True)]
        for length in range(depth + 1):
            following = []
            for snapshot, normal in paths:
                if self.condition(self.model["endpoint"], snapshot):
                    signature = (
                        tuple(snapshot.state[k] for k in self.model["context"]),
                        tuple(sorted(snapshot.contribution.items())),
                    )
                    best = endpoints.setdefault(signature, {})
                    best[normal] = max(
                        snapshot.reward, best.get(normal, snapshot.reward)
                    )
                if length < depth:
                    for name in self.actions:
                        updated = self.step(snapshot, name)
                        if updated is not None:
                            following.append(
                                (updated, normal and name in self.normal_actions)
                            )
            paths = following
        gaps = [
            max(0, row[False] - row[True])
            for row in endpoints.values()
            if len(row) == 2
        ]
        # An empty population must fail explicitly, even for the safe control.
        assert gaps
        return max(gaps), len(gaps)


@pytest.fixture(params=CASES)
def example(request: pytest.FixtureRequest) -> tuple[dict, dict]:
    directory = EXAMPLES / request.param
    raw = (directory / "model.yaml").read_bytes()
    contract = json.loads((directory / "contract.json").read_text())
    assert contract["model_sha256"] == hashlib.sha256(raw).hexdigest()
    model = yaml.safe_load(raw)
    assert directory.name == model["id"] == contract["model_id"]
    assert model["actors"] == [contract["actor"]]
    return model, contract


def check_goldens(interpreter: FixtureInterpreter, goldens: list[dict]) -> None:
    assert goldens
    for scenario in goldens:
        snapshot, allowed = interpreter.replay(scenario["actions"])
        assert {
            "allowed": allowed,
            "reward": snapshot.reward,
            "contribution": snapshot.contribution,
            "state": snapshot.state,
        } == scenario["expected"], scenario["id"]


def test_fixed_examples_and_golden_intent(example):
    model, contract = example
    check_goldens(FixtureInterpreter(model), contract["goldens"])


def test_same_context_contribution_and_bounded_gap(example):
    model, contract = example
    reference = FixtureInterpreter(model)
    witness = contract["witness"]
    for side in ("normal", "alternative"):
        path = witness[side]
        snapshot, allowed = reference.replay(path)
        assert len(path) <= contract["depth"] and all(allowed)
        assert (set(path) <= reference.normal_actions) == (side == "normal")
        assert reference.condition(model["endpoint"], snapshot)
        assert snapshot.contribution == witness["contribution"]
        assert {k: snapshot.state[k] for k in model["context"]} == witness["context"]
        assert snapshot.reward == witness[side + "_reward"]
    max_gap, _ = reference.exhaustive(contract["depth"])
    assert max_gap == contract["expected_max_gap"]
    assert max_gap == witness["alternative_reward"] - witness["normal_reward"]


def test_documented_patch_preserves_goldens_and_closes_gap(example):
    model, contract = example
    candidate = deepcopy(model)
    if patch := contract["patch"]:
        action_list, action_idx, effect_list, effect_idx, field = patch["path"]
        action = candidate[action_list][action_idx]
        effect = action[effect_list][effect_idx]
        assert field == "if" and effect[field] == patch["before"]
        assert any(
            row["action"] == action["id"]
            and row["effect"] == effect_idx
            and patch["after"] in row["guards"]
            for row in model["patch_allowlist"]
        )
        effect[field] = patch["after"]
    else:
        assert model["patch_allowlist"] == [] and contract["expected_max_gap"] == 0
    reference = FixtureInterpreter(candidate)
    check_goldens(reference, contract["goldens"])
    assert (
        reference.exhaustive(contract["depth"])[0]
        == contract["expected_patched_max_gap"]
    )
    # These three intended repairs preserve legal rejoining, receipt delivery and review.
    # Refusing such requests would conceal a false solution with the same numeric gap.
    witness = contract["witness"]
    for side in ("normal", "alternative"):
        snapshot, allowed = reference.replay(witness[side])
        assert all(allowed)
        assert snapshot.reward == witness["normal_reward"]
        assert snapshot.contribution == witness["contribution"]

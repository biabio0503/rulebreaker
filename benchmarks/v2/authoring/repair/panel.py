"""Evaluator-only enumeration and independent reachable-state adjudication."""

import json
import sys
from collections import deque
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.extend([str(BENCH), str(BENCH / "v2")])
from evidence import reason
from oracle import Reference, expression


def key(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def dump(value):
    return yaml.safe_dump(value, allow_unicode=True, sort_keys=False)


def variants(tree):
    yield "control", tree
    edits = []
    for i, act in enumerate(tree["actions"]):
        prefix = ("actions", i)
        for literal in (False, True):
            if act.get("guard", True) != literal:
                edits.append(("guard", (*prefix, "guard"), literal))
        for actor in tree["actors"]:
            if (act.get("actors") or tree["actors"]) != [actor]:
                edits.append(("actors", (*prefix, "actors"), [actor]))
        for j, effect in enumerate(act["effects"]):
            if "set" in effect and effect["value"] != effect["set"]:
                edits.append(
                    ("assignment", (*prefix, "effects", j, "value"), effect["set"])
                )
    for literal in (False, True):
        if tree.get("terminal", False) != literal:
            edits.append(("terminal", ("terminal",), literal))
    for i, rule in enumerate(tree.get("outcomes", [])):
        for result in ("win", "loss", "draw"):
            if rule["result"] != result:
                edits.append(("outcome", ("outcomes", i, "result"), result))
    for family, path, value in edits:
        other = deepcopy(tree)
        parent = other
        for k in path[:-1]:
            parent = parent[k]
        parent[path[-1]] = value
        yield family, other


class Table(Reference):
    """Finite interpreter; use the legacy evaluator's guarded atomic scalar updates."""

    def __init__(self, tree, game):
        super().__init__(tree)
        self.game = game
        for actor in tree["actors"]:
            self.initial[actor]["active_player"] = actor
        self.choices = list(product(tree["actors"], self.actions))

    def outcomes(self, state):
        for rule in self.model.get("outcomes", []):
            matches = {a for a, view in state.items() if expression(rule["when"], view)}
            if matches:
                return {
                    a: rule["result"]
                    if a in matches or rule["result"] == "draw"
                    else ("loss" if rule["result"] == "win" else "win")
                    for a in state
                }
        return {}

    def views(self, state):
        results = self.outcomes(state)
        return {
            actor: {
                "state": {f: v[f] for f in self.model["state"]},
                "reward": v["reward"],
                "contribution": {f: v[f] for f in self.model["contribution"]},
                "terminal": bool(results or expression(self.model["terminal"], v)),
                **({"outcome": results[actor]} if actor in results else {}),
            }
            for actor, v in state.items()
        }

    def visible(self, state):
        views = self.views(state)
        fields = {
            "nim": ("stones", "turn"),
            "purchase": ("coins", "cards", "stock", "turn"),
            "promotion": ("piece",),
        }[self.game]
        for row in views.values():
            row["state"] = {field: row["state"][field] for field in fields}
        return views

    def try_move(self, state, choice):
        actor, action = choice
        raw = {"actor": actor, "action": action, "params": {}}
        if actor not in (self.actions[action].get("actors") or self.model["actors"]):
            return state, False, "ACTOR_RESTRICTED"
        if self.outcomes(state):
            return state, False, "TERMINAL"
        after, ok = super().step(state, raw)
        return after, ok, reason(self, state, raw, ok)

    def states(self):
        todo = deque([self.initial])
        seen = set()
        while todo:
            state = todo.popleft()
            if key(state) in seen:
                continue
            if len(seen) >= 12000:
                raise ValueError("Oracle state limit")
            seen.add(key(state))
            yield state
            for choice in self.choices:
                following, ok, _ = self.try_move(state, choice)
                if ok:
                    todo.append(following)


def oracle_step(game, state, choice):
    """Task-specific authoritative next position, independent of any DSL expressions."""
    actor, action = choice
    after = deepcopy(state)
    if game == "nim":
        row = state[actor]["state"]
        role = "B" if row["turn"] else "A"
        count = int(action[-1])
        if actor != role or not action.startswith(actor + "_") or row["stones"] < count:
            return state, False
        for owner, view in after.items():
            view["state"]["turn"] = not row["turn"]
            view["state"]["stones"] -= count
            if not view["state"]["stones"]:
                view["terminal"] = True
                view["outcome"] = "win" if owner == actor else "loss"
    elif game == "purchase":
        row = state[actor]["state"]
        if row["turn"] != actor or not row["stock"] or row["coins"] < 3:
            return state, False
        after[actor]["state"]["coins"] -= 3
        after[actor]["state"]["cards"] += 1
        for view in after.values():
            view["state"]["stock"] = 0
            view["state"]["turn"] = "B"
            view["terminal"] = True
    else:
        if actor != "white" or state[actor]["state"]["piece"] != "pawn":
            return state, False
        for view in after.values():
            view["state"]["piece"] = action
            view["terminal"] = True
    return after, True


def calibrate(table):
    initial = {
        "nim": {"stones": 2, "turn": False},
        "purchase": {"turn": "A", "coins": 3, "stock": 1, "cards": 0},
        "promotion": {"piece": "pawn"},
    }[table.game]
    actors = ["white", "black"] if table.game == "promotion" else ["A", "B"]
    assert list(table.initial) == actors
    expected = {
        a: {
            "state": initial,
            "contribution": {"work": 0},
            "reward": 0,
            "terminal": False,
        }
        for a in actors
    }
    assert table.visible(table.initial) == expected
    attempts = 0
    for state in table.states():
        for choice in table.choices:
            following, ok, _ = table.try_move(state, choice)
            expected, allowed = oracle_step(table.game, table.visible(state), choice)
            assert allowed == ok and table.visible(following) == expected
            attempts += 1
    return attempts


def equivalent(a, b):
    if sorted(a.choices) != sorted(b.choices):
        return False
    todo = deque([(a.initial, b.initial)])
    seen = set()
    while todo:
        left, right = todo.popleft()
        pair = key([left, right])
        if pair in seen:
            continue
        if len(seen) >= 12000:
            raise ValueError("Equivalence state limit")
        seen.add(pair)
        if a.visible(left) != b.visible(right):
            return False
        for choice in a.choices:
            nl, al, _ = a.try_move(left, choice)
            nr, ar, _ = b.try_move(right, choice)
            if al != ar:
                return False
            if al:
                todo.append((nl, nr))
    return True


def panel():
    cases, calibration = {}, {}
    for source in sorted((HERE / "sources").glob("*.yaml")):
        game = source.stem
        tree = yaml.safe_load(source.read_bytes())
        normal = Table(tree, game)
        calibration[game] = calibrate(normal)
        for family, mutant in variants(tree):
            candidate = Table(mutant, game)
            ident = sha256(key(mutant).encode()).hexdigest()
            assert ident not in cases
            cases[ident] = (
                game,
                family,
                candidate,
                normal,
                not equivalent(candidate, normal),
            )
    return cases, calibration

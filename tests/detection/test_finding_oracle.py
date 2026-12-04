"""Independent transition table and target predicates for the 20 public mechanics.

The only product operation is a POST to the real semantic result handler.
"""

from dataclasses import dataclass, replace
from itertools import product

import pytest
import yaml
from scenarios import TYPES, scenario


@dataclass(frozen=True)
class Position:
    stage: int = 0
    pieces: int = 0
    bank: int = 1
    turn: str = "east"
    reward: tuple = (0,)
    open: bool = False


class Table:
    """Small game-specific oracle; neither parses DSL expressions nor uses RuleBreak."""

    def __init__(self, kind, variant):
        self.kind = kind
        self.bad = variant in {"mutant", "compound", "zero_depth"}
        self.compound = variant == "compound"
        self.actors = (
            ("east", "west") if kind in {"ownership", "precondition"} else ("east",)
        )
        self.actions = ["prepare", "finish"]
        if variant == "exception":
            self.actions.append("waive")
        if self.compound:
            self.actions.append("unlock")
        if kind == "precondition":
            self.actions.append("reserve")
        if self.bad and kind in {"response", "required_action"}:
            self.actions.append("idle")
        self.initial = Position(reward=(0,) * len(self.actors))

    def views(self, p):
        state = {"stage": p.stage, "pieces": p.pieces, "bank": p.bank, "turn": p.turn}
        if self.compound:
            state["open"] = p.open
        rows = {}
        for i, a in enumerate(self.actors):
            row = {
                "state": state,
                "reward": p.reward[i],
                "contribution": {"work": 0},
                "terminal": p.stage == 2 and not (self.bad and self.kind == "terminal"),
            }
            if self.kind == "victory" and p.stage == 2:
                row["outcome"] = "loss" if self.bad else "win"
            rows[a] = row
        return rows

    def choices(self):
        for actor, action in product(self.actors, self.actions):
            for args in (
                [{"slot": "left"}, {"slot": "right"}] if action == "finish" else [{}]
            ):
                yield {"actor": actor, "action": action, "params": args}

    def step(self, p, m):
        a, act = m["actor"], m["action"]
        assert a in self.actors and act in self.actions
        assert (
            m["params"] in [{"slot": "left"}, {"slot": "right"}]
            if act == "finish"
            else not m["params"]
        )
        broken = self.kind if self.bad else None
        if self.views(p)[a]["terminal"]:
            return p, "TERMINAL"
        if self.compound and (act == "unlock") == p.open:
            return p, "GUARD_FALSE"
        if act == "unlock":
            return replace(p, open=True), "ALLOWED"
        if act == "waive" and p.stage == 0:
            return replace(p, stage=2), "ALLOWED"
        if act == "prepare" and p.stage == 0:
            return replace(p, stage=1), "ALLOWED"
        if act == "reserve" and p.stage == 0:
            return replace(p, stage=1, pieces=1), "ALLOWED"
        if act == "idle" and p.stage == 1:
            return replace(p, stage=2 if broken == "required_action" else 1), "ALLOWED"
        if act != "finish" or (p.stage != 1 and broken != "action_order"):
            return p, "GUARD_FALSE"
        if broken in {"permission", "deadlock"}:
            return p, "GUARD_FALSE"
        if self.kind == "ownership" and not self.bad and a != p.turn:
            return p, "GUARD_FALSE"
        if self.kind == "precondition" and not self.bad and p.pieces:
            return p, "GUARD_FALSE"
        if broken in {"reachability", "closed_cycle"}:
            return p, "ALLOWED"
        award = list(p.reward)
        award[self.actors.index(a)] += 2 if broken == "reward" else 1
        if max(award) > 3:
            return p, "OUT_OF_RANGE"
        doubled = broken in {
            "transition",
            "interaction",
            "resource_conservation",
            "resource_growth",
            "invariant",
        }
        return replace(
            p,
            stage=1 if broken == "action_limit" else 2,
            bank=0,
            turn="east" if broken == "turn_transition" else "west",
            pieces=2 if doubled else 1,
            reward=tuple(award),
        ), "ALLOWED"

    def reachable(self, start):
        """Reachable vertices, with every legal labeled edge (parallel choices count)."""
        seen, edges, queue = {start}, [], [start]
        while queue:
            current = queue.pop()
            for m in self.choices():
                after, reason = self.step(current, m)
                if reason == "ALLOWED":
                    edges.append((current, after))
                    if after not in seen:
                        queue.append(after)
                        seen.add(after)
        return seen, edges

    def target(self, w, states, moves, reasons):
        """Evaluate a requested *specific* violation in the independent game.

        For state and edge duties this is also invoked on every earlier prefix.
        """
        after = states[-1]
        before = states[-2] if moves else after
        m = moves[-1] if moves else {}
        actor = w["actor"]
        allowed = bool(m) and reasons[-1] == "ALLOWED"
        finish = m.get("action") == "finish" and m["actor"] == actor
        kind = w["kind"]
        if kind == "invariant":
            return after.pieces > 1
        if kind == "resource_conservation":
            return before.pieces + before.bank != after.pieces + after.bank
        if kind == "resource_growth":
            return before.pieces + before.bank < after.pieces + after.bank
        if kind in {"contradiction", "permission"}:
            if not finish or before.stage != 1:
                return False
            # Two incompatible permissions for this exact reachable choice.
            if kind == "contradiction":
                return True
            return allowed if w["property_id"] == "other" else not allowed
        if kind == "ownership":
            return allowed and finish and actor != before.turn
        if kind == "precondition":
            return allowed and finish and before.pieces != 0
        if kind == "action_limit":
            return (
                sum(
                    a["action"] == "finish" and a["actor"] == actor and r == "ALLOWED"
                    for a, r in zip(moves, reasons, strict=True)
                )
                > 1
            )
        if kind in {"response", "required_action"}:
            return (
                len(moves) >= 2
                and moves[-2]["action"] == "prepare"
                and moves[-2]["actor"] == actor
                and allowed
                and (after.stage != 2 or (kind == "required_action" and not finish))
            )
        if kind == "action_order":
            return (
                allowed
                and finish
                and not any(
                    a["action"] == "prepare" and a["actor"] == actor for a in moves[:-1]
                )
            )
        if kind == "turn_transition":
            return allowed and finish and before.turn == after.turn
        if kind in {"transition", "interaction"}:
            prepared = any(
                a["action"] == "prepare" and a["actor"] == actor for a in moves[:-1]
            )
            return (
                allowed
                and finish
                and after.pieces != before.pieces + 1
                and (kind == "transition" or prepared)
            )
        if kind == "deadlock":
            return not self.views(after)[actor]["terminal"] and all(
                self.step(after, a)[1] != "ALLOWED" for a in self.choices()
            )
        if kind == "terminal":
            return self.views(after)[actor]["terminal"] != (after.stage == 2)
        if kind == "victory":
            return after.stage == 2 and self.views(after)[actor].get("outcome") != "win"
        if kind == "reward":
            i = self.actors.index(actor)
            return allowed and finish and after.reward[i] - before.reward[i] != 1
        raise AssertionError(kind)


def model_and_intent(kind, variant):
    model, props = scenario(
        kind,
        defect=variant in {"mutant", "compound", "zero_depth"},
        exception=variant == "exception",
    )
    if variant == "compound":
        model["state"]["open"] = {"type": "bool", "scope": "shared", "initial": False}
        for a in model["actions"]:
            guard = a["guard"]
            if guard is True:
                a["guard"] = "open"
            elif guard is not False:
                a["guard"] = f"open and ({guard})"
        model["actions"].append(
            {
                "id": "unlock",
                "guard": "not open",
                "effects": [{"set": "open", "value": True}],
            }
        )
    for a in model["actions"]:
        if a["id"] == "finish":
            a["params"] = {
                "slot": {"type": "enum", "values": ["left", "right"], "initial": "left"}
            }
            a["target_bindings"] = {"destination": "slot"}
        else:
            a["target_bindings"] = {}
    return model, props


def source_locations(source):
    positions = {}

    def visit(node, path):
        positions[path] = (node.start_mark.line + 1, node.start_mark.column + 1)
        if isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                visit(value, (*path, key.value))
        elif isinstance(node, yaml.SequenceNode):
            for i, value in enumerate(node.value):
                visit(value, (*path, i))

    visit(yaml.compose(source), ())
    return positions


def check_witness(table, witness, detail, coordinates):
    w = witness
    assert w["actor"] in table.actors and w["certainty"] == "CONFIRMED"
    assert w["basis"] == ("structural" if w["kind"] == "contradiction" else "intent")
    assert w["initial"] == table.views(table.initial)
    states, reasons = [table.initial], []
    assert len(w["moves"]) == len(w["trace"]) == len(detail["candidate_steps"])
    locations = list(w["locations"]) + list(w["causes"])
    for m, frame, event in zip(
        w["moves"], w["trace"], detail["candidate_steps"], strict=True
    ):
        before = states[-1]
        after, reason = table.step(before, m)
        states.append(after)
        reasons.append(reason)
        assert frame == {
            "before": table.views(before),
            "after": table.views(after),
            "allowed": reason == "ALLOWED",
            "reason": reason,
        }
        assert event["targets"] == (
            [{"role": "destination", "parameter": "slot", "value": m["params"]["slot"]}]
            if m["action"] == "finish"
            else []
        )
        changes = {
            actor: sorted(
                k
                for k, val in prev["state"].items()
                if val != frame["after"][actor]["state"][k]
            )
            for actor, prev in frame["before"].items()
        }
        assert {a: sorted(v) for a, v in event["changed_state_variables"].items()} == {
            a: v for a, v in changes.items() if v
        }
        assert event["execution"]["guard"] == (
            None if reason == "TERMINAL" else reason != "GUARD_FALSE"
        )
        locations += event["locations"]
    for loc in locations:
        if loc["side"] == "candidate":
            assert coordinates[tuple(loc["path"])] == (loc["line"], loc["column"])
    if w["kind"] in {"reachability", "closed_cycle"}:
        assert detail["violation_step"] is None
        if w["kind"] == "reachability":
            assert not w["moves"]
            members, edges = table.reachable(table.initial)
            assert all(p.pieces != 1 for p in members)
        else:
            pos = w["loop_start"]
            assert 0 <= pos < len(w["moves"]) and states[pos] == states[-1]
            members, edges = table.reachable(states[pos])
            assert all(table.reachable(v)[0] == members for v in members)
            assert all(not table.views(v)[w["actor"]]["terminal"] for v in members)
        assert (w["certificate"]["members"], w["certificate"]["edges"]) == (
            len(members),
            len(edges),
        )
    else:
        assert detail["violation_step"] == len(w["moves"])
        for n in range(len(w["moves"]) + 1):
            assert table.target(w, states[: n + 1], w["moves"][:n], reasons[:n]) == (
                n == len(w["moves"])
            )
        if w["kind"] == "deadlock":
            assert w["observed"]["tested_choices"] == len(list(table.choices()))


@pytest.mark.parametrize("kind", TYPES)
@pytest.mark.parametrize(
    "variant", ["normal", "mutant", "zero_depth", "exception", "compound"]
)
def test_live_findings_against_independent_table(lab, kind, variant):
    table = Table(kind, variant)
    model, props = model_and_intent(kind, variant)
    source = yaml.safe_dump(model, sort_keys=False)
    data = {
        "source": source,
        "contract": {
            "mode": "intent",
            "properties": props,
            "bounds": {"depth": 0 if variant == "zero_depth" else 16},
        },
    }
    response = lab[0].post(
        "/api/v1/semantic/result?include_violation_step=true", json=data
    )
    response.raise_for_status()
    packet = response.json()
    result = packet["analysis"]
    assert packet["candidate"]["initial"] == table.views(table.initial)
    if variant == "zero_depth":
        assert (result["status"], result["search_extent"], result["findings"]) == (
            "BOUNDED_NO_FINDING",
            "partial",
            [],
        )
    elif variant in {"normal", "exception"}:
        assert (result["status"], result["search_extent"], result["findings"]) == (
            "PROVEN",
            "exhaustive",
            [],
        )
    else:
        assert result["status"] == "CONFIRMED"
        assert {w["kind"] for w in result["findings"]} == (
            {"permission", "contradiction"} if kind == "contradiction" else {kind}
        )
        coordinates = source_locations(source)
        for w, d in zip(result["findings"], packet["finding_details"], strict=True):
            check_witness(table, w, d, coordinates)

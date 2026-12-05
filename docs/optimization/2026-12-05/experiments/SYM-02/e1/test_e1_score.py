"""Scoring controls use only the development split and do not execute the product."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

import grade_e1 as score
from collect_e1 import BOUNDS, EXPERIMENT, canonical, sha


class E1ScoringControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        score.setup(REPO)
        from adjudicate import views

        corpus = REPO / EXPERIMENT / "experiments/synthetic-v1"
        by_family = {}
        for case in json.loads((corpus / "splits.json").read_bytes())["cases"]:
            if case["split"] != "dev":
                continue
            model, key, props = [
                json.loads((corpus / case[k]).read_bytes())
                for k in ("input", "key", "contract")
            ]
            primary = next(
                p for p in props["properties"] if p["id"] == key["primary_contract_id"]
            )
            by_family.setdefault(case["family_id"], {})[key["label"]] = (
                model,
                key,
                primary,
            )
        family = next(
            f for f in by_family.values() if not f["positive"][2].get("criterion")
        )
        model, key, primary = family["positive"]
        cls.c, cls.clean, cls.key, cls.primary = (
            score.interpreter(model),
            score.interpreter(family["negative"][0]),
            key,
            primary,
        )
        word = key["witness"]["moves"]
        states, allowed = cls.c.replay(word)
        p = primary | {
            "basis": "inferred",
            "id": "control",
            "source": "development scoring control",
        }
        cls.w = {
            "certainty": "POTENTIAL_RISK",
            "kind": "transition",
            "property_id": p["id"],
            "actor": word[-1]["actor"],
            "condition": p,
            "basis": "inferred",
            "source": p["source"],
            "moves": word,
            "first_violation_step": len(word),
            "initial": views(cls.c, states[0]),
            "locations": [],
            "causes": [],
            "trace": [
                {
                    "before": views(cls.c, states[i]),
                    "after": views(cls.c, states[i + 1]),
                    "allowed": ok,
                    "reason": score.reason(cls.c, states[i], m, ok),
                }
                for i, (m, ok) in enumerate(zip(word, allowed, strict=True))
            ],
        }
        expected, actual, obs = score.scalar_condition(
            cls.c, cls.w, p, states, allowed, word[-1], len(word)
        )
        cls.w.update(expected=expected, actual=actual, observed=obs)
        for pointer in key["accepted_cause_sets"][0]:
            cls.w["causes"].append(
                {
                    "side": "candidate",
                    "path": [
                        int(x) if x.isdigit() else x for x in pointer[1:].split("/")
                    ],
                }
            )
        cls.w["locations"] = cls.w["causes"]
        cls.product = {
            "bounds": BOUNDS,
            "candidate_hash": sha(canonical(model)),
            "status": "POTENTIAL_RISK",
            "search_extent": "exhaustive",
            "reason": "finished",
            "elapsed_ms": 1,
            "rss_bytes": 10,
            "states": 3,
            "transitions": 4,
        }

    def grade(self, warnings):
        row = {
            "case_id": "control",
            "arm": "on",
            "process_wall_ms": 2,
            "product": self.product | {"findings": warnings},
        }
        return score.grade_row(row, self.c, self.clean, self.key, self.primary)

    def test_matched_cause_and_replay(self):
        row = self.grade([self.w])
        self.assertTrue(row["claims"][0]["target"] and row["cause"])
        self.assertTrue(row["claims"][0]["replayed"])

    def test_changed_actor_or_snapshot_does_not_replay(self):
        for change in ("actor", "snapshot", "timing", "expected"):
            w = deepcopy(self.w)
            if change == "actor":
                w["actor"] = "another_player"
            if change == "snapshot":
                w["trace"][0]["after"][w["actor"]]["reward"] += 1
            if change == "timing":
                w["first_violation_step"] -= 1
            if change == "expected":
                w["expected"] = False
            row = self.grade([w])
            self.assertFalse(
                row["claims"][0]["replayed"] or row["claims"][0]["target"], change
            )

    def test_unrelated_claim_at_real_violation(self):
        w = deepcopy(self.w)
        w["condition"]["expect"] = "post_rack == 0"
        w["observed"] = {"step_reason": "ALLOWED", "post_rack": 2}
        row = self.grade([w])
        self.assertTrue(row["claims"][0]["replayed"])
        self.assertFalse(row["claims"][0]["target"])

    def test_duplicates_and_extra_source(self):
        row = self.grade([self.w, self.w])
        self.assertEqual(row["raw_counts"], {"POTENTIAL_RISK": 2})
        self.assertEqual(len(row["claims"]), 1)
        w = deepcopy(self.w)
        w["causes"].append({"side": "candidate", "path": ["actions", 0, "id"]})
        row = self.grade([w])
        self.assertTrue(row["claims"][0]["target"])
        self.assertFalse(row["cause"])
        self.assertEqual(len(row["cause_extra"]), 1)

    def test_empty_vs_cutoff(self):
        empty = self.grade([])
        missing = score.grade_row(
            {
                "case_id": "missing",
                "arm": "on",
                "process_wall_ms": 2,
                "product": {"status": "INCONCLUSIVE", "reason": "process_timeout"},
            },
            self.clean,
            self.clean,
            self.key | {"label": "negative"},
            self.primary,
        )
        self.assertTrue(empty["available"])
        self.assertFalse(missing["available"])
        self.assertIsNone(score.summarize([empty])["warning_precision"]["rate"])
        report = score.summarize([empty, missing])
        self.assertEqual(report["normal_warned_upper"]["rate"], 1)
        self.assertEqual(report["normal_warned_lower"]["rate"], 0)

    def test_legal_exception(self):
        scenario = self.key["exception"]["scenario"]
        moves = scenario["moves"]
        states, allowed = self.c.replay(moves)
        actor = moves[-1]["actor"]
        self.assertTrue(all(allowed))
        self.assertNotEqual(
            score.outcome(
                self.primary, states[-2][actor], states[-1][actor], moves[-1]
            ),
            "violated",
        )

    def test_peer_move_reexecuted_before_scoring(self):
        from adjudicate import views

        model = {
            "actors": ["player"],
            "state": {
                "balance": {
                    "type": "int",
                    "min": 0,
                    "max": 4,
                    "initial": 2,
                    "scope": "shared",
                }
            },
            "reward": {"min": 0, "max": 0, "initial": 0},
            "contribution": {},
            "actions": [
                {
                    "id": name,
                    "effects": [{"set": "balance", "value": value}],
                    "guard": "balance > 0",
                }
                for name, value in (
                    ("one", "balance - 1"),
                    ("two", "balance - 1"),
                    ("three", "balance"),
                )
            ],
        }
        normal = deepcopy(model)
        normal["actions"][-1]["effects"][0]["value"] = "balance - 1"
        c, clean = score.interpreter(model), score.interpreter(normal)
        moves = [{"actor": "player", "action": "three", "params": {}}]
        states, _ = c.replay(moves)
        primary = {
            "kind": "transition",
            "action": "three",
            "when": True,
            "expect": "post_balance == pre_balance - 1",
        }
        prop = primary | {
            "source": "assume the same cost",
            "id": "inferred_vote",
            "basis": "inferred",
        }
        key = {
            "label": "positive",
            "family_id": "peer",
            "accepted_cause_sets": [["/actions/2/effects/0/value"]],
        }
        source = {"side": "candidate", "path": ["actions", 2, "effects", 0, "value"]}
        w = {
            "condition": prop,
            "kind": "transition",
            "source": prop["source"],
            "basis": "inferred",
            "certainty": "POTENTIAL_RISK",
            "property_id": prop["id"],
            "expected": 1,
            "actual": 2,
            "actor": "player",
            "moves": moves,
            "first_violation_step": 1,
            "causes": [source],
            "locations": [source],
            "initial": views(c, states[0]),
            "trace": [
                {
                    "before": views(c, states[0]),
                    "after": views(c, states[1]),
                    "allowed": True,
                    "reason": "ALLOWED",
                }
            ],
            "observed": {
                "step_reason": "ALLOWED",
                "peer_reason": "ALLOWED",
                "peer_action": "one",
                "peer_allowed": True,
                "field": "balance",
                "peer_field": "balance",
                "before": 2,
            },
        }
        row = {
            "case_id": "control",
            "arm": "on",
            "process_wall_ms": 2,
            "product": self.product | {"findings": [w]},
        }
        self.assertTrue(score.grade_row(row, c, clean, key, primary)["cause"])
        w["observed"]["peer_action"] = "three"
        self.assertFalse(
            score.grade_row(row, c, clean, key, primary)["claims"][0]["replayed"]
        )
        w["observed"].update(peer_action="two", peer_allowed=False)
        self.assertFalse(
            score.grade_row(row, c, clean, key, primary)["claims"][0]["replayed"]
        )

    def test_closed_cycle_requires_the_whole_component(self):
        from graph_e1 import cycle_claim

        m = {
            "actors": ["player"],
            "state": {"done": {"type": "bool", "initial": False, "scope": "shared"}},
            "contribution": {},
            "reward": {"min": 0, "max": 0, "initial": 0},
            "terminal": "done",
            "actions": [{"id": "wait", "effects": [{"set": "done", "value": False}]}],
        }
        c = score.interpreter(m)
        word = [{"actor": "player", "action": "wait", "params": {}}]
        states, allowed = c.replay(word)
        layout = [sha(canonical(m)), [False], [[]], [0], [[]]]
        cert = {
            "members": 1,
            "edges": 1,
            "digest": sha(
                canonical([0, layout, [], [[0, ["player", "wait", []]]]]) + b"\n"
            ),
        }
        packet = {
            "expected": "progress exit",
            "actual": "closed nonterminal component",
            "loop_start": 0,
            "certificate": cert,
            "observed": {"component_states": 1},
        }
        self.assertTrue(
            cycle_claim(c, states, allowed, packet, score.terminal, sha(canonical(m)))
        )
        self.assertFalse(
            cycle_claim(
                c,
                states,
                allowed,
                packet | {"certificate": cert | {"digest": "tampered"}},
                score.terminal,
                sha(canonical(m)),
            )
        )
        opened = deepcopy(m)
        opened["actions"].append(
            {"id": "leave", "effects": [{"set": "done", "value": True}]}
        )
        o = score.interpreter(opened)
        self.assertFalse(
            cycle_claim(o, *o.replay(word), packet, score.terminal, sha(canonical(m)))
        )


if __name__ == "__main__":
    REPO = Path(sys.argv.pop(1)).resolve()
    unittest.main()

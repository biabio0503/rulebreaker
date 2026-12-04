"""Generalization checks restricted to development games, plus standalone language tests."""

import argparse
import copy
import json
import re
import tempfile
from pathlib import Path

import yaml
from build import ROOT, dump, edited, save
from oracle import Reference
from run import detect
from score import grade

TOKEN = re.compile(r"""'[^']*'|"[^"]*"|[A-Za-z_][A-Za-z_0-9]*""")


def variant(model, mode):
    result = copy.deepcopy(model)
    fields, actions = {}, {}
    if mode == "fields":
        fields = {k: f"field_{i:03d}" for i, k in enumerate(sorted(model["state"]))}
    if mode == "rules":
        actions = {
            a["id"]: f"move_{i:03d}"
            for i, a in enumerate(sorted(model["actions"], key=lambda a: a["id"]))
        }

    def rename(v):
        if not isinstance(v, str):
            return v
        return TOKEN.sub(lambda m: fields.get(m[0], m[0]), v)

    result["state"] = {fields.get(k, k): v for k, v in result["state"].items()}
    for a in result["actions"]:
        a["id"] = actions.get(a["id"], a["id"])
        a["guard"] = rename(a.get("guard", True))
        for e in a["effects"]:
            for key in ("set", "value", "if", "add_reward"):
                if key in e:
                    e[key] = rename(e[key])
    for key in ("context", "invariants"):
        result[key] = [rename(s) for s in result.get(key, [])]
    for key in ("endpoint", "terminal"):
        if key in result:
            result[key] = rename(result[key])
    result["normal_actions"] = [actions.get(k, k) for k in result["normal_actions"]]
    result["normal_paths"] = [
        [actions.get(k, k) for k in p] for p in result.get("normal_paths", [])
    ]
    for spec in result.get("patch_allowlist", []):
        spec["action"] = actions.get(spec["action"], spec["action"])
        spec["guards"] = [rename(x) for x in spec.get("guards", [])]
    if mode == "order":
        result["actions"].reverse()
    if mode == "theme":
        result["id"] = "workshop_inventory"
        result["actors"] = ["operator" + str(i) for i, _ in enumerate(model["actors"])]
        actors = dict(zip(model["actors"], result["actors"], strict=True))
        for a in result["actions"]:
            if a.get("actors"):
                a["actors"] = [actors[x] for x in a["actors"]]
    else:
        actors = {}
    return result, fields, actions, actors


def normalize(raw, fields, actions, actors):
    fr, ar, pr = (
        {v: k for k, v in mapping.items()} for mapping in (fields, actions, actors)
    )
    for r in raw.get("reports", []):
        for path in ("moves", "normal"):
            for m in r.get(path, []):
                m["action"] = ar.get(m["action"], m["action"])
                m["actor"] = pr.get(m["actor"], m["actor"])
        if r["kind"] == "invariant":
            actor, rule, index = r["rule"].split(".")
            r["rule"] = ".".join((pr.get(actor, actor), rule, index))
        if "actor" in r:
            r["actor"] = pr.get(r["actor"], r["actor"])
        for frame in r["states"]:
            for key, value in list(frame.items()):
                frame.pop(key)
                value["state"] = {fr.get(k, k): v for k, v in value["state"].items()}
                frame[pr.get(key, key)] = value


def invariance(directory):
    results = []
    rows = {r["id"]: r for r in json.loads((directory / "cases.json").read_text())}
    with tempfile.TemporaryDirectory() as temp:
        for file in sorted((ROOT / "ground_truth" / "dev").glob("*.json")):
            entries = json.loads(file.read_text())
            if entries[0]["split"] != "dev":
                continue
            # One originally detected and one missed defect per game when available.
            picked = {}
            for case in entries:
                if case["role"] == "mutant":
                    picked.setdefault(rows[case["id"]]["detected"], case)
            for expected, case in picked.items():
                model = yaml.safe_load(
                    (ROOT / "mutations" / (case["id"] + ".yaml")).read_text()
                )
                for mode in ("fields", "rules", "order", "theme"):
                    changed, *maps = variant(model, mode)
                    raw = detect(dump(changed), ROOT.parent / "backend", temp)
                    normalize(raw, *maps)
                    scored = grade(case, raw)
                    results.append(
                        {
                            "mode": mode,
                            "id": case["id"],
                            "before": expected,
                            "after": scored["detected"],
                            "status": scored["status"],
                            "claims_before": len(rows[case["id"]]["claims"]),
                            "claims_after": len(scored["claims"]),
                        }
                    )
            base = yaml.safe_load(
                (ROOT / "games" / entries[0]["game"] / "model.yaml").read_text()
            )
            for control in (
                c
                for c in entries
                if c["role"] == "control"
                and c["edits"]
                and all(
                    p.startswith("state.") and p.endswith(".initial")
                    for p, _ in c["edits"]
                )
            ):
                start, _ = edited(base, control["edits"])
                for case in (c for c in entries if c["role"] == "mutant"):
                    other, _ = edited(start, case["edits"])
                    word = case["witness"]
                    a, b = Reference(start), Reference(other)
                    if (
                        a.check(word, case["check"])
                        or not b.check(word, case["check"])
                        or not all(b.replay(word)[1][:-1])
                    ):
                        continue
                    raw = detect(dump(other), ROOT.parent / "backend", temp)
                    from score import witness_matches

                    found = raw["status"] == "COMPLETE" and any(
                        witness_matches(case, r, b, a, *b.replay(r["moves"]))
                        for r in raw["reports"]
                    )
                    results.append(
                        {
                            "mode": "initial",
                            "id": case["id"],
                            "control": control["id"],
                            "before": rows[case["id"]]["detected"],
                            "after": found,
                            "status": raw["status"],
                        }
                    )
                    break
        results.extend(exchange_parameters(temp))
    return results


def exchange_parameters(temp):
    """Vary a grounded maritime exchange price in a separate sensitivity probe."""
    from score import witness_matches

    base = yaml.safe_load((ROOT / "games/catan/model.yaml").read_text())
    cases = json.loads((ROOT / "ground_truth/dev/catan.json").read_text())
    case = next(c for c in cases if c["id"] == "5fe347a203b477ac")
    mutated, _ = edited(base, case["edits"])
    rows = []
    for rate in (2, 3, 4):
        policies = [copy.deepcopy(p) for p in (base, mutated)]
        for policy in policies:
            exchange = next(a for a in policy["actions"] if a["id"] == "exchange")
            exchange["params"] = {
                "price": {"type": "int", "min": rate, "max": rate, "initial": rate}
            }
            exchange["guard"] = exchange["guard"].replace("wood >= 4", "wood >= price")
            for e in exchange["effects"]:
                if e.get("set") in {"wood", "supply_wood"}:
                    e["value"] = e["value"].replace("4", "price")
        clean, bad = (Reference(p) for p in policies)
        word = [
            {"action": "exchange", "params": {"price": rate}} if m == "exchange" else m
            for m in case["witness"]
        ]
        assert bad.check(word, case["check"]) and not clean.check(word, case["check"])
        raw = detect(dump(policies[1]), ROOT.parent / "backend", temp)
        found = raw["status"] == "COMPLETE" and any(
            witness_matches(case, r, bad, clean, *bad.replay(r["moves"]))
            for r in raw["reports"]
        )
        rows.append(
            {
                "mode": "action_parameter",
                "id": case["id"],
                "price": rate,
                "before": True,
                "after": found,
                "status": raw["status"],
            }
        )
    return rows


def language():
    from rulebreak.drafts.templates import draft_text
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine, Move

    rows = []
    for file in sorted((ROOT / "games").glob("*/reference.json")):
        game = json.loads(file.read_text())
        for sentence in game["prose_inputs"]:
            draft = draft_text(sentence)
            rows.append(
                {
                    "game": game["slug"],
                    "text": sentence,
                    "candidates": len(draft.candidates),
                    "outcome": "unsupported"
                    if not draft.candidates
                    else "requires_semantic_review",
                }
            )
    for text in (
        "출석할 때마다 7점",
        "Give 7 points per attendance.",
        "Award 7 points per attendance.",
    ):
        choices = draft_text(text).candidates
        actual = []
        for c in choices:
            e = Engine(compile_model(c.source))
            t = e.replay([Move(c.actor, "attend")] * 2)
            actual.append(
                [s.allowed for s in t.steps] == [True, True]
                and e.snapshot(t.final, c.actor)["reward"] == 14
            )
        rows.append({"game": "template_control", "text": text, "correct": any(actual)})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dev-results", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    save(args.out, invariance(args.dev_results) if args.dev_results else language())

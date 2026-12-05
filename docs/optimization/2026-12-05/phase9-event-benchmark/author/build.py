"""Materialize the preregistered policies, then certify them with the independent scalar interpreter."""

import argparse
import ast
import hashlib
import json
import sys
from collections import Counter, deque
from copy import deepcopy
from pathlib import Path

import club
import festival
import hackathon
import rewards
import sport

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE.parents[3] / "benchmarks"))
from oracle import (
    Reference,
    expression,
)  # existing independent reference, no engine imports

PANELS = {
    "festival": festival,
    "club": club,
    "hackathon": hackathon,
    "sport": sport,
    "rewards": rewards,
}
ORIGIN = {
    "MLH-guide": {
        "publisher": "Major League Hacking",
        "title": "High School Administrator Guide",
        "edition": "v1.1.6, p. 8",
        "url": "https://static.mlh.io/docs/guides/high-school-administrator-text.pdf#page=8",
        "modeled": "On-site student check-in and opportunity to form a team.",
        "invented": "Credential linkage, two tracks, track locking, submitting, and every mutation.",
        "omitted": "Actual identity, parental paperwork, supervision, venue, schedules and team membership lists.",
    },
    "parkrun-results": {
        "publisher": "parkrun",
        "title": "4.1 Results",
        "edition": "page dated 2026-06-16, consulted 2026-12-05",
        "url": "https://support.parkrun.com/hc/en-us/articles/200565343-4-1-Results",
        "companion_title": "3.2 Volunteer Roles, Barcode Scanner",
        "companion_url": "https://support.parkrun.com/hc/en-us/articles/20047334957842-3-2-Volunteer-Roles",
        "modeled": "Course completion and pairing a personal barcode with the finish token for an identified result.",
        "invented": "Single entrant, bounded binary scan and return workflow; every mutation.",
        "omitted": "Finishing before the Tail Walker, course length, real timing, participant identity, results publication and corrections.",
    },
}


def key(name, index):
    return (
        "p"
        + hashlib.sha256(f"event-benchmark-01|{name}|{index}".encode()).hexdigest()[:10]
    )


def model_for(family):
    fields = {}
    for name, v in family["fields"].items():
        if type(v) is bool:
            fields[name] = {"type": "bool", "initial": v}
        else:
            lo, hi, start = v
            fields[name] = {"type": "int", "min": lo, "max": hi, "initial": start}
    return {
        "schema_version": 1,
        "id": "event_edition",
        "actors": ["visitor"],
        "state": fields,
        "reward": {"min": 0, "max": 12, "initial": 0},
        "contribution": {"visits": {"min": 0, "max": 4, "initial": 0}},
        "actions": family["actions"],
        "normal_actions": [],
        "terminal": family["finish"],
        "invariants": list(family["explicit"]),
        "obligations": list(family["duties"]),
    }


def alter(model, edits):
    candidate = deepcopy(model)
    sites = []
    for name, slot, value in edits:
        number, rule = next(
            (i, r) for i, r in enumerate(candidate["actions"]) if r["id"] == name
        )
        path = ["actions", number]
        if slot == "guard":
            rule["guard"] = value
            sites.append(path + ["guard"])
        elif slot is None:
            sites.append(path + ["effects", len(rule["effects"])])
            rule["effects"].append(value)
        else:
            effect = rule["effects"][slot]
            leaf = "add_reward" if "add_reward" in effect else "value"
            effect[leaf] = value
            sites.append(path + ["effects", slot, leaf])
    return candidate, sites


def target_vars(target):
    names = set()
    for k in ("expect", "when"):
        if isinstance(target.get(k), str):
            names |= {
                n.id.removeprefix("pre_").removeprefix("post_")
                for n in ast.walk(ast.parse(target[k], mode="eval"))
                if isinstance(n, ast.Name)
            }
    return sorted(names - {"true", "false"})


class Graph:
    """Exact reference graph; no product, contract binder, or search budget dependency."""

    actor = "visitor"

    def __init__(self, model):
        self.model = model
        self.ref = Reference(model)
        self.states = []
        self.paths = []
        self.edges = []
        self.terminal = []
        seen = {}

        def intern(pos, path):
            frozen = tuple(sorted(pos[self.actor].items()))
            if frozen not in seen:
                seen[frozen] = len(self.states)
                self.states.append(pos[self.actor])
                self.paths.append(path)
            return seen[frozen]

        intern(self.ref.initial, [])
        for i, row in enumerate(self.states):
            self.terminal.append(bool(expression(model["terminal"], row)))
            out = {}
            for rule in model["actions"]:
                action = rule["id"]
                post, ok = self.ref.step({self.actor: row}, action)
                if ok:
                    out[action] = intern(post, self.paths[i] + [action])
            self.edges.append(out)
        assert len(self.states) < 12000

    def trace_ok(self, sample):
        expected = sample["expected"]
        states, ok = self.ref.replay(sample["actions"])
        last = states[-1][self.actor]
        checks = expected.get("state", {}) | expected.get("contribution", {})
        return (
            ok == expected["allowed"]
            and all(last[k] == v for k, v in checks.items())
            and ("reward" not in expected or last["reward"] == expected["reward"])
            and (
                "terminal" not in expected
                or self.terminal_at(last) == expected["terminal"]
            )
        )

    def terminal_at(self, row):
        return bool(expression(self.model["terminal"], row))

    def violations(self, target):
        kind = target["kind"]
        if kind == "unreachable":
            return (
                []
                if any(expression(target["expect"], r) for r in self.states)
                else [[]]
            )
        if kind == "closed_cycle":
            # A bottom recurrent class has no outgoing edge, contains a cycle, and no finish.
            reach = []
            for i in range(len(self.states)):
                visited, queue = {i}, deque([i])
                while queue:
                    for j in self.edges[queue.popleft()].values():
                        if j not in visited:
                            visited.add(j)
                            queue.append(j)
                reach.append(visited)
            return [
                self.paths[i]
                for i, component in enumerate(reach)
                if all(reach[j] == component for j in component)
                and not any(self.terminal[j] for j in component)
                and (len(component) > 1 or i in self.edges[i].values())
            ]
        found = []
        for i, row in enumerate(self.states):
            if (
                kind == "state"
                and not expression(target["expect"], row)
                or kind == "deadlock"
                and not self.terminal[i]
                and not self.edges[i]
            ):
                found.append(self.paths[i])
            elif (
                kind in ("permission", "transition")
                and target["action"] in self.edges[i]
            ):
                act = target["action"]
                post = self.states[self.edges[i][act]]
                env = {**row, **{"pre_" + k: v for k, v in row.items()}}
                if not expression(target.get("when", True), env):
                    continue
                if kind == "transition":
                    env |= post | {"post_" + k: v for k, v in post.items()}
                if not expression(target["expect"], env):
                    found.append(self.paths[i] + [act])
        return found


def dump(dest, obj):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def run(out):
    rows, catalogue, certificates = [], [], []
    for domain, module in PANELS.items():
        for ix, f in enumerate(module.FAMILIES):
            name = f["name"]
            base = model_for(f)
            clean = Graph(base)
            contracts = list(f["contracts"])
            # A general escalation manual includes conditional duties dormant in these local editions.
            if name == "entry-deposit":
                contracts.append(
                    {
                        "id": "large_bib_deposit",
                        "kind": "transition",
                        "action": "assign_bib",
                        "when": "cash >= 5",
                        "expect": "post_cash == pre_cash",
                        "source": "Large reserve balances are held intact when printing a bib.",
                    }
                )
            if name == "anonymous-jury":
                contracts.append(
                    {
                        "id": "supplemental_read",
                        "kind": "transition",
                        "action": "read",
                        "when": "reviews >= 2",
                        "expect": "post_score >= pre_score",
                        "source": "An authorized supplemental reading preserves existing score.",
                    }
                )
            clean_id = key(name, 0)
            protected = f["traces"]
            assert all(clean.trace_ok(s) for s in protected), (name, "control traces")
            assert any(s["expected"].get("terminal") for s in protected)
            catalogue.append(
                {
                    "family": name,
                    "domain": domain,
                    "clean_id": clean_id,
                    "policy": f["summary"],
                    "exception": f["exception"],
                    "source": f["source"],
                    "contract": contracts,
                }
            )
            for j, mutant in enumerate([None] + f["mutants"]):
                ident = key(name, j)
                model, causes = alter(base, mutant["edits"] if mutant else ())
                candidate = Graph(model)
                eligible = False
                reason = "Normal control."
                difficulty = 0
                target = None
                witness = []
                min_length = None
                same = [s for s in protected if candidate.trace_ok(s)]
                # Preserve an additional meaningful clean prefix where the full clean trajectory is broken.
                if not same:
                    for sample in protected:
                        for stop in range(len(sample["actions"]) - 1, 0, -1):
                            moves = sample["actions"][:stop]
                            states, ok = clean.ref.replay(moves)
                            if not any(ok):
                                continue
                            final = states[-1]["visitor"]
                            proof = {
                                "actions": moves,
                                "expected": {
                                    "allowed": ok,
                                    "state": {k: final[k] for k in base["state"]},
                                    "reward": final["reward"],
                                    "contribution": {"visits": final["visits"]},
                                    "terminal": clean.terminal_at(final),
                                },
                            }
                            if candidate.trace_ok(proof):
                                same.append(proof)
                                break
                        if same:
                            break
                assert same, (name, j, "no shared behavior")
                if mutant:
                    target = deepcopy(mutant["target"])
                    target["variables"] = target_vars(target)
                    witness = mutant["witness"]
                    assert not clean.violations(target), (name, j, "clean phenotype")
                    vs = candidate.violations(target)
                    assert vs, (name, j, "missing phenotype")
                    if target["kind"] not in ("unreachable", "closed_cycle"):
                        ss, decisions = candidate.ref.replay(witness)
                        assert all(decisions), (name, j, witness)
                        last = ss[-1]["visitor"]
                        if target["kind"] == "state":
                            assert not expression(target["expect"], last)
                        elif target["kind"] == "deadlock":
                            assert not candidate.terminal_at(last) and not any(
                                candidate.ref.step(ss[-1], r["id"])[1]
                                for r in model["actions"]
                            )
                        else:
                            assert witness[-1] == target["action"]
                            prev = ss[-2]["visitor"]
                            env = (
                                prev
                                if target["kind"] == "permission"
                                else last
                                | {"pre_" + k: v for k, v in prev.items()}
                                | {"post_" + k: v for k, v in last.items()}
                            )
                            assert not expression(target["expect"], env)
                    # For interactions, both modified clauses must be necessary for the registered phenotype.
                    for k in range(len(causes)):
                        subset = mutant["edits"][:k] + mutant["edits"][k + 1 :]
                        assert not Graph(alter(base, subset)[0]).violations(target), (
                            name,
                            j,
                            "nonminimal",
                            k,
                        )
                    min_length = min(map(len, vs))
                    graphwide = target["kind"] in ("closed_cycle", "unreachable")
                    difficulty = (
                        5
                        if graphwide or len(causes) > 1
                        else max(1, min(4, min_length))
                    )
                    explicit = [f"invariant_{k}" for k in range(len(f["explicit"]))] + [
                        p["id"] for p in f["duties"]
                    ]
                    ids = set(explicit) & set(target["properties"])
                    eligible = bool(ids)
                    reason = (
                        "Explicit model duty "
                        + ", ".join(sorted(ids))
                        + " certifies this exact phenotype."
                        if ids
                        else "The common edition's external design intent is needed for this target."
                    )
                    certificates.append(
                        {
                            "id": ident,
                            "target": target,
                            "shortest_path": min(vs, key=len),
                            "declared_witness": witness,
                            "all_single_clause_reversions_remove_target": True,
                            "clean_counterpart_clear": True,
                            "reference_states": len(candidate.states),
                            "reference_edges": sum(map(len, candidate.edges)),
                        }
                    )
                row = {
                    "id": ident,
                    "domain": domain,
                    "family": name,
                    "split": "development" if ix < 2 else "independent",
                    "positive": bool(mutant),
                    "clean_id": clean_id,
                    "difficulty": difficulty,
                    "defect_type": mutant["defect_type"] if mutant else "control",
                    "label": mutant["label"] if mutant else f["exception"],
                    "tags": mutant["tags"] if mutant else [],
                    "a_eligible": eligible,
                    "a_reason": reason,
                    "causes": causes,
                    "target": target,
                    "witness": witness,
                    "shortest_steps": min_length,
                    "protected": same,
                    "reference_states": len(candidate.states),
                    "source": f["source"] or "synthetic",
                }
                rows.append(row)
                dump(out / "inputs" / "models" / (ident + ".json"), model)
                dump(out / "inputs" / "contracts" / (ident + ".json"), contracts)
    assert Counter((r["domain"], r["split"], r["positive"]) for r in rows) == {
        (d, s, p): n
        for d in PANELS
        for s, p, n in [
            ("development", True, 5),
            ("development", False, 2),
            ("independent", True, 5),
            ("independent", False, 3),
        ]
    }
    assert len({r["id"] for r in rows}) == 75
    dump(out / "oracle" / "cases.json", sorted(rows, key=lambda r: r["id"]))
    dump(out / "oracle" / "family-policies.json", catalogue)
    dump(out / "oracle" / "source-register.json", ORIGIN)
    dump(out / "oracle" / "author-certificates.json", certificates)
    print(
        "75 models, 25 clean reference graphs, 50 positive target checks and single-clause reversions certified."
    )
    print(
        "Difficulty",
        sorted(Counter(r["difficulty"] for r in rows).items()),
        "A",
        sum(r["a_eligible"] for r in rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=BASE)
    run(parser.parse_args().out)

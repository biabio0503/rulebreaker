"""Bound honest historical detector recall using only the archived tabletop oracle.

Print aggregate counters. No hand-coded game/defect names, witness hints, wall-clock
cutoff, state cap, product imports, or new holdout access.
"""

import argparse
import ast
import hashlib
import json
import time
from collections import Counter, deque
from pathlib import Path

import yaml
from oracle import Reference, expression
from score import witness_matches

ROOT = Path(__file__).resolve().parent
DEPTH = 8


class Graph:
    def __init__(self, model):
        self.ref = Reference(model)
        self.actors = list(model["actors"])
        self.moves = list(self.ref.grounded())
        self.positions = {}
        self.out = {}
        self.terms = {}
        self.initial = self.intern(self.ref.initial)

    def intern(self, position):
        key = tuple(tuple(sorted(position[a].items())) for a in self.actors)
        self.positions.setdefault(key, position)
        return key

    def edges(self, position):
        if position not in self.out:
            out = {}
            for m in self.moves:
                label = (m["actor"], m["action"], tuple(sorted(m["params"].items())))
                new, ok = self.ref.step(self.positions[position], m)
                if ok:
                    out[label] = self.intern(new)
            self.out[position] = out
        return self.out[position]

    def terminal(self, position):
        if position not in self.terms:
            self.terms[position] = all(
                expression(self.ref.model.get("terminal", False), row)
                for row in self.positions[position].values()
            )
        return self.terms[position]

    def dead(self, position):
        return not self.terminal(position) and not self.edges(position)

    def distances(self):
        levels = {self.initial: 0}
        queue = deque([self.initial])
        while queue:
            p = queue.popleft()
            if levels[p] >= DEPTH:
                continue
            for next_p in self.edges(p).values():
                if next_p not in levels:
                    levels[next_p] = levels[p] + 1
                    queue.append(next_p)
        return levels

    def loop_period(self, position):
        p = position
        for k in range(1, DEPTH + 1):
            successors = set(self.edges(p).values())
            if len(successors) != 1:
                return None
            (p,) = successors
            if p == position:
                return k
        return None


def possible_truth(g, end, prev, actor, action, depth, allowed, condition, wanted):
    row = g.positions[end][actor]
    env = {
        **row,
        **{f"prev_{k}": v for k, v in g.positions[prev][actor].items()},
        "action": action,
        "steps": depth,
        "allowed": allowed,
        "terminal": g.terminal(end),
        "deadlock": g.dead(end),
    }
    # Ignoring earlier path membership is an over-approximation at merged nodes.
    flags = (False, True) if depth and allowed and "cycle" in condition else (False,)
    return any(
        bool(expression(condition, {**env, "cycle": flag})) == wanted for flag in flags
    )


def measure(case):
    source = (ROOT / "mutations" / (case["id"] + ".yaml")).read_bytes()
    assert hashlib.sha256(source).hexdigest() == case["sha256"]
    t = Graph(yaml.safe_load(source))
    c = Graph(
        yaml.safe_load((ROOT / "games" / case["game"] / "model.yaml").read_bytes())
    )
    distances = t.distances()
    min_reward = {
        a: min(t.positions[p][a]["reward"] for p in distances) for a in t.actors
    }
    invariants = t.ref.model.get("invariants", [])
    refs = [
        {
            n.id
            for n in ast.walk(ast.parse(str(pred), mode="eval"))
            if isinstance(n, ast.Name)
        }
        for pred in invariants
    ]
    periods = {p: t.loop_period(p) for p in distances}
    types_any = set()
    legal_divergence = False
    joint_states = 0
    legal_edges = 0

    def assess(tp, cp, nt, nc, actor, action, depth, to, co):
        nonlocal legal_divergence
        check = case["check"]
        if not (
            possible_truth(t, nt, tp, actor, action, depth, to, check, True)
            and possible_truth(c, nc, cp, actor, action, depth, co, check, False)
        ):
            return
        legal_divergence = True
        if t.dead(nt) and not c.dead(nc):
            types_any.add("deadlock")
        if periods[nt] is not None and periods[nt] <= depth:
            types_any.add("closed_cycle")
        for a in t.actors:
            tr, cr = t.positions[nt][a], c.positions[nc][a]
            if tr["reward"] > min_reward[a]:
                types_any.add("reward_gap")
            for pred, names in zip(invariants, refs, strict=True):
                if (
                    not expression(pred, tr)
                    and expression(pred, cr)
                    and any(tr.get(x) != cr.get(x) for x in names)
                ):
                    types_any.add("invariant")

    start = t.initial, c.initial
    assess(*start, *start, t.ref.default, "", 0, False, False)
    frontier = {start}
    for depth in range(1, DEPTH + 1):
        joint_states += len(frontier)
        following = set()
        for tp, cp in frontier:
            clean_edges = c.edges(cp)
            for label, nt in t.edges(tp).items():
                legal_edges += 1
                co = label in clean_edges
                nc = clean_edges.get(label, cp)
                assess(tp, cp, nt, nc, *label[:2], depth, True, co)
                following.add((nt, nc))
        frontier = following
    joint_states += len(frontier)
    return bool(types_any), legal_divergence, joint_states, legal_edges, types_any


def certify(case, families):
    """For cases left open by the bound, try every accepted word with the frozen scorer.

    No positive reward gap survived the optimistic screen on this corpus. Refuse
    to upgrade a bound to an exact ceiling if that changes for a different corpus.
    """
    if "reward_gap" in families:
        return None, 0
    source = (ROOT / "mutations" / (case["id"] + ".yaml")).read_text()
    t = Graph(yaml.safe_load(source))
    c = Graph(
        yaml.safe_load((ROOT / "games" / case["game"] / "model.yaml").read_text())
    )
    keys = [t.initial]
    moves = []
    count = 0

    def visit(tp, cp):
        nonlocal count
        count += 1
        words = []
        if "invariant" in families:
            for i, predicate in enumerate(t.ref.model.get("invariants", [])):
                for a in t.actors:
                    if not expression(predicate, t.positions[tp][a]) and expression(
                        predicate, c.positions[cp][a]
                    ):
                        words.append(
                            {"kind": "invariant", "rule": f"{a}.invariant.{i}"}
                        )
        if "deadlock" in families and t.dead(tp) and not c.dead(cp):
            words.append({"kind": "deadlock", "rule": "deadlock"})
        if "closed_cycle" in families:
            words.extend(
                {"kind": "closed_cycle", "rule": "closed_cycle", "loop_start": i}
                for i, before in enumerate(keys[:-1])
                if before == tp
            )
        if words:
            trace = [t.positions[k] for k in keys]
            for claim in words:
                if witness_matches(
                    case,
                    dict(claim, moves=moves),
                    t.ref,
                    c.ref,
                    trace,
                    [True] * len(moves),
                ):
                    return True
        if len(moves) == DEPTH:
            return False
        clean_edges = c.edges(cp)
        for (actor, action, params), nt in t.edges(tp).items():
            nc = clean_edges.get((actor, action, params), cp)
            moves.append({"actor": actor, "action": action, "params": dict(params)})
            keys.append(nt)
            if visit(nt, nc):
                return True
            keys.pop()
            moves.pop()
        return False

    return visit(t.initial, c.initial), count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    started = time.perf_counter()
    by_split = {}
    for split in ("dev", "validation", "final"):
        totals = Counter()
        prior = {
            r["id"]
            for r in json.loads(
                (ROOT / "results" / f"current-{split}" / "cases.json").read_text()
            )
            if r["detected"]
        }
        cases = [
            c
            for path in sorted((ROOT / "ground_truth" / split).glob("*.json"))
            for c in json.loads(path.read_text())
            if c["role"] == "mutant"
        ]
        assert len(cases) == {"dev": 60, "validation": 20, "final": 20}[split]
        for case in cases:
            possible, divergent, states, edges, families = measure(case)
            seen = case["id"] in prior
            assert not seen or possible, (
                "Known legitimate positive excluded by the bound"
            )
            extra_witness, traversed = (False, 0)
            if possible and not seen:
                extra_witness, traversed = certify(case, families)
            totals.update(
                {
                    "certified": seen or extra_witness is True,
                    "unresolved": extra_witness is None,
                    "certification_words": traversed,
                    "positives": 1,
                    "observed": seen,
                    "honest_upper": possible,
                    "accepted_predicate_upper": divergent,
                    "layered_joint_states": states,
                    "accepted_labeled_edges": edges,
                }
            )
            totals.update({k: 1 for k in sorted(families)})
        by_split[split] = dict(totals)
    aggregate = sum((Counter(x) for x in by_split.values()), Counter())
    report = {
        "depth": DEPTH,
        "splits": by_split,
        "total": dict(aggregate),
        "elapsed_s": round(time.perf_counter() - started, 3),
    }
    result = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(result + "\n")
    print(result)


if __name__ == "__main__":
    main()

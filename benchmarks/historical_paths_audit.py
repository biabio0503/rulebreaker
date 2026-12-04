"""Independently count model-valid historical warning witnesses over ALL legal words.

The fixed score first requires the private defect predicate to distinguish a word
accepted by the mutant from the same word in the clean model. It then requires a
declared invariant violation, a real deadlock, a closed cycle or a positive reward
gap and attribution to the edit. Satisfying the first condition alone earns no TP.

This second audit never merges words, imports the original ceiling program, or uses
prior detected-case lists. It memoizes deterministic transitions and scalar condition
evaluations only. A concrete path and its exact cycle flags are retained until the
depth-first traversal unwinds. Results disclose aggregates only.
"""

import argparse
import ast
import hashlib
import json
import platform
import sys
import tempfile
import time
from collections import Counter, deque
from functools import cache
from pathlib import Path

import yaml
from oracle import Reference, expression
from run import historical_backend
from score import flat, witness_matches

ROOT = Path(__file__).resolve().parent
DEPTH = 8
HISTORICAL = "1a605c5481206f6464916a3d5ec873f855e72115"
SPLITS = {"dev": 60, "validation": 20, "final": 20}


def canonical(value):
    # JSON preserves distinct scalar types, e.g. true versus 1.
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def choice(actor, action, params):
    return canonical([actor, action, params])


class CheckedModel:
    """One independent scalar interpreter and one real product state per position."""

    def __init__(self, source, condition):
        from rulebreak.dsl.compiler import compile_model
        from rulebreak.engine import Engine

        self.oracle = Reference(yaml.safe_load(source))
        self.engine = Engine(compile_model(source))
        self.moves = {
            choice(m["actor"], m["action"], m["params"]): m
            for m in self.oracle.grounded()
        }
        self.product_moves = {
            choice(m.actor, m.action, dict(m.params)): m for m in self.engine.moves
        }
        assert self.moves.keys() == self.product_moves.keys(), "Ground choices differ"
        self.condition = condition
        self.edges = cache(self._edges)
        self.terminal = cache(self._terminal)
        self.deadlock = cache(self._deadlock)
        self.predicate = cache(self._predicate)
        self.positions = []
        self.product_states = []
        self.index = {}
        self.checked_transitions = 0
        self.intern(self.oracle.initial, self.engine.initial)

    def intern(self, position, product_state):
        identity = canonical(position)
        if identity in self.index:
            idx = self.index[identity]
            assert self.product_states[idx] == product_state, (
                "Position identity mismatch"
            )
            return idx
        snapshots = {
            a: self.engine.snapshot(product_state, a) for a in self.engine.actors
        }
        assert canonical(flat([snapshots])[0]) == identity, "Observed states differ"
        assert all(
            self.engine.terminal(product_state, a)
            == bool(expression(self.oracle.model.get("terminal", False), row))
            for a, row in position.items()
        ), "Terminal decisions differ"
        idx = len(self.positions)
        self.index[identity] = idx
        self.positions.append(position)
        self.product_states.append(product_state)
        return idx

    def _edges(self, idx):
        out = {}
        for label, raw in self.moves.items():
            position, allowed = self.oracle.step(self.positions[idx], raw)
            step = self.engine.step(self.product_states[idx], self.product_moves[label])
            assert allowed == step.allowed and step.reason != "EVALUATION_ERROR"
            following = self.intern(position, step.after)
            self.checked_transitions += 1
            if allowed:
                out[label] = following
        return out

    def _terminal(self, idx):
        return all(
            expression(self.oracle.model.get("terminal", False), row)
            for row in self.positions[idx].values()
        )

    def _deadlock(self, idx):
        return not self.terminal(idx) and not self.edges(idx)

    def _predicate(self, previous, current, actor, action, depth, allowed, repeats):
        return bool(
            expression(
                self.condition,
                {
                    **self.positions[current][actor],
                    **{
                        f"prev_{k}": v
                        for k, v in self.positions[previous][actor].items()
                    },
                    "action": action,
                    "steps": depth,
                    "allowed": allowed,
                    "cycle": repeats,
                    "terminal": self.terminal(current),
                    "deadlock": self.deadlock(current),
                },
            )
        )

    def minimum_rewards(self):
        """A lower bound for any candidate normal comparator in the same horizon."""
        levels = {0: 0}
        queue = deque([0])
        while queue:
            idx = queue.popleft()
            if levels[idx] == DEPTH:
                continue
            for following in self.edges(idx).values():
                if following not in levels:
                    levels[following] = levels[idx] + 1
                    queue.append(following)
        return {
            a: min(self.positions[idx][a]["reward"] for idx in levels)
            for a in self.oracle.model["actors"]
        }


def measure(case):
    from rulebreak.engine import Move

    source = (ROOT / "mutations" / (case["id"] + ".yaml")).read_bytes()
    assert hashlib.sha256(source).hexdigest() == case["sha256"]
    target = CheckedModel(source.decode(), case["check"])
    clean = CheckedModel(
        (ROOT / "games" / case["game"] / "model.yaml").read_text(), case["check"]
    )
    minima = target.minimum_rewards()
    invariants = target.oracle.model.get("invariants", [])
    field_names = [
        {
            n.id
            for n in ast.walk(ast.parse(str(p), mode="eval"))
            if isinstance(n, ast.Name)
        }
        for p in invariants
    ]
    words = 0
    meets_predicate = positive_gap_possible = has_warning = certified = False
    target_path, clean_path, moves, clean_decisions = [0], [0], [], []

    def true_reports(target_idx, clean_idx, target_repeats, clean_repeats):
        for i, (predicate, names) in enumerate(
            zip(invariants, field_names, strict=True)
        ):
            for actor in target.oracle.model["actors"]:
                row, base = (
                    target.positions[target_idx][actor],
                    clean.positions[clean_idx][actor],
                )
                if (
                    not expression(predicate, row)
                    and expression(predicate, base)
                    and any(row.get(k) != base.get(k) for k in names)
                ):
                    yield {"kind": "invariant", "rule": f"{actor}.invariant.{i}"}
        if target.deadlock(target_idx) and not clean.deadlock(clean_idx):
            yield {"kind": "deadlock", "rule": "deadlock"}
        if target_repeats and not clean_repeats:
            for i, earlier in enumerate(target_path[:-1]):
                if earlier == target_idx and all(
                    set(target.edges(before).values()) == {after}
                    for before, after in zip(
                        target_path[i:-1], target_path[i + 1 :], strict=True
                    )
                ):
                    yield {
                        "kind": "closed_cycle",
                        "rule": "closed_cycle",
                        "loop_start": i,
                    }

    def check_word():
        nonlocal words, meets_predicate, positive_gap_possible, has_warning, certified
        words += 1
        old_target, old_clean = (target_path[-2], clean_path[-2]) if moves else (0, 0)
        t, c = target_path[-1], clean_path[-1]
        last = moves[-1] if moves else {"actor": target.oracle.default, "action": ""}
        actor, action = last["actor"], last["action"]
        target_repeats = bool(moves and t in target_path[:-1])
        clean_allowed = bool(clean_decisions and clean_decisions[-1])
        clean_repeats = clean_allowed and c in clean_path[:-1]
        if not target.predicate(
            old_target, t, actor, action, len(moves), bool(moves), target_repeats
        ):
            return
        if clean.predicate(
            old_clean, c, actor, action, len(moves), clean_allowed, clean_repeats
        ):
            return
        meets_predicate = True
        positive_gap_possible |= any(
            target.positions[t][a]["reward"] > v for a, v in minima.items()
        )
        for report in true_reports(t, c, target_repeats, clean_repeats):
            has_warning = True
            if certified:
                return
            states = [target.positions[idx] for idx in target_path]
            if not witness_matches(
                case,
                {**report, "moves": moves},
                target.oracle,
                clean.oracle,
                states,
                [True] * len(moves),
            ):
                continue
            # Establish the lower bound with the actual product's exact replay.
            replay = target.engine.replay(
                [
                    Move(m["actor"], m["action"], tuple(m["params"].items()))
                    for m in moves
                ]
            )
            frames = [target.engine.initial, *(step.after for step in replay.steps)]
            assert all(step.allowed for step in replay.steps)
            snapshots = [
                {a: target.engine.snapshot(p, a) for a in target.engine.actors}
                for p in frames
            ]
            assert canonical(flat(snapshots)) == canonical(states)
            certified = True
            return

    def traverse():
        check_word()
        if len(moves) == DEPTH:
            return
        c = clean_path[-1]
        clean_edges = clean.edges(c)
        for label, nxt in target.edges(target_path[-1]).items():
            moves.append(target.moves[label])
            target_path.append(nxt)
            clean_path.append(clean_edges.get(label, c))
            clean_decisions.append(label in clean_edges)
            traverse()
            moves.pop()
            target_path.pop()
            clean_path.pop()
            clean_decisions.pop()

    traverse()
    result = {
        "cases": 1,
        "legal_words": words,
        "predicate_cases": int(meets_predicate),
        "potential_positive_reward_cases": int(positive_gap_possible),
        "warning_before_localization_cases": int(has_warning),
        "honest_upper_cases": int(has_warning or positive_gap_possible),
        "accepted_witness_cases": int(certified),
        "engine_oracle_transition_checks": target.checked_transitions
        + clean.checked_transitions,
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-revision", default=HISTORICAL)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    started = time.monotonic()
    totals, splits = Counter(), {}
    with tempfile.TemporaryDirectory(prefix="tabletop-original-engine-") as temp:
        backend, revision = historical_backend(args.engine_revision, Path(temp))
        sys.path.insert(0, str(backend))
        for split, expected in SPLITS.items():
            part = Counter()
            for path in sorted((ROOT / "ground_truth" / split).glob("*.json")):
                for case in json.loads(path.read_bytes()):
                    if case["role"] == "mutant":
                        part.update(measure(case))
            assert part["cases"] == expected
            splits[split] = dict(part)
            totals.update(part)
    report = {
        "engine_revision": revision,
        "source_sha256": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in ("historical_paths_audit.py", "oracle.py", "score.py")
        },
        "python": platform.python_version(),
        "depth": DEPTH,
        "splits": splits,
        "total": dict(totals),
        "seconds": round(time.monotonic() - started, 3),
        "exact_ceiling_if_bounds_meet": (
            totals["accepted_witness_cases"]
            if totals["accepted_witness_cases"] == totals["honest_upper_cases"]
            else None
        ),
        "scope": "The predicate alone ignores the warning family. Positive reward is necessary for a real reward gap. The actual grader additionally requires attribution. Work counts include empty words and repeated comparisons of a clean model across mutants. This is witness existence, not product detection.",
    }
    encoded = json.dumps(report, indent=2)
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(encoded + "\n")
    print(encoded)


if __name__ == "__main__":
    main()

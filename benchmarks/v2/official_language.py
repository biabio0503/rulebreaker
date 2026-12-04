"""Check publisher-original clauses via privately supplied, hash-verified text and frozen models."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

import argparse
import gzip
import hashlib
import importlib.util
import itertools
import json
from collections import deque
from pathlib import Path

import yaml
from oracle import Reference, expression

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("v2_product_adapter", HERE / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def uniform(value, aliases):
    name = value.casefold().replace("_", "")
    return any(alias in name for alias in aliases)


def agreement(oracle):
    # Independently bind the four separately grounded predicates to booleans.
    # An alternative algebraic encoding requires an independent binding review.
    symbols = oracle.model["state"]
    dims = []
    for role in (("white", "first", "player1"), ("black", "second", "player2")):
        for condition in (("moved", "hasmove"), ("agreed", "consent", "agree")):
            options = [
                f
                for f, d in symbols.items()
                if d["type"] == "bool" and uniform(f, role) and uniform(f, condition)
            ]
            if len(options) != 1:
                return False, 0, "missing_independent_bindings"
            dims.append(options[0])
    if len(set(dims)) != 4:
        return False, 0, "ambiguous_bindings"
    checked = 0
    for bits in itertools.product((False, True), repeat=4):
        position = {a: v | dict(zip(dims, bits)) for a, v in oracle.initial.items()}
        expect = all(bits)
        actual = all(
            expression(oracle.model.get("terminal", False), row)
            for row in position.values()
        )
        outcome = any(
            v is True
            for row in position.values()
            for f, v in row.items()
            if uniform(f, ("draw", "tie"))
        )
        checked += 1
        if actual != expect or outcome != expect:
            return False, checked, "behavior_divergence"
        if actual and any(oracle.step(position, m)[1] for m in oracle.grounded()):
            return False, checked, "post_terminal_move"
    return True, checked, "truth_table_verified"


def pass_game(oracle):
    actors = oracle.model["actors"]
    if len(actors) != 2:
        return False, 0, "missing_seat_binding"
    alphabet = {
        "pass": ("pass", "넘김", "포기"),
        "play": ("place", "play", "돌놓", "착수", "놓기"),
    }
    choices = {}
    for actor, kind in itertools.product(actors, alphabet):
        options = [
            m
            for m in oracle.grounded()
            if m["actor"] == actor and uniform(m["action"], alphabet[kind])
        ]
        if len(options) != 1:
            return False, 0, "missing_action_or_ambiguous_binding"
        choices[actor, kind] = options[0]
    queue = deque([(oracle.initial, [], False)])
    checked = 0
    while queue:
        position, word, stopped = queue.popleft()
        actual = all(
            expression(oracle.model.get("terminal", False), row)
            for row in position.values()
        )
        checked += 1
        if actual != stopped:
            return False, checked, "terminal_divergence"
        if stopped:
            if any(oracle.step(position, m)[1] for m in choices.values()):
                return False, checked, "post_terminal_move"
            continue
        if len(word) == 4:
            continue
        current = actors[len(word) % 2]
        if word and word[-1] == "pass":
            wrong, ok = oracle.step(
                position, choices[actors[(len(word) - 1) % 2], "pass"]
            )
            if ok and all(
                expression(oracle.model.get("terminal", False), v)
                for v in wrong.values()
            ):
                return False, checked, "same_actor_false_terminal"
        for kind in alphabet:
            after, ok = oracle.step(position, choices[current, kind])
            if not ok:
                return False, checked, "required_choice_rejected"
            queue.append(
                (after, word + [kind], bool(word and word[-1] == kind == "pass"))
            )
    return True, checked, "prefixes_verified"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("collect", "grade"))
    ap.add_argument("--texts", type=Path, required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    manifest = json.loads((HERE / "official.json").read_text())
    texts = json.loads(args.texts.read_text())
    if texts.keys() != manifest.keys() or any(
        hashlib.sha256(s.encode()).hexdigest() != manifest[k]["sha256"]
        for k, s in texts.items()
    ):
        raise ValueError("Original clause fingerprint mismatch")
    data = {k: {"text": text} for k, text in texts.items()}
    if args.stage == "collect":
        runner.payloads = lambda *_: data
        args.panel = "official"
        args.repair = False
        args.jobs = 1
        runner.collect(args)
        return
    frozen = (args.out / "raw.json.gz").read_bytes()
    proof = json.loads((args.out / "freeze.json").read_text())
    if (
        hashlib.sha256(frozen).hexdigest() != proof["raw_sha256"]
        or hashlib.sha256(runner.canonical(data)).hexdigest() != proof["input_sha256"]
    ):
        raise ValueError("Frozen input/output mismatch")
    predictions = json.loads(gzip.decompress(frozen))
    results = {}
    for k, pred in predictions.items():
        candidates = pred.get("candidates", [])
        if len(candidates) != 1:
            verdict = (
                False,
                0,
                "abstained" if not candidates else "ambiguous_candidates",
            )
        else:
            try:
                oracle = Reference(yaml.safe_load(candidates[0]["source"]))
                verdict = (agreement if k.startswith("en_") else pass_game)(oracle)
            except (KeyError, ValueError, TypeError):
                verdict = (False, 0, "unverified_encoding")
        results[k] = {
            "passed": verdict[0],
            "verified_prefixes_or_valuations": verdict[1],
            "reason": verdict[2],
            "questions": len(pred.get("questions", [])),
        }
    report = {
        "source_manifest_commit": "5f4390f",
        "freeze": proof,
        "clause_outcomes": results,
    }
    outfile = args.out / "official-summary.json"
    if outfile.exists():
        raise ValueError("Preserve the original grade in its output directory")
    outfile.write_text(json.dumps(report, indent=2) + "\n")
    print(results)


if __name__ == "__main__":
    main()

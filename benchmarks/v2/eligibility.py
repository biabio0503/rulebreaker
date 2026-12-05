"""Pre-prediction A certificates from declared candidate invariants and independent labels."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

import argparse
import ast
import json
from collections import deque

import yaml
from evaluation_common import key
from oracle import Reference, expression
from panels import all_trials


def names(predicate):
    parsed = ast.parse(str(predicate), mode="eval")
    return {n.id for n in ast.walk(parsed) if isinstance(n, ast.Name)}


def normalized(predicate):
    return {
        name.removeprefix("post_").removeprefix("pre_").removeprefix("prev_")
        for name in names(predicate)
    }


def certificate(trial):
    if not trial.truth:
        return {"status": "normal"}
    candidate = Reference(yaml.safe_load(trial.candidate))
    clean = Reference(yaml.safe_load(trial.reference))
    invariants = candidate.model.get("invariants", [])
    # A declared invariant can justify only a defect connected to that predicate.
    # No V1 rulebook made reaching its terminal condition a required behavior.
    if any(
        not any(normalized(t) & normalized(p) for p in invariants) for t in trial.truth
    ):
        return {
            "status": "external_intent",
            "reason": "No declared predicate constrains all labeled observations",
        }
    cache = {}

    def inspect(word):
        a, ok = candidate.replay(word)
        b, _ = clean.replay(word)
        if not all(ok[:-1]):
            return
        for t in trial.truth:
            if t in cache or not candidate.check(word, t) or clean.check(word, t):
                continue
            for i, p in enumerate(invariants):
                for actor, fields in a[-1].items():
                    common = normalized(p) & normalized(t)
                    if (
                        not expression(p, fields)
                        and expression(p, b[-1][actor])
                        and any(fields.get(f) != b[-1][actor].get(f) for f in common)
                    ):
                        cache[t] = {"assertion": "invariants." + str(i), "moves": word}
                        break

    if trial.baseline:
        inspect(trial.baseline["witness"])
    queue = deque([(candidate.initial, clean.initial, [])])
    seen = {key((candidate.initial, clean.initial))}
    cutoff = False
    history_sensitive = any(names(t) & {"steps", "cycle"} for t in trial.truth)
    while queue and len(cache) != len(trial.truth):
        a, b, word = queue.popleft()
        for m in candidate.grounded():
            x, ok = candidate.step(a, m)
            y, _ = clean.step(b, m)
            # No certificate exists on a regular state for which all constraints hold.
            if any(not expression(p, v) for v in x.values() for p in invariants):
                inspect(word + [m])
            if not ok:
                continue
            pair = key((x, y))
            if pair in seen:
                continue
            if len(word) >= 23 or len(seen) >= 12000:
                cutoff = True
                continue
            seen.add(pair)
            queue.append((x, y, word + [m]))
    if len(cache) == len(trial.truth):
        return {"status": "eligible", "certificates": list(cache.values())}
    if cutoff or history_sensitive:
        return {
            "status": "unadjudicated",
            "reason": "No certificate; state/depth budget or history-sensitive predicate",
        }
    return {
        "status": "external_intent",
        "reason": "Oracle closure found no matching declared invariant",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = {trial.key: certificate(trial) for trial in all_trials()}
    args.output.write_text(json.dumps(rows, sort_keys=True, indent=2) + "\n")

"""Offline utilities for public fixtures, independent adjudication and repair controls."""

import gzip
import hashlib
import json
import time
from collections import deque
from pathlib import Path

from build import edited
from oracle import Reference, expression

HERE = Path(__file__).resolve().parent
SPLITS = {"dev": 90, "validation": 30, "final": 30}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def records(split_name=None):
    # Only this evaluation process may load the labels. Workers receive
    # anonymous inputs, never paths, game/case IDs, traces, edits or roles.
    cases = []
    for split, count in SPLITS.items():
        if split_name is not None and split != split_name:
            continue
        group = [
            case
            for path in (HERE / "ground_truth" / split).glob("*.json")
            for case in json.loads(path.read_bytes())
            if case["split"] == split
        ]
        if len(group) != count:
            raise ValueError(f"Wrong denominator for {split}")
        cases.extend(group)
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Duplicate evaluation IDs")
    return sorted(cases, key=lambda c: c["id"])


def archive(path, content):
    encoded = json.dumps(
        content, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    path.write_bytes(gzip.compress(encoded, compresslevel=9, mtime=0))
    return sha(path.read_bytes())


def key(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def frame(oracle, position):
    return {
        "positions": position,
        "terminal": {
            a: bool(expression(oracle.model.get("terminal", False), p))
            for a, p in position.items()
        },
    }


def independent_distance(c, r):
    """Search independently with the scalar interpreter. Return the minimal distance, or a scoped absence."""
    start = (c.initial, r.initial)
    motions = {key(m): m for o in (c, r) for m in o.grounded()}
    seen = {key(start)}
    queue = deque([(start, 0)])
    cutoff = False
    if key(frame(c, start[0])) != key(frame(r, start[1])):
        return 0, "difference"
    deadline = time.monotonic() + 10
    while queue:
        (a, b), d = queue.popleft()
        if d == 8:
            cutoff = True
            continue
        for m in motions.values():
            if time.monotonic() >= deadline:
                return None, "timeout"
            x, xc = c.step(a, m)
            y, yr = r.step(b, m)
            if xc != yr or key(frame(c, x)) != key(frame(r, y)):
                return d + 1, "difference"
            if xc:
                pair = (x, y)
                identity = key(pair)
                if identity not in seen:
                    if len(seen) >= 12000:
                        return None, "state_limit"
                    seen.add(identity)
                    queue.append((pair, d + 1))
    return None, "depth_limit" if cutoff else "closure"


def locations(model, witness):
    paths = []
    for loc in witness["locations"]:
        if loc["side"] != "candidate":
            continue
        parts = list(loc["path"])
        if parts[:1] == ["actions"] and len(parts) > 1 and type(parts[1]) is int:
            parts[1] = model["actions"][parts[1]]["id"]
        paths.append(".".join(map(str, parts)))
    return paths


def trace(oracle, moves):
    states, allowed = oracle.replay(moves)
    return [frame(oracle, s) for s in states], allowed


def check_protected(fixed, original, control):
    """Replay one sealed legitimate position with its independently authored starting options."""
    try:
        variant = Reference(edited(fixed.model, control["edits"])[0])
        sealed = Reference(edited(original.model, control["edits"])[0])
        word = control["witness"]
        states, allowed = variant.replay(word)
        return (
            key(states) == key(control["reference_states"])
            and key(allowed) == key(control["reference_decisions"])
            and key(trace(variant, word)) == key(trace(sealed, word))
            and variant.check(word, control["check"])
        )
    except (KeyError, ValueError, IndexError, StopIteration):
        return False

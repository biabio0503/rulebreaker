"""Independently replay reported downstream edition consequences on the public positions."""

# ruff: noqa: I001
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

import argparse
import gzip
import hashlib
import json
import re
from collections import deque
from copy import deepcopy
from pathlib import Path

import yaml
from panels import panel_trials
from oracle import Reference, expression
from reference_score import key


def audit(trial, output):
    groups = output.get("dependent_observations", {})
    if not groups:
        return []
    c = Reference(yaml.safe_load(trial.candidate))
    r = Reference(yaml.safe_load(trial.reference))
    required = trial.policy.get("required", [])
    reported = {
        w["property_id"]
        for w in output["findings"]
        if w.get("certainty") == "CONFIRMED"
    }
    queue = deque([(c.initial, r.initial, 0)])
    seen = set()
    decisions = {k: [] for k in groups}
    choices = {key(m): m for oracle in (c, r) for m in oracle.grounded()}
    while queue:
        a, b, d = queue.popleft()
        for label, fields in groups.items():
            match = re.fullmatch(
                r"(permission|terminal)\[([a-zA-Z_0-9]+)(?:\.([a-zA-Z_0-9]+))?\]", label
            )
            if not match:
                raise ValueError("Malformed dependent label")
            kind, actor, action = match.groups()
            if not set(fields) <= reported or not all(
                (f in required or "*" in required)
                and f not in trial.policy.get("allowed", [])
                for f in fields
            ):
                decisions[label].append(False)
                continue
            fixed = deepcopy(a)
            for f in fields:
                field = f.split(".")[-1]
                for ac in a:
                    fixed[ac][field] = b[ac][field]
            if kind == "terminal":
                decisions_ = [
                    tuple(
                        bool(expression(oracle.model.get("terminal", False), s[actor]))
                        for oracle, s in ((c, a), (r, b), (c, fixed))
                    )
                ]
            else:
                if c.actions[action] != r.actions[action]:
                    decisions[label].append(False)
                    continue
                decisions_ = [
                    tuple(
                        oracle.step(s, m)[1]
                        for oracle, s in ((c, a), (r, b), (c, fixed))
                    )
                    for m in choices.values()
                    if m["action"] == action and m["actor"] == actor
                ]
            for before, expected, after in decisions_:
                if before != expected:
                    decisions[label].append(
                        after == expected
                        and c.model.get("terminal") == r.model.get("terminal")
                    )
        for m in choices.values():
            x, ok = c.step(a, m)
            y, normal = r.step(b, m)
            if not ok or not normal:
                continue
            pair = key((x, y))
            if pair not in seen:
                if d >= 24 or len(seen) >= 12000:
                    raise ValueError("Counterfactual audit incomplete")
                seen.add(pair)
                queue.append((x, y, d + 1))
    return [
        {"label": k, "reproduced": bool(v) and all(v), "checked_mismatches": len(v)}
        for k, v in decisions.items()
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    args = p.parse_args()
    proof = json.loads((args.capture / "freeze.json").read_text())
    blob = (args.capture / "raw.json.gz").read_bytes()
    if hashlib.sha256(blob).hexdigest() != proof["raw_sha256"]:
        raise ValueError("Changed predictions")
    frozen = json.loads(gzip.decompress(blob))
    rows = []
    for t in panel_trials(proof["panel"]):
        if proof.get("split") not in (None, t.split):
            continue
        rows.extend({"id": t.key, **r} for r in audit(t, frozen[t.key + "/reference"]))
    (args.capture / "grouped.json").write_text(json.dumps(rows, indent=2) + "\n")
    print(
        "Verified",
        sum(r["reproduced"] for r in rows),
        "/",
        len(rows),
        "reported downstream relationships",
    )


if __name__ == "__main__":
    main()

"""Bound trace-attributable legacy positives under the frozen B/C information contracts.

Uses only the emulator, labels and preregistered input policies. No product output is read.
A cutoff or history-sensitive non-closure contributes to the conservative upper bound.
"""

# ruff: noqa: I001
import argparse
import json
import sys
import time
from collections import Counter, deque
from functools import cache
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))
from panels import legacy_trials
from eligibility import names, normalized
from evidence import total
from oracle import Reference, expression
from reference_score import key


class Machine:
    def __init__(self, text, choices, truth):
        self.ref = Reference(yaml.safe_load(text))
        self.choices = choices
        self.positions = [self.ref.initial]
        self.ids = {key(self.ref.initial): 0}
        self.truth = truth
        self.symbols = names(truth)
        self.row = self.ref.default
        self.edges = cache(self._edges)
        self.end = cache(self._terminal)

    def _edges(self, index):
        out = []
        for m in self.choices:
            state, ok = self.ref.step(self.positions[index], m)
            code = key(state) if ok else None
            if ok and code not in self.ids:
                self.ids[code] = len(self.positions)
                self.positions.append(state)
            out.append((self.ids[code] if ok else index, ok))
        return out

    def _terminal(self, index):
        return all(
            expression(self.ref.model.get("terminal", False), v)
            for v in self.positions[index].values()
        )

    def env(self, prev, now, mi, ok, length, history):
        actor = self.choices[mi]["actor"] if mi is not None else self.row
        before = self.positions[prev][actor]
        after = self.positions[now][actor]
        result = {
            **after,
            **{"prev_" + k: v for k, v in before.items()},
            "steps": length,
            "allowed": ok,
            "action": self.choices[mi]["action"] if mi is not None else "",
            "terminal": self.end(now),
            "cycle": bool(ok and now in history),
        }
        if "deadlock" in self.symbols:
            result["deadlock"] = not self.end(now) and not any(
                a for _, a in self.edges(now)
            )
        return result


def possible_b(t, c, old, new, mi, ok, props):
    """Which enforceable observation scopes are genuinely violated at this step?"""
    actor = c.choices[mi]["actor"] if mi is not None else c.row
    pre = c.positions[old][actor]
    post = c.positions[new][actor]
    before = pre | {"pre_" + f: v for f, v in pre.items()}
    both = before | post | {"post_" + f: v for f, v in post.items()}
    out = []
    for p in props:
        kind = p["kind"]
        if p.get("actor") not in (None, actor):
            continue
        if "action" in p and (mi is None or p["action"] != c.choices[mi]["action"]):
            continue
        if not expression(p.get("when", True), before if "action" in p else post):
            continue
        if (
            (
                kind == "invariant"
                and (mi is None or ok)
                and not expression(p["expect"], post)
            )
            or kind == "transition"
            and ok
            and not expression(p["expect"], both)
        ):
            out.append((p["id"], normalized(p["expect"])))
        elif kind == "resource_conservation" and ok:
            if total(c.ref, c.positions[old], p) != total(c.ref, c.positions[new], p):
                out.append((p["id"], set(p["fields"])))
        elif kind not in {"invariant", "transition", "resource_conservation"}:
            raise ValueError("Unadjudicated property language")
    return out


def audit(t, mode):
    truth = t.truth[0]
    target = normalized(truth)
    cref = Reference(yaml.safe_load(t.candidate))
    rref = Reference(yaml.safe_load(t.reference))
    choices = list({key(m): m for ref in (cref, rref) for m in ref.grounded()}.values())
    c, r = Machine(t.candidate, choices, truth), Machine(t.reference, choices, truth)
    if mode == "intent":
        scopes = set().union(
            *(
                set(p["fields"]) if "fields" in p else normalized(p["expect"])
                for p in t.properties
            )
        )
    else:
        req = t.policy.get("required", [])
        scopes = ({"allowed", "action"} if "permission" in req else set()) | (
            set(req) - {"permission"}
        )

    def record(status, n=0, **extra):
        return {
            "id": t.key,
            "game": t.game,
            "split": t.split,
            "mode": mode,
            "status": status,
            "nodes": n,
            **extra,
        }

    if not target & scopes:
        return record("no_intersecting_obligation")
    history_sensitive = "cycle" in names(truth)
    # No historical positive uses steps, but keep depth in the key when required.
    step_sensitive = "steps" in names(truth)
    queue = deque([(0, 0, (), frozenset(), frozenset())])
    seen = {(0, 0, 0)}
    until = time.monotonic() + 3
    cut = None
    edges = 0

    def check(a, b, x, y, mi, oa, ob, word, ah, bh):
        if mode == "intent":
            scopes = possible_b(t, c, a, x, mi, oa, t.properties)
        else:
            scopes = []
            if mi is not None and oa != ob and "permission" in req:
                scopes.append(("permission", {"allowed", "action"}))
            if (mi is None or oa and ob) and c.end(x) != r.end(y) and "terminal" in req:
                scopes.append(("terminal", {"terminal"}))
            if (
                (mi is None or oa and ob)
                and "reward" in req
                and c.positions[x][c.row]["reward"] != r.positions[y][r.row]["reward"]
            ):
                scopes.append(("reward", {"reward"}))
        if not scopes:
            return None
        ae = c.env(a, x, mi, oa, len(word), ah)
        be = r.env(b, y, mi, ob, len(word), bh)
        if expression(truth, ae) and not expression(truth, be):
            for identity, read in scopes:
                if any(key(ae.get(f)) != key(be.get(f)) for f in target & read):
                    return record(
                        "certified",
                        len(seen),
                        property=identity,
                        word=[choices[i] for i in word],
                    )
        return None

    hit = check(0, 0, 0, 0, None, False, False, (), set(), set())
    if hit:
        return hit
    while queue:
        a, b, word, ah, bh = queue.popleft()
        if time.monotonic() >= until:
            return record("time_limit", len(seen))
        for i, ((x, ok), (y, nok)) in enumerate(
            zip(c.edges(a), r.edges(b), strict=True)
        ):
            if len(word) == 24:
                if ok and (mode == "intent" or nok) and (x, y, 0) not in seen:
                    cut = "depth_limit"
                continue
            edges += 1
            if edges > 1000000:
                return record("transition_limit", len(seen))
            nextword = word + (i,)
            history_a = ah | {a}
            history_b = bh | {b}
            hit = check(a, b, x, y, i, ok, nok, nextword, history_a, history_b)
            if hit:
                return hit
            if not ok or (mode == "reference" and not nok):
                continue
            identity = (x, y, len(nextword) if step_sensitive else 0)
            if identity not in seen:
                if len(seen) >= 12000:
                    return record("state_limit", len(seen))
                seen.add(identity)
                queue.append((x, y, nextword, history_a, history_b))
    if history_sensitive:
        cut = cut or "history_not_exhausted"
    return record(cut or "no_match_in_closure", len(seen))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    trials = [t for t in legacy_trials() if t.truth]
    rows = [audit(t, m) for t in trials for m in ("intent", "reference")]
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "opportunities.json").exists():
        raise ValueError("Choose a fresh output directory")
    summary = {}
    for mode in ("intent", "reference"):
        tally = Counter(r["status"] for r in rows if r["mode"] == mode)
        summary[mode] = {
            "total": sum(tally.values()),
            "certified": tally["certified"],
            "upper": sum(tally.values())
            - tally["no_intersecting_obligation"]
            - tally["no_match_in_closure"],
            "status": tally,
        }
    (args.out / "opportunities.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n"
    )
    print(summary)


if __name__ == "__main__":
    main()

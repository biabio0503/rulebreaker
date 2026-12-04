"""Score anonymous executable drafts against independent state/permission expectations."""

import itertools
import json
import time
from collections import Counter, deque

import yaml
from design_oracle import CHOICES, INITIAL, terminal, transition
from historical_witnesses import EXAMPLES
from oracle import Reference, expression


class Cutoff(Exception):
    pass


def key(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class Model:
    def __init__(self, source):
        self.oracle = Reference(yaml.safe_load(source))
        self.choices = list(self.oracle.grounded())
        self.deadline = time.monotonic() + 10
        self.states = {}
        self.edges = {}
        self.root = self.intern(self.oracle.initial)

    def check_time(self):
        if time.monotonic() >= self.deadline:
            raise Cutoff

    def intern(self, state):
        k = key(state)
        self.states.setdefault(k, state)
        if len(self.states) > 12000:
            raise Cutoff
        return k

    def edge(self, state, m):
        self.check_time()
        if (state, m) not in self.edges:
            n, ok = self.oracle.step(self.states[state], self.choices[m])
            self.edges[state, m] = (self.intern(n), ok)
        return self.edges[state, m]

    def closure(self):
        q = deque([self.root])
        seen = {self.root}
        while q:
            s = q.popleft()
            for m in range(len(self.choices)):
                t, ok = self.edge(s, m)
                if ok and t not in seen:
                    seen.add(t)
                    q.append(t)
        return list(seen)

    def ended(self, s):
        return all(
            bool(expression(self.oracle.model.get("terminal", False), row))
            for row in self.states[s].values()
        )

    def projections(self, initial, score):
        fields = set(self.oracle.model["state"])
        if score:
            fields.add("reward")
        choices = []
        for expected in initial:
            choices.append(
                [
                    (a, f)
                    for a, row in self.oracle.initial.items()
                    for f in sorted(fields)
                    if type(row[f]) is type(expected) and row[f] == expected
                ]
            )
        for projection in itertools.product(*choices):
            self.check_time()
            if len(set(projection)) == len(projection):
                yield projection

    def read(self, state, projection):
        return tuple(self.states[state][a][f] for a, f in projection)


def matches_game(name, source):
    """Seek a single consistent observation and action correspondence over full closure."""
    m = Model(source)
    nodes = m.closure()
    viable = [i for i in range(len(m.choices)) if any(m.edge(s, i)[1] for s in nodes)]
    actions = CHOICES[name]
    if len(viable) < len(actions):
        return False
    reachable = {INITIAL[name]}
    todo = [INITIAL[name]]
    while todo:
        pos = todo.pop()
        for a in actions:
            n = transition(name, pos, a)
            if n is not None and n not in reachable:
                todo.append(n)
                reachable.add(n)
    terms = {s: m.ended(s) for s in nodes}
    for projection in m.projections(INITIAL[name], name in {"score", "first_award"}):
        readings = {s: m.read(s, projection) for s in nodes}
        if set(readings.values()) != reachable or any(
            terms[s] != terminal(name, v) for s, v in readings.items()
        ):
            continue
        possible = []
        for i in viable:
            aliases = set()
            for a in actions:
                for s, pos in readings.items():
                    target, ok = m.edge(s, i)
                    expected = transition(name, pos, a)
                    if ok != (expected is not None) or (
                        ok and readings[target] != expected
                    ):
                        break
                else:
                    aliases.add(a)
            if not aliases:
                break
            possible.append(aliases)
        else:
            # Every legal concrete choice must have a stable logical meaning, and
            # distinct logical choices must each have a corresponding concrete move.
            def cover(remaining, used, available=possible):
                if not remaining:
                    return True
                a, *tail = remaining
                return any(
                    i not in used and a in kinds and cover(tail, used | {i})
                    for i, kinds in enumerate(available)
                )

            if cover(actions, set()):
                return True
    return False


def matches_historic(name, source):
    """Check only the explicit published historical paths; do not infer a full game."""
    model = Model(source)
    initial, branches = EXAMPLES[name]
    for axes in model.projections(initial, name in {"reward", "bonus"}):

        def follow(branch, step, position, assignment, axes=axes):
            model.check_time()
            if branch == len(branches):
                return True
            if step == len(branches[branch]):
                return follow(branch + 1, 0, model.root, assignment)
            abstract, wanted, v, t = branches[branch][step]
            candidates = (
                [assignment[abstract]]
                if abstract in assignment
                else [
                    i for i in range(len(model.choices)) if i not in assignment.values()
                ]
            )
            for i in candidates:
                n, ok = model.edge(position, i)
                if (
                    ok != wanted
                    or model.read(n, axes) != v
                    or (t is not None and t != model.ended(n))
                ):
                    continue
                if name == "exchange" and wanted:
                    # A reverse exchange is either absent or denied. Check all
                    # concrete options after the first and second forward trade.
                    def reverse(j, n=n, axes=axes):
                        r, allowed = model.edge(n, j)
                        coins, medals = model.read(r, axes)
                        return allowed and coins > v[0] and medals < v[1]

                    if any(reverse(j) for j in range(len(model.choices))):
                        continue
                if follow(branch, step + 1, n, {**assignment, abstract: i}):
                    return True
            return False

        if follow(0, 0, model.root, {}):
            return True
    return False


def evaluate(case, raw, historic=False):
    response = raw.get("response", {})
    candidates = response.get("candidates", [])
    row = {
        "id": case.get("case", case.get("id")),
        "family": case.get("family"),
        "language": case.get("language"),
        "style": case.get("style"),
        "http": raw.get("http"),
        "count": len(candidates),
        "outcomes": [],
    }
    supported = historic or case["family"] in INITIAL
    row["specified"] = supported
    row["clarified"] = bool(
        raw.get("http") == 200
        and not candidates
        and response.get("text") == case["text"]
        and response.get("questions")
        and response.get("requires_confirmation")
    )
    compiled = raw.get("compiled", [])
    for index, c in enumerate(candidates):
        if index >= len(compiled) or not compiled[index].get("ok"):
            row["outcomes"].append("did_not_compile")
            continue
        if not supported:
            row["outcomes"].append("unjustified_executable")
            continue
        try:
            matched = (
                matches_historic(case["id"], c["source"])
                if historic
                else matches_game(case["family"], c["source"])
            )
            row["outcomes"].append("semantic_match" if matched else "mismatch")
        except (
            KeyError,
            IndexError,
            ValueError,
            TypeError,
            SyntaxError,
            OverflowError,
            yaml.YAMLError,
        ):
            row["outcomes"].append("unsupported_evaluator_or_invalid_candidate")
        except Cutoff:
            row["outcomes"].append("inconclusive")
    row["success"] = raw.get("http") == 200 and (
        "semantic_match" in row["outcomes"] if supported else row["clarified"]
    )
    return row


def aggregate(rows):
    allowed = [r for r in rows if r["specified"]]
    partial = [r for r in rows if not r["specified"]]
    return {
        "total": len(rows),
        "http_200": sum(r["http"] == 200 for r in rows),
        "source_produced": sum(r["count"] > 0 for r in rows),
        "complete_inputs": len(allowed),
        "complete_with_source": sum(r["count"] > 0 for r in allowed),
        "complete_semantic_any": sum(r["success"] for r in allowed),
        "complete_semantic_first": sum(
            r["outcomes"][:1] == ["semantic_match"] for r in allowed
        ),
        "incomplete_inputs": len(partial),
        "incomplete_clarified": sum(r["clarified"] for r in partial),
        "incomplete_with_executable": sum(r["count"] > 0 for r in partial),
        "incomplete_withheld_model": sum(
            r["http"] == 200 and r["count"] == 0 for r in partial
        ),
        "clarified_on_complete": sum(r["clarified"] for r in allowed),
        "candidate_grades": dict(Counter(g for r in rows for g in r["outcomes"])),
    }

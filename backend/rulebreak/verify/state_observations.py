"""Descriptive edition evidence from the edges visited by the contract checker."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from rulebreak.dsl.expressions import Expr, Scalar
from rulebreak.dsl.schema import ContributionEffect, RewardEffect
from rulebreak.engine import Engine, State, Step

from .board_types import BoardMove, Choice, World, precise
from .semantic_reference import EditionCheck
from .semantic_types import StateObservation

# Both selectors share the same wire limit. Retain the first BFS representative
# of a field at each action / failed clause, without storing full engine states.
REPORT_LIMIT = 32
SITE_LIMIT = 256
Key = tuple[str, str, str, str | int]
Owner = tuple[str, str]


@dataclass(slots=True)
class Entry:
    output: StateObservation
    node: int
    choice: Choice | None
    guard_field: bool
    first_divergence: bool
    read_edge: tuple[int, Choice] | None = None


class Reads(dict[str, Scalar]):
    def __init__(self, values: dict[str, Scalar]):
        super().__init__(values)
        self.names: set[str] = set()

    def __getitem__(self, name: str) -> Scalar:
        self.names.add(name)
        return super().__getitem__(name)


def view(engine: Engine, state: State, actor: str) -> dict[str, Scalar]:
    snap = engine.snapshot(state, actor)
    return {
        **snap["state"],
        **snap["contribution"],
        "reward": snap["reward"],
        "active_player": actor,
    }


def reads(expr: Expr, values: dict[str, Scalar]) -> set[str]:
    traced = Reads(values)
    expr.evaluate(traced)
    return traced.names


@dataclass
class Reader:
    engine: Engine
    actions: dict[str, int] = field(init=False)

    def __post_init__(self) -> None:
        self.actions = {a.id: i for i, a in enumerate(self.engine.model.actions)}

    def guard(self, step: Step) -> tuple[str | int, set[str]]:
        site = self.engine.rejection_site(step)
        if step.reason != "GUARD_FALSE":
            return site, set()
        expr = self.engine.compiled.expressions[
            ("actions", self.actions[step.move.action], "guard")
        ]
        clause = expr.children[site] if isinstance(site, int) else expr
        params = dict(step.move.params)
        return site, reads(
            clause, view(self.engine, step.before, step.move.actor) | params
        ) - params.keys()

    def score(self, step: Step) -> dict[str, set[str]]:
        result: dict[str, set[str]] = {}
        if not step.allowed:
            return result
        i = self.actions[step.move.action]
        params = dict(step.move.params)
        values = view(self.engine, step.before, step.move.actor) | params
        for j, e in enumerate(self.engine.model.actions[i].effects):
            if isinstance(e, RewardEffect):
                kind, key = "reward", "add_reward"
            elif isinstance(e, ContributionEffect):
                kind, key = "contribution." + e.add_contribution, "value"
            else:
                continue
            path = ("actions", i, "effects", j)
            exprs = self.engine.compiled.expressions
            used = reads(exprs[(*path, "if")], values)
            if step.effects[j].fired:
                used.update(reads(exprs[(*path, key)], values))
            for name in used - params.keys():
                result.setdefault(name, set()).add(kind)
        return result

    def finish(self, state: State) -> dict[tuple[str, str], set[str]]:
        eng = self.engine
        output: dict[tuple[str, str], set[str]] = {}
        values = {a: view(eng, state, a) for a in eng.actors}
        for a, env in values.items():
            for name in reads(eng.compiled.expressions[("terminal",)], env):
                output.setdefault((a, name), set()).add("terminal")
        for i in range(len(eng.model.outcomes)):
            expr = eng.compiled.expressions[("outcomes", i, "when")]
            matched = False
            for a, env in values.items():
                trace = Reads(env)
                matched |= bool(expr.evaluate(trace))
                for name in trace.names:
                    output.setdefault((a, name), set()).add("outcome")
            if matched:
                break
        return output


class StateObserver:
    def __init__(self, edition: EditionCheck, mode: Literal["all", "focused"]):
        self.e = edition
        self.focused = mode == "focused"
        self.cr, self.rr = Reader(edition.c), Reader(edition.r)
        self.fields = {
            r: c
            for r, c in edition.fields.items()
            if not edition.mandated("state." + r)
            and "state." + r not in edition.allowed
            and edition.c.model.state[c].scope == edition.r.model.state[r].scope
            and edition.c.model.state[c].type == edition.r.model.state[r].type
        }
        self.shared = set(edition.r.shared_names)
        self.ledger_names = {
            "contribution." + c: "contribution." + r for r, c in edition.ledger.items()
        }
        self.limits: set[str] = set()
        self.entries: dict[Key, Entry] = {}
        self.origins: dict[int, dict[Owner, Key]] = {}
        self.seen_difference: set[int] = set()
        if not self.focused:
            self.inspect(0, None, None, None)

    def inspect_prefix(
        self,
        worlds: list[World],
        parents: list[tuple[int, Choice] | None],
        completed: int,
        snapshot_cells: int,
        remaining_cells: int,
        check_time: Callable[[], None],
    ) -> None:
        """Recreate only completed edition steps, after retaining contract evidence."""
        # BFS expands the same choices in order at every edition node. Nodes at
        # the depth horizon are last and have no attempts. The queue, its parent
        # edges and one prefix length therefore identify every completed choice,
        # including a partial last row. No successors are enqueued here.
        choices = self.e.choices
        next_child = 1
        for index in range(completed):
            check_time()
            node, slot = divmod(index, len(choices))
            choice = choices[slot]
            candidate, reference, _ = worlds[node]
            assert reference is not None and choice.reference is not None
            cs = self.e.c.step(candidate, choice.candidate)
            rs = self.e.r.step(reference, choice.reference)
            if not (cs.allowed or rs.allowed):
                continue
            remaining_cells -= (
                snapshot_cells + 8 * (len(cs.effects) + len(rs.effects)) + 8
            )
            if remaining_cells < 0:
                self.limits.add("retention_limit")
                break
            child = None
            if next_child < len(parents) and parents[next_child] == (node, choice):
                child = next_child
                next_child += 1
            check_time()
            self.inspect(node, choice, cs, rs, child)

    def inspect(
        self,
        node: int,
        choice: Choice | None,
        cs: Step | None,
        rs: Step | None,
        new_node: int | None = None,
    ) -> None:
        if not self.fields or (cs and rs and not (cs.allowed or rs.allowed)):
            return
        e = self.e
        split = bool(cs and rs and cs.allowed != rs.allowed)
        if split and "permission" in e.allowed:
            return
        origins = self.origins.get(node, {})
        following = origins.copy() if origins else {}
        if origins and cs and rs and choice:
            for reader, step, candidate in ((self.cr, cs, True), (self.rr, rs, False)):
                used = reader.score(step)
                for (owner, rf), source in origins.items():
                    who = e.r_actor[step.move.actor] if candidate else step.move.actor
                    if owner == who or rf in self.shared:
                        kinds = used.get(self.fields[rf] if candidate else rf, set())
                        if candidate:
                            kinds = {
                                self.ledger_names.get(kind, kind) for kind in kinds
                            }
                        self.mark(source, kinds, node, choice)

        guard: set[str] = set()
        site: str | int = "effect"
        if self.focused and cs and rs and split:
            site, guard = self.rr.guard(rs) if cs.allowed else self.cr.guard(cs)
            if not cs.allowed:
                guard = {r for r, c in e.fields.items() if c in guard}
        action = cs.move.action if cs else ""
        divergent = False
        checked_shared: set[str] = set()
        # Visit the mover first so shared fields use the mover's perspective.
        mover = rs.move.actor if rs else next(iter(e.actors))
        for ar in (mover, *(a for a in e.actors if a != mover)):
            ac = e.actors[ar]
            cv = e.c.snapshot(cs.after if cs else e.c.initial, ac)["state"]
            rv = e.r.snapshot(rs.after if rs else e.r.initial, ar)["state"]
            cb = e.c.snapshot(cs.before, ac)["state"] if cs else cv
            rb = e.r.snapshot(rs.before, ar)["state"] if rs else rv
            for rf, cf in self.fields.items():
                shared = rf in self.shared
                if shared and rf in checked_shared:
                    continue
                if shared:
                    checked_shared.add(rf)
                owner = "" if shared else ar
                field_owner = (owner, rf)
                same = precise(cv[cf]) == precise(rv[rf])
                moved = precise(cb[cf]) != precise(cv[cf]) or precise(
                    rb[rf]
                ) != precise(rv[rf])
                if same or moved:
                    following.pop(field_owner, None)
                if same:
                    continue
                if moved:
                    divergent = True
                if self.focused and (not moved or precise(cb[cf]) != precise(rb[rf])):
                    continue
                key = (owner, rf, action, site) if self.focused else (owner, rf, "", "")
                if key in self.entries:
                    continue
                if len(self.entries) >= SITE_LIMIT:
                    self.limits.add("site_limit")
                    continue
                context = {
                    n: rb[n]
                    for n in sorted(guard & e.fields.keys())
                    if n != rf
                    and "state." + n not in e.allowed
                    and ar == mover
                    and precise(rb[n])
                    == precise(cb[e.fields[n]])
                    == precise(rv[n])
                    == precise(cv[e.fields[n]])
                }
                out = StateObservation(
                    actor=ac,
                    reference_actor=ar,
                    field=rf,
                    candidate_field=cf,
                    moves=[],
                    reference_moves=[],
                    candidate_before=cb[cf],
                    reference_before=rb[rf],
                    candidate_after=cv[cf],
                    reference_after=rv[rf],
                    candidate_allowed=cs.allowed if cs else None,
                    reference_allowed=rs.allowed if rs else None,
                    basis="permission" if split else ("effect" if cs else "initial"),
                    context=context,
                )
                self.entries[key] = Entry(
                    out, node, choice, rf in guard, node not in self.seen_difference
                )
                following[field_owner] = key
        if new_node is not None:
            if self.focused and (divergent or node in self.seen_difference):
                self.seen_difference.add(new_node)
            if self.focused and following:
                self.origins[new_node] = following
        if self.focused and following and cs and rs and choice:
            for reader, step, candidate in ((self.cr, cs, True), (self.rr, rs, False)):
                for (a, name), kinds in reader.finish(step.after).items():
                    for (owner, rf), source in following.items():
                        if (self.fields[rf] if candidate else rf) == name and (
                            rf in self.shared
                            or a == (e.actors[owner] if candidate else owner)
                        ):
                            self.mark(source, kinds, node, choice)

    def mark(self, source: Key, kinds: set[str], node: int, choice: Choice) -> None:
        if not kinds:
            return
        entry = self.entries[source]
        edge = (node, choice)
        if entry.read_edge is None or entry.read_edge == edge:
            entry.read_edge = edge
            entry.output.read_by = sorted(set(entry.output.read_by) | kinds)

    def outputs(self, path: Callable[[int], list[Choice]]) -> list[StateObservation]:
        ranked = list(self.entries.items())
        if self.focused:
            ranked.sort(
                key=lambda pair: (
                    not pair[1].guard_field,
                    not bool(pair[1].output.read_by),
                    not pair[1].first_divergence,
                )
            )
        result: list[StateObservation] = []
        seen: set[tuple[object, ...]] = set()
        for (owner, rf, action, site), entry in ranked:
            if self.focused:
                signature = (
                    (owner, rf, action, site)
                    if entry.guard_field
                    else (owner, rf, entry.output.basis)
                )
                if signature in seen:
                    continue
                seen.add(signature)
            if len(result) == REPORT_LIMIT:
                self.limits.add("report_limit")
                break
            out = entry.output
            history = path(entry.node) + ([entry.choice] if entry.choice else [])
            out.moves = [BoardMove.of(c.candidate) for c in history]
            out.reference_moves = [
                BoardMove.of(c.reference) for c in history if c.reference
            ]
            if entry.read_edge:
                node, choice = entry.read_edge
                route = path(node) + [choice]
                out.read_moves = [BoardMove.of(c.candidate) for c in route]
                out.reference_read_moves = [
                    BoardMove.of(c.reference) for c in route if c.reference
                ]
            result.append(out)
        return result

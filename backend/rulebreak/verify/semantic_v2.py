"""Budgeted model checking over exact game states and independent temporal monitors."""

from __future__ import annotations

import json
from collections import deque
from collections.abc import Callable, Iterable, Sequence
from itertools import islice
from time import monotonic
from typing import cast

from rulebreak.blame.invariant import state_sources
from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.invariant_domains import alternative_domains, still_possible
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, State, Step

from .board_types import (
    BoardMove,
    Choice,
    Kind,
    Location,
    World,
    location,
    move_key,
    rule_locations,
)
from .edition_attribution import EditionAttribution
from .semantic_causes import diagnostic_reads, direct_causes, observation_values
from .semantic_checks import Bound, Checks, env, fact
from .semantic_graph import Edges, certificate, shortest_lasso, sinks
from .semantic_reference import EditionCheck
from .semantic_types import (
    ActorView,
    SearchExtent,
    SemanticBounds,
    SemanticProperty,
    SemanticRequest,
    SemanticResult,
    SemanticWitness,
    StateObservation,
    Status,
    TraceFrame,
)
from .state_observations import StateObserver
from .witness_timing import first_violation

__all__ = [
    "SemanticBounds",
    "SemanticProperty",
    "SemanticRequest",
    "SemanticResult",
    "SemanticWitness",
    "replay_semantic_witness",
    "semantic_trace",
    "semantic_trace_findings",
    "verify_semantic",
]


# Bound retained proof material independently of visits to lightweight search states.
# A cell is one scalar in a per-actor snapshot, counted once per wire occurrence.
MAX_EVIDENCE_CELLS = 200_000
MAX_FINDINGS = 256


def actor_views(c: Engine, state: State) -> dict[str, ActorView]:
    """Snapshot every actor at the same engine instant."""
    return {
        a: ActorView(
            **c.snapshot(state, a),
            terminal=c.terminal(state, a),
            outcome=c.outcome(state, a),
        )
        for a in c.actors
    }


def _frames(c: Engine, steps: tuple[Step, ...]) -> list[TraceFrame]:
    frames = []
    before = actor_views(c, c.initial)
    for s in steps:
        after = actor_views(c, s.after)
        frames.append(
            TraceFrame(allowed=s.allowed, reason=s.reason, before=before, after=after)
        )
        before = after
    return frames


def _places(
    c: Engine,
    b: Bound,
    w: SemanticWitness,
    steps: tuple[Step, ...],
    *,
    legacy: bool = False,
) -> list[Location]:
    p = b.spec
    pos: list[Location] = []
    if b.path and b.path[0] == "properties":
        pos.append(Location(side="intent", path=list(b.path)))
    elif b.path:
        pos.append(location(c.compiled, "candidate", b.path))
    step = steps[-1] if steps else None
    paths: list[Path] = []
    if p.kind in {"permission", "terminal"}:
        pos.extend(rule_locations(c, "candidate", step, p.kind, None))
        if not legacy and step and p.kind == "permission" and step.guard is not None:
            index = next(
                i for i, a in enumerate(c.model.actions) if a.id == step.move.action
            )
            expr = c.compiled.expressions[("actions", index, "guard")]
            values = env(c, step.before, step.move.actor) | dict(step.move.params)
            names_read = diagnostic_reads(expr, values) - dict(step.move.params).keys()
            paths.extend(state_sources(c, step.move.actor, names_read, steps[:-1]))
    elif p.kind in {"deadlock", "closed_cycle", "reachability"}:
        pos.append(location(c.compiled, "candidate", ("terminal",)))
        if p.kind == "deadlock":
            state = step.after if step else c.initial
            for m in c.moves:
                pos.extend(
                    rule_locations(c, "candidate", c.step(state, m), "permission", None)
                )
        elif p.kind == "closed_cycle":
            for s in steps[w.loop_start or 0 :]:
                pos.extend(rule_locations(c, "candidate", s, "transition", None))
    elif p.kind == "action_limit":
        for s in steps:
            if s.move.action == p.action and s.move.actor == w.actor:
                pos.extend(rule_locations(c, "candidate", s, "permission", None))
    else:
        if p.fields:
            for a in c.actors:
                paths.extend(state_sources(c, a, set(p.fields), steps, legacy=legacy))
        else:
            names = set(c.model.state) | set(c.contribution_names) | {"reward"}
            pre = {x if x in names else x.removeprefix("pre_") for x in b.when.refs}
            post = set()
            reads = b.expect.refs
            if not legacy and p.kind in {"transition", "invariant", "response"}:
                values = observation_values(c, w.actor, steps, p.kind)
                try:
                    reads = diagnostic_reads(b.expect, values)
                except ValueError:
                    reads = frozenset()
            for x in reads:
                if x not in names and x.startswith("pre_"):
                    pre.add(x[4:])
                else:
                    post.add(x if x in names else x.removeprefix("post_"))
            paths.extend(state_sources(c, w.actor, post, steps, legacy=legacy))
            paths.extend(
                state_sources(
                    c,
                    w.actor,
                    pre,
                    steps[:-1] if p.kind == "transition" else steps,
                    legacy=legacy,
                )
            )
        if step and p.kind in {
            "transition",
            "response",
            "resource_growth",
            "resource_conservation",
        }:
            index = next(
                i for i, a in enumerate(c.model.actions) if a.id == step.move.action
            )
            paths.append(("actions", index, "id"))
    pos.extend(location(c.compiled, "candidate", path) for path in paths)
    unique = {}
    for loc in pos:
        # Optional guard/effect keys can be omitted from YAML. Point at the parent clause.
        if loc.side == "candidate" and not loc.line:
            anchor = tuple(loc.path)
            while anchor and anchor not in c.compiled.spans:
                anchor = anchor[:-1]
            if anchor or legacy:
                loc = location(c.compiled, "candidate", anchor)
        unique[loc.side, tuple(loc.path)] = loc
    return list(unique.values())


class _Machine:
    def __init__(
        self, candidate: Compiled, request: SemanticRequest, reference: Compiled | None
    ):
        if (request.mode == "reference") != (reference is not None):
            raise ValueError("Supply a reference model only in reference mode.")
        self.c = Engine(candidate, reuse_step_inputs=True)
        self.checks = Checks(self.c, request)
        self.edition = (
            EditionCheck(self.c, Engine(reference, reuse_step_inputs=True), request)
            if reference
            else None
        )
        self.steps: tuple[Step, Step] | None = None
        self.keep_steps = request.state_observation_mode != "off"
        self.attribution: EditionAttribution | None = None
        self.like_named = not any(
            k != v
            for mapping in (
                request.alignment.actions,
                request.alignment.fields,
                request.alignment.actors,
            )
            for k, v in mapping.items()
        )
        self.choices = self.edition.choices if self.edition else self.checks.choices
        self.coverage = self.edition.coverage if self.edition else self.checks.coverage
        self.permission_return = False
        self.unaligned = False
        self.remaining_evidence = MAX_EVIDENCE_CELLS
        self.count_execution = False
        engines = (self.c, self.edition.r) if self.edition else (self.c,)
        self.snapshot_cells = sum(
            len(e.actors)
            * (
                len(e.model.state)
                + len(e.contribution_names)
                + 2
                + int(bool(e.model.outcomes))
            )
            for e in engines
        )

    def initial(self) -> tuple[World, list[SemanticWitness]]:
        if self.edition:
            world: World = (self.c.initial, self.edition.r.initial, ())
            return world, self.edition.compare(world, None, None)
        memory = list(self.checks.initial_slots)
        observations = self.checks.state(self.c.initial, memory, None)
        return (self.c.initial, None, tuple(memory)), observations

    def step(
        self, world: World, ch: Choice
    ) -> tuple[World | None, list[SemanticWitness]]:
        cs = self.c.step(world[0], ch.candidate)
        if cs.reason == "EVALUATION_ERROR":
            raise ValueError("Candidate transition evaluation failed: " + cs.detail)
        if self.edition:
            assert world[1] is not None and ch.reference is not None
            rs = self.edition.r.step(world[1], ch.reference)
            if rs.reason == "EVALUATION_ERROR":
                raise ValueError("Reference transition evaluation failed: " + rs.detail)
            if self.keep_steps:
                self.steps = cs, rs
            self.coverage["permissions"] += 1
            if cs.allowed != rs.allowed:
                diff = self.edition.difference(
                    "permission",
                    None,
                    None,
                    cs.move.actor,
                    rs.allowed,
                    cs.allowed,
                    cs,
                    rs,
                )
                if diff and self.edition.record_downstream(
                    diff, world[0], world[1], cs, rs
                ):
                    diff = None
                admitted = cs if cs.allowed else rs
                initial = self.c.initial if cs.allowed else self.edition.r.initial
                self.permission_return = (
                    admitted.after == initial and admitted.before != initial
                )
                self.unaligned = True
                return None, [diff] if diff else []
            if not cs.allowed:
                return None, []
            after: World = (cs.after, rs.after, ())
            return after, self.edition.compare(after, cs, rs)
        slots = list(world[2])
        out = self.checks.edge(cs, slots)
        if not cs.allowed:
            return None, out
        out.extend(self.checks.state(cs.after, slots, cs.move))
        return (cs.after, None, tuple(slots)), out

    def attach(
        self,
        w: SemanticWitness,
        history: list[Choice],
        context: dict[str, int] | None = None,
    ) -> SemanticWitness:
        needed = (1 + 2 * len(history)) * self.snapshot_cells
        if self.count_execution:
            for engine, moves_on_side in (
                (self.c, (ch.candidate for ch in history)),
                (
                    self.edition.r if self.edition else None,
                    (ch.reference for ch in history),
                ),
            ):
                if engine is None:
                    continue
                costs = {
                    action.id: 8 * len(action.effects)
                    + 3 * len(action.target_bindings or {})
                    + 4
                    for action in engine.model.actions
                }
                needed += sum(
                    costs.get(m.action, 4) for m in moves_on_side if m is not None
                )
        if needed > self.remaining_evidence:
            raise _Cutoff("evidence_size_limit")
        self.remaining_evidence -= needed
        moves = [ch.candidate for ch in history]
        steps = self.c.replay(moves).steps
        w.initial = actor_views(self.c, self.c.initial)
        w.moves = [BoardMove.of(m) for m in moves]
        w.trace = _frames(self.c, steps)
        ref_steps: tuple[Step, ...] = ()
        if self.edition:
            ref = [ch.reference for ch in history if ch.reference is not None]
            w.reference_initial = actor_views(self.edition.r, self.edition.r.initial)
            w.reference_moves = [BoardMove.of(m) for m in ref]
            ref_steps = self.edition.r.replay(ref).steps
            w.reference_trace = _frames(self.edition.r, ref_steps)
            if context is not None:
                context.update(self.edition.context(w, steps, ref_steps))
            _, _, name = w.property_id.partition(".")
            field = (
                self.edition.fields if w.kind == "state" else self.edition.ledger
            ).get(name)
            w.causes = direct_causes(self.c, w, steps, None, ref_steps, field)
            if not w.observed.get("edition_requirement"):
                w.certainty = "NEEDS_INTENT"
        elif w.kind != "contradiction":
            b = next(b for b in self.checks.checks if b.spec.id == w.property_id)
            w.condition = b.spec
            w.causes = direct_causes(self.c, w, steps, b, ())
            w.locations = _places(self.c, b, w, steps)
            if b.basis == "inferred":
                w.certainty = "POTENTIAL_RISK"
        w.first_violation_step = first_violation(
            w, self.checks, steps, self.edition, ref_steps
        )
        return w

    def attribute(self, w: SemanticWitness) -> SemanticWitness:
        # Only retained proofs enter this pass, after the search. Attribution
        # cannot displace a primary witness or consume its state/time budget.
        if self.edition and self.like_named:
            if self.attribution is None:
                self.attribution = EditionAttribution(self.c, self.edition.r)
            groups = self.attribution.explain(w)
            if groups:
                w.counterfactual_causes = groups
                w.causes = list(
                    {tuple(p.path): p for group in groups for p in group}.values()
                )
        if self.edition:
            related = w.locations + w.causes
            # Keep explicit source nodes. In particular, absent optional effect
            # conditions add no location when their value clause is present.
            explicit = [loc for loc in related if loc.line is not None]
            for side in ("candidate", "reference"):
                if not any(loc.side == side for loc in explicit):
                    implicit = next((loc for loc in related if loc.side == side), None)
                    if implicit:
                        explicit.append(implicit)
            w.locations = list({(p.side, tuple(p.path)): p for p in explicit}.values())
        return w


def _path(parents: list[tuple[int, Choice] | None], node: int) -> list[Choice]:
    reverse = []
    while (entry := parents[node]) is not None:
        node, choice = entry
        reverse.append(choice)
    return reverse[::-1]


class _Cutoff(Exception):
    pass


def _independent_entries(
    machine: _Machine,
    bound: Bound,
    worlds: list[World],
    edges: Edges,
    invalid: set[int],
    max_depth: int,
    first: SemanticWitness,
    check_time: Callable[[], None],
) -> Iterable[SemanticWitness]:
    """Find shortest entries by writer without crossing any earlier violation of this duty."""
    if 0 in invalid:
        return
    parents: dict[int, tuple[int, Choice] | None] = {0: None}
    pending = deque([(0, 0)])
    # Preserve the detector's historical entry-by-writer grouping separately
    # from the explanation shown for that entry.
    initial_steps = machine.c.replay(
        Move(m.actor, m.action, tuple(m.params.items())) for m in first.moves
    ).steps
    writers = {
        tuple(
            tuple(site.path)
            for site in direct_causes(
                machine.c, first, initial_steps, bound, (), legacy=True
            )
        )
    }
    while pending:
        node, depth = pending.popleft()
        if depth >= max_depth:
            raise _Cutoff("independent_witness_depth_limit")
        for dest, choice in edges[node]:
            check_time()
            if dest not in invalid:
                if dest not in parents:
                    parents[dest] = (node, choice)
                    pending.append((dest, depth + 1))
                continue
            history = [choice]
            cursor = node
            while (entry := parents[cursor]) is not None:
                cursor, previous = entry
                history.append(previous)
            history.reverse()
            steps = machine.c.replay(ch.candidate for ch in history).steps
            for actor in bound.players:
                view = env(machine.c, worlds[dest][0], actor)
                if not bound.when.evaluate(view) or bound.expect.evaluate(view):
                    continue
                observed = {k: view[k] for k in bound.expect.refs | bound.when.refs}
                witness = fact(bound, actor, True, False, observed)
                causes = direct_causes(
                    machine.c, witness, steps, bound, (), legacy=True
                )
                key = tuple(tuple(site.path) for site in causes)
                if key not in writers:
                    writers.add(key)
                    yield machine.attach(witness, history)


def verify_semantic(
    candidate: Compiled,
    request: SemanticRequest,
    *,
    reference: Compiled | None = None,
    cancelled: Callable[[], bool] | None = None,
    independent_invariant_causes: bool = False,
    count_execution: bool = False,
) -> SemanticResult:
    """Enumerate full game/monitor states and return replayable counterexamples and coverage."""
    bounds = request.bounds
    deadline = monotonic() + bounds.seconds
    nstates = attempts = 0
    coverage: dict[str, int] = {}
    found: dict[str, SemanticWitness] = {}
    dependent: dict[str, list[str]] = {}
    reference_context: dict[str, dict[str, int]] = {}

    # Keep only a lightweight BFS endpoint for each supplemental proof. Attach it
    # after primary findings, so optional frames never displace another obligation.
    alternatives: dict[str, tuple[SemanticWitness, int, Choice]] = {}

    def check_time() -> None:
        if cancelled and cancelled():
            raise _Cutoff("cancelled")
        if monotonic() >= deadline:
            raise _Cutoff("timeout")

    def finish(
        status: Status, reason: str, extent: SearchExtent = "partial"
    ) -> SemanticResult:
        for key, (w, node, choice) in alternatives.items():
            try:
                check_time()
                history = _path(parents, node) + [choice]
                # The independent-writers option can already have kept this path.
                if broad and any(
                    prior.property_id == w.property_id
                    and prior.actor == w.actor
                    and len(prior.moves) == len(history)
                    and all(
                        m == BoardMove.of(ch.candidate)
                        for m, ch in zip(prior.moves, history)
                    )
                    for prior in found.values()
                ):
                    continue
                if len(found) >= MAX_FINDINGS:
                    raise _Cutoff("evidence_limit")
                context: dict[str, int] = {}
                found[key + ":alternative"] = machine.attach(w, history, context)
                if context:
                    reference_context[key + ":alternative"] = context
            except _Cutoff as stop:
                reason, extent = str(stop), "partial"
                break
        ordering = {"CONFIRMED": 0, "NEEDS_INTENT": 1, "POTENTIAL_RISK": 2}
        keys = sorted(
            found, key=lambda k: (ordering[found[k].certainty], len(found[k].moves))
        )
        ordered = [machine.attribute(found[k]) for k in keys]
        if ordered:
            status = ordered[0].certainty
        additional: list[StateObservation] = []
        if (
            inputs_bound
            and machine.edition
            and request.state_observation_mode != "off"
            and nstates
        ):
            observer: StateObserver | None = None
            try:
                check_time()
                observer = StateObserver(
                    machine.edition, request.state_observation_mode
                )
                for edge in observed_edges:
                    check_time()
                    observer.inspect(*edge)
                check_time()
            except _Cutoff as stop:
                observation_limits.add(str(stop))
            except ValueError:
                # An unmatched branch's post-state can have an undefined finish
                # expression. Its optional inspection cannot invalidate primary evidence.
                observation_limits.add("evaluation_error")
            if observer:
                additional = observer.outputs(lambda n: _path(parents, n))
                observation_limits.update(observer.limits)
        return SemanticResult(
            mode=request.mode,
            state_observations=additional,
            state_observation_limits=sorted(observation_limits),
            status=status,
            search_extent=extent,
            reason=reason,
            bounds=bounds,
            candidate_hash=candidate.digest,
            reference_hash=reference.digest if reference else None,
            states=nstates,
            transitions=attempts,
            coverage=coverage,
            witness=ordered[0] if ordered else None,
            findings=ordered,
            dependent_observations={
                label: fields
                for label, fields in dependent.items()
                if all(f in found for f in fields)
            },
            reference_context=[reference_context.get(k, {}) for k in keys]
            if reference_context
            else [],
        )

    # Buffer already executed, admitted edges. Field selection runs after all
    # contract proofs, with only the original deadline's remaining time.
    observed_edges: list[tuple[int, Choice, Step, Step, int | None]] = []
    diagnostic_cells = MAX_EVIDENCE_CELLS
    observation_limits: set[str] = set()
    inputs_bound = False
    try:
        check_time()
        machine = _Machine(candidate, request, reference)
        machine.count_execution = count_execution
        inputs_bound = True
        coverage = machine.coverage
        if machine.edition:
            dependent = machine.edition.related
        start, initial = machine.initial()
        worlds = [start]
        depths = [0]
        ids = {start: 0}
        parents: list[tuple[int, Choice] | None] = [None]
        edges: Edges = [[]]
        broad = independent_invariant_causes or request.independent_invariant_causes
        invariants = [
            b
            for b in machine.checks.checks
            if b.spec.kind == "invariant" and not b.spec.criterion and broad
        ]
        invalid: dict[str, set[int]] = {b.spec.id: set() for b in invariants}
        for w in initial:
            if w.property_id in invalid:
                invalid[w.property_id].add(0)
        domains = {
            b.spec.id: projection
            for b in machine.checks.checks
            if b.spec.kind == "invariant"
            and b.basis != "inferred"
            and (projection := alternative_domains(b.expect))
        }
        first_returns: set[str] = set()
        keep_graph = bool(machine.checks.graph or invariants)
        cursor = 0
        nstates = 1
        horizon = False
        pending_dead_end = False

        def save(
            obs: Iterable[SemanticWitness], node: int, extra: Choice | None = None
        ) -> None:
            for w in obs:
                key = w.property_id
                if machine.edition and w.kind == "permission" and extra is not None:
                    move = extra.candidate
                    key = f"{key}:{move.action}:{move.actor}:{w.actual}"
                if machine.edition and w.kind == "outcome":
                    key = f"{key}:{w.actor}"
                first = found.get(key)
                returning = (
                    machine.edition is not None
                    and w.kind == "permission"
                    and bool(w.observed.get("edition_requirement"))
                    and machine.permission_return
                )
                # The detailed shortest permission witness is already kept per action.
                # One additional return to the same initial state per actor/direction
                # suffices to demonstrate that the round trip is possible.
                return_key = f"return:{w.actor}:{w.actual}" if returning else ""
                if first is not None:
                    if extra is None or key in alternatives or w.actor != first.actor:
                        continue
                    # Either a forbidden return to the complete starting position,
                    # or a field now incompatible with every disjunct by itself.
                    if returning and return_key not in first_returns:
                        alternatives.setdefault(return_key, (w, node, extra))
                    elif any(
                        w.observed[name] not in allowed
                        for name, allowed in domains.get(key, {}).items()
                    ):
                        alternatives[key] = (w, node, extra)
                        del domains[key]
                    continue
                if returning:
                    first_returns.add(return_key)
                    alternatives.pop(return_key, None)
                if key in domains:
                    remaining = still_possible(
                        domains[key], w.observed, machine.c.model
                    )
                    if remaining:
                        domains[key] = remaining
                    else:
                        del domains[key]
                if len(found) >= MAX_FINDINGS:
                    raise _Cutoff("evidence_limit")
                check_time()
                steps = _path(parents, node)
                if extra:
                    steps.append(extra)
                context: dict[str, int] = {}
                found[key] = machine.attach(w, steps, context)
                if context:
                    reference_context[key] = context

        save(initial, 0)
        choices = machine.choices
        # Discovery order is BFS order. The world/depth arrays also serve as the queue.
        while cursor < nstates:
            check_time()
            if (
                coverage
                and not invariants
                and not machine.edition
                and not domains
                and all(key in found for key in coverage)
            ):
                return finish("CONFIRMED", "all_properties_have_counterexamples")
            node = cursor
            cursor += 1
            depth = depths[node]
            world = worlds[node]
            if depth == bounds.depth:
                horizon = True
                continue
            if node == 0 and machine.edition is None:
                choices = machine.checks.search_choices(check_time)
            legal = False
            for choice in choices:
                check_time()
                if attempts >= bounds.transitions:
                    raise _Cutoff("transition_limit")
                attempts += 1
                after, matches = machine.step(world, choice)
                save(matches, node, choice)
                dest = ids.get(after) if after is not None else None
                if machine.steps and "retention_limit" not in observation_limits:
                    cs, rs = machine.steps
                    if cs.allowed or rs.allowed:
                        cost = (
                            machine.snapshot_cells
                            + 8 * (len(cs.effects) + len(rs.effects))
                            + 8
                        )
                        if cost > diagnostic_cells:
                            observation_limits.add("retention_limit")
                        else:
                            diagnostic_cells -= cost
                            new_node = (
                                nstates if dest is None and after is not None else None
                            )
                            observed_edges.append((node, choice, cs, rs, new_node))
                if after is None:
                    continue
                legal = True
                if dest is None:
                    if nstates >= bounds.states:
                        raise _Cutoff("state_limit")
                    dest = nstates
                    ids[after] = dest
                    worlds.append(after)
                    depths.append(depth + 1)
                    parents.append((node, choice))
                    if keep_graph:
                        edges.append([])
                    nstates += 1
                for w in matches:
                    if w.property_id in invalid:
                        invalid[w.property_id].add(dest)
                if keep_graph:
                    edges[node].append((dest, choice))
            if not legal and any(
                world[2][i] >= 0 for i in machine.checks.response_slots
            ):
                pending_dead_end = True
            for b in machine.checks.graph:
                if b.spec.kind == "deadlock":
                    coverage[b.spec.id] += 1
                    if not legal and not all(
                        machine.c.terminal(world[0], a) for a in machine.c.actors
                    ):
                        w = fact(
                            b,
                            machine.c.actors[0],
                            "legal successor or terminal",
                            "no legal successor",
                            {"tested_choices": len(machine.choices)},
                        )
                        save([w], node)
        for b in invariants:
            key = b.spec.id
            if key not in found:
                continue
            for w in _independent_entries(
                machine,
                b,
                worlds,
                edges,
                invalid[key],
                bounds.depth,
                found[key],
                check_time,
            ):
                if len(found) >= MAX_FINDINGS:
                    raise _Cutoff("evidence_limit")
                found[f"{key}:{len(found)}"] = w
        check_time()
        if horizon:
            return finish("BOUNDED_NO_FINDING", "depth_limit")
        if machine.unaligned:
            return finish("INCONCLUSIVE", "unmatched_edition_branch")
        for b in machine.checks.graph:
            check_time()
            p = b.spec
            if p.kind == "reachability":
                for actor in b.players:
                    if (p.id, actor) not in machine.checks.targets:
                        w = fact(
                            b,
                            actor,
                            True,
                            False,
                            {"target": str(p.expect), "reachable_states": nstates},
                        )
                        w.certificate = certificate(
                            worlds, edges, range(nstates), check_time
                        )
                        save([w], 0)
                        break
            if p.kind == "closed_cycle":
                coverage[p.id] += nstates
                groups = [
                    group
                    for group in sinks(edges, check_time)
                    if edges[min(group)]
                    and not any(
                        all(
                            machine.c.terminal(worlds[k][0], a)
                            for a in machine.c.actors
                        )
                        for k in group
                    )
                ]
                if not groups:
                    continue
                route = shortest_lasso(edges, groups, depths, bounds.depth, check_time)
                if route is None:
                    horizon = True
                    continue
                start_id, cycle, group = route
                history = _path(parents, start_id)
                w = fact(
                    b,
                    machine.c.actors[0],
                    "progress exit",
                    "closed nonterminal component",
                    {"component_states": len(group)},
                )
                w.loop_start = len(history)
                w.certificate = certificate(worlds, edges, group, check_time)
                if len(found) >= MAX_FINDINGS:
                    raise _Cutoff("evidence_limit")
                found[p.id] = machine.attach(w, history + cycle)
        check_time()
        if horizon:
            return finish("BOUNDED_NO_FINDING", "witness_depth_limit")
        if pending_dead_end:
            return finish(
                "INCONCLUSIVE", "pending_without_legal_successor", "exhaustive"
            )
        if any(not count for count in coverage.values()):
            return finish("INCONCLUSIVE", "unexercised_property", "exhaustive")
        if request.mode == "rules" and not any(
            b.basis == "explicit" for b in machine.checks.checks
        ):
            return finish(
                "NEEDS_INTENT",
                "no_explicit_safety_or_progress_obligation",
                "exhaustive",
            )
        return finish("PROVEN", "reachable_state_space_exhausted", "exhaustive")
    except _Cutoff as e:
        return finish("INCONCLUSIVE", str(e))
    except ValueError as e:
        return finish(
            "INCONCLUSIVE",
            str(e),
            "evaluation_error" if inputs_bound else "invalid_input",
        )


def _trace_findings(
    machine: _Machine,
    moves: list[BoardMove],
    property_id: str | None = None,
    actor: str | None = None,
) -> list[SemanticWitness]:
    world, raw = machine.initial()
    path: list[Choice] = []
    by_key = {move_key(c.candidate): c for c in machine.choices}
    for i, m in enumerate(moves):
        choice = by_key.get(move_key(Move(m.actor, m.action, tuple(m.params.items()))))
        if choice is None:
            raise ValueError("Trace attempts an unmodeled move.")
        successor, raw = machine.step(world, choice)
        path.append(choice)
        if successor is None and i < len(moves) - 1:
            raise ValueError("Trace contains a rejected prefix.")
        if successor is not None:
            world = successor
    selected = [
        w
        for w in raw
        if (property_id is None or w.property_id == property_id)
        and (actor is None or w.actor == actor)
    ]
    if len(selected) > MAX_FINDINGS:
        raise ValueError("evidence_limit")
    try:
        return [machine.attribute(machine.attach(w, path)) for w in selected]
    except _Cutoff as e:
        raise ValueError(str(e)) from None


def semantic_trace_findings(
    candidate: Compiled,
    request: SemanticRequest,
    moves: Iterable[BoardMove],
    *,
    reference: Compiled | None = None,
    property_id: str | None = None,
    actor: str | None = None,
) -> list[SemanticWitness]:
    """Check last-step observations after a legal prefix, optionally on specific obligations."""
    path = list(islice(moves, request.bounds.depth + 1))
    if len(path) > request.bounds.depth:
        raise ValueError("Trace exceeds the specified depth.")
    return _trace_findings(
        _Machine(candidate, request, reference), path, property_id, actor
    )


def semantic_trace(
    candidate: Compiled,
    request: SemanticRequest,
    moves: Iterable[BoardMove],
    *,
    reference: Compiled | None = None,
) -> SemanticWitness | None:
    """Check the last observation after a legal prefix. Graph properties require exploration."""
    outcome = semantic_trace_findings(candidate, request, moves, reference=reference)
    return outcome[0] if outcome else None


def legacy_witnesses(
    candidate: Compiled,
    request: SemanticRequest,
    findings: Sequence[SemanticWitness],
    reference: Compiled | None = None,
) -> Iterable[SemanticWitness]:
    """Recreate the v1 evidence bytes on the same verified word and graph certificate."""
    if not findings:
        return
    c = Engine(candidate)
    checks = Checks(c, request)
    edition = EditionCheck(c, Engine(reference), request) if reference else None
    for w in findings:
        old = w.model_copy(
            update={"first_violation_step": None, "counterfactual_causes": []}
        )
        steps = c.replay(
            Move(m.actor, m.action, tuple(m.params.items())) for m in w.moves
        ).steps
        if edition:
            rs = edition.r.replay(
                Move(m.actor, m.action, tuple(m.params.items()))
                for m in w.reference_moves
            ).steps
            name = w.property_id.partition(".")[2]
            field = (edition.fields if w.kind == "state" else edition.ledger).get(name)
            old.causes = direct_causes(c, old, steps, None, rs, field, legacy=True)
            kind = cast(Kind, w.kind)
            old.locations = rule_locations(
                c, "candidate", steps[-1] if steps else None, kind, field, w.actor
            ) + rule_locations(
                edition.r,
                "reference",
                rs[-1] if rs else None,
                kind,
                name or None,
                edition.r_actor[w.actor],
            )
        elif w.kind != "contradiction":
            bound = next(b for b in checks.checks if b.spec.id == w.property_id)
            old.causes = direct_causes(c, old, steps, bound, (), legacy=True)
            old.locations = _places(c, bound, old, steps, legacy=True)
        yield old


def replay_semantic_witness(
    candidate: Compiled,
    request: SemanticRequest,
    witness: SemanticWitness,
    *,
    reference: Compiled | None = None,
) -> bool:
    """Verify evidence and snapshots; graph claims additionally require a fresh closure check."""
    if len(witness.moves) > request.bounds.depth:
        return False
    try:
        if witness.kind in {"deadlock", "closed_cycle", "reachability"}:
            matches = verify_semantic(candidate, request, reference=reference).findings
        else:
            matches = _trace_findings(
                _Machine(candidate, request, reference),
                witness.moves,
                witness.property_id,
                witness.actor,
            )
        submitted = json.dumps(witness.model_dump(), sort_keys=True)
        if any(
            json.dumps(w.model_dump(), sort_keys=True) == submitted for w in matches
        ):
            return True
        if witness.first_violation_step is not None or witness.counterfactual_causes:
            return False
        return any(
            json.dumps(w.model_dump(), sort_keys=True) == submitted
            for w in legacy_witnesses(candidate, request, matches, reference)
        )
    except ValueError:
        return False

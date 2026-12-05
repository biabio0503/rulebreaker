"""Budgeted model checking over exact game states and independent temporal monitors."""

from __future__ import annotations

import json
from collections import deque
from collections.abc import Callable, Iterable, Sequence
from itertools import islice
from time import monotonic
from typing import TYPE_CHECKING

from rulebreak.blame.invariant import state_sources
from rulebreak.dsl.compiler import Compiled
from rulebreak.dsl.invariant_domains import alternative_domains, still_possible
from rulebreak.dsl.source import Path
from rulebreak.engine import Engine, Move, State, Step

from .board_types import (
    BoardMove,
    Choice,
    Location,
    World,
    location,
    move_key,
    rule_locations,
)
from .coverage_monitor import fired_outputs
from .semantic_causes import (
    diagnostic_reads,
    direct_causes,
    observation_values,
    ranked_causes,
)
from .semantic_checks import Bound, Checks, env, fact
from .semantic_graph import Edges, certificate, shortest_lasso, sinks
from .semantic_types import (
    DEFAULT_STRATEGY,
    ActorView,
    SearchExtent,
    SemanticBounds,
    SemanticProperty,
    SemanticRequest,
    SemanticResult,
    SemanticWitness,
    Status,
    Strategy,
    SymmetrySummary,
    TraceFrame,
)
from .witness_timing import first_violation

if TYPE_CHECKING:
    from .liveness_capture import GraphCapture
    from .symmetry_observation import SymmetryChecks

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
    def __init__(self, candidate: Compiled, request: SemanticRequest):
        self.c = Engine(candidate, reuse_step_inputs=True)
        self.checks = Checks(self.c, request)
        self.choices = self.checks.choices
        self.coverage = self.checks.coverage
        self.remaining_evidence = MAX_EVIDENCE_CELLS
        self.count_execution = False
        self.snapshot_cells = len(self.c.actors) * (
            len(self.c.model.state)
            + len(self.c.contribution_names)
            + 2
            + int(bool(self.c.model.outcomes))
        )

    def initial(self) -> tuple[World, list[SemanticWitness]]:
        memory = list(self.checks.initial_slots)
        observations = self.checks.state(self.c.initial, memory, None)
        return (self.c.initial, tuple(memory)), observations

    def advance(
        self, world: World, cs: Step
    ) -> tuple[World | None, list[SemanticWitness]]:
        if cs.reason == "EVALUATION_ERROR":
            raise ValueError("Candidate transition evaluation failed: " + cs.detail)
        if not self.checks.checks:
            return ((cs.after, ()) if cs.allowed else None), []
        slots = list(world[1])
        outputs: frozenset[str] | set[str] = (
            fired_outputs(cs)
            if self.checks.observations is not None and cs.allowed
            else frozenset()
        )
        out = self.checks.edge(cs, slots, outputs)
        if not cs.allowed:
            return None, out
        out.extend(self.checks.state(cs.after, slots, cs.move, outputs))
        return (cs.after, tuple(slots)), out

    def evidence_cost(self, history: list[Choice]) -> int:
        needed = (1 + 2 * len(history)) * self.snapshot_cells
        if self.count_execution:
            costs = {
                action.id: 8 * len(action.effects)
                + 3 * len(action.target_bindings or {})
                + 4
                for action in self.c.model.actions
            }
            needed += sum(costs.get(ch.candidate.action, 4) for ch in history)
        return needed

    def attach(
        self,
        w: SemanticWitness,
        history: list[Choice],
        steps: tuple[Step, ...] | None = None,
    ) -> SemanticWitness:
        needed = self.evidence_cost(history)
        if needed > self.remaining_evidence:
            raise _Cutoff("evidence_size_limit")
        self.remaining_evidence -= needed
        moves = [ch.candidate for ch in history]
        if steps is None:
            steps = self.c.replay(moves).steps
        w.initial = actor_views(self.c, self.c.initial)
        w.moves = [BoardMove.of(m) for m in moves]
        w.trace = _frames(self.c, steps)
        if w.condition is not None and w.basis == "inferred":
            # The observation is stateless and was checked on this final edge.
            if w.first_violation_step is None:
                w.first_violation_step = len(steps)
            return w
        if w.kind != "contradiction":
            b = next(b for b in self.checks.checks if b.spec.id == w.property_id)
            w.condition = b.spec
            w.causes = ranked_causes(self.c, w, steps, b)
            w.locations = _places(self.c, b, w, steps)
            if b.basis == "inferred":
                w.certainty = "POTENTIAL_RISK"
        w.first_violation_step = first_violation(w, self.checks, steps)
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
) -> Iterable[tuple[SemanticWitness, list[Choice]]]:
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
                machine.c, first, initial_steps, bound, legacy=True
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
                causes = direct_causes(machine.c, witness, steps, bound, legacy=True)
                key = tuple(tuple(site.path) for site in causes)
                if key not in writers:
                    writers.add(key)
                    yield witness, history


def verify_semantic(
    candidate: Compiled,
    request: SemanticRequest,
    *,
    cancelled: Callable[[], bool] | None = None,
    independent_invariant_causes: bool = False,
    count_execution: bool = False,
    symmetry_strategy: Strategy = DEFAULT_STRATEGY,
    observe_transition: Callable[[Engine, Step, Callable[[], list[BoardMove]]], None]
    | None = None,
    graph_capture: GraphCapture | None = None,
) -> SemanticResult:
    """Enumerate full game/monitor states and return replayable counterexamples and coverage."""
    bounds = request.bounds
    deadline = monotonic() + bounds.seconds
    if request.symmetry_inference:
        from .symmetry_observation import SymmetryChecks

    nstates = attempts = 0
    coverage: dict[str, int] = {}
    found: dict[str, SemanticWitness] = {}

    # Keep only a lightweight BFS endpoint for each supplemental proof. Attach it
    # after primary findings, so optional frames never displace another obligation.
    alternatives: dict[str, tuple[SemanticWitness, int, Choice]] = {}
    risk_costs: dict[str, int] = {}
    omitted_risks: set[str] = set()
    risk_cutoff = ""
    symmetry: SymmetryChecks | None = None
    online = False
    worlds: list[World] = []

    def charge_step(state: State, move: Move) -> Step:
        nonlocal attempts
        check_time()
        if attempts >= bounds.transitions:
            raise _Cutoff("transition_limit")
        attempts += 1
        return machine.c.step(state, move)

    def retain(key: str, witness: SemanticWitness, history: list[Choice]) -> None:
        nonlocal risk_cutoff
        # Completed risk evidence survives a later clock cutoff. Reclaim its storage
        # only when an actual explicit counterexample would otherwise be displaced.
        needed = machine.evidence_cost(history)
        risk = witness.basis == "inferred"
        stop = "evidence_limit" if len(found) >= MAX_FINDINGS else "evidence_size_limit"
        if len(found) >= MAX_FINDINGS or needed > machine.remaining_evidence:
            if risk:
                risk_cutoff = stop
                omitted_risks.add(key)
                return
            if (
                not risk_costs
                or needed > machine.remaining_evidence + sum(risk_costs.values())
                or len(found) - len(risk_costs) >= MAX_FINDINGS
            ):
                raise _Cutoff(stop)
            while len(found) >= MAX_FINDINGS or needed > machine.remaining_evidence:
                old_key, cells = risk_costs.popitem()
                machine.remaining_evidence += cells
                del found[old_key]
                omitted_risks.add(old_key)
            risk_cutoff = stop
        found[key] = machine.attach(witness, history)
        if risk:
            risk_costs[key] = needed

    def collect(step: Step, node: int) -> None:
        assert symmetry is not None
        probe = symmetry.actions.get(step.move.action)
        if (
            probe is None
            or probe.hypothesis.spec.id in found
            or probe.hypothesis.spec.id in omitted_risks
        ):
            return
        w = symmetry.observe(step, charge_step)
        if w is not None:
            check_time()
            retain(w.property_id, w, _path(parents, node) + [Choice(step.move)])
            if w.property_id in omitted_risks:
                raise _Cutoff(risk_cutoff)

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
                retain(key + ":alternative", w, history)
            except _Cutoff as stop:
                reason, extent = str(stop), "partial"
                break
        if risk_cutoff and (
            extent == "exhaustive" or reason == "all_properties_have_counterexamples"
        ):
            reason, extent = risk_cutoff, "partial"
            if not found:
                status = "INCONCLUSIVE"
        ordering = {"CONFIRMED": 0, "NEEDS_INTENT": 1, "POTENTIAL_RISK": 2}
        primary_status = status
        if request.symmetry_inference and request.mode == "intent" and found:
            primary_status = min(
                found.values(), key=lambda w: ordering[w.certainty]
            ).certainty
        summary = None
        if request.symmetry_inference:
            nonlocal symmetry
            complete = extent == "exhaustive"
            detail = reason
            try:
                if (
                    not inputs_bound
                    or not worlds
                    or extent in {"invalid_input", "evaluation_error"}
                ):
                    raise _Cutoff(reason)
                if symmetry is None:
                    check_time()
                    symmetry = SymmetryChecks(
                        machine.c, symmetry_strategy, set(coverage) | set(found)
                    )
                if not online and symmetry.actions:
                    symmetry.scan(
                        worlds,
                        depths,
                        bounds.depth,
                        found,
                        check_time,
                        charge_step,
                        collect,
                    )
                if not symmetry.actions:
                    complete, detail = True, "no_structural_candidates"
                elif symmetry.all_found(found):
                    complete, detail = True, "all_candidates_witnessed"
            except _Cutoff as stop:
                complete, detail = False, str(stop)
            summary = SymmetrySummary(
                candidates=[p.hypothesis.spec for p in symmetry.actions.values()]
                if symmetry
                else [],
                observations=symmetry.coverage if symmetry else {},
                complete=complete,
                reason=detail,
            )
        keys = sorted(
            found, key=lambda k: (ordering[found[k].certainty], len(found[k].moves))
        )
        ordered = [found[k] for k in keys]
        if ordered:
            status = ordered[0].certainty
        report = None
        if observations is not None:
            from .contract_coverage import build_contract_coverage

            report = build_contract_coverage(
                machine.c,
                [b for b in machine.checks.checks if b.basis != "inferred"],
                observations,
                extent,
                reason,
            )
            if any(row.status != "exercised" for row in report.dynamic.values()):
                if status == "PROVEN":
                    status, reason = "INCONCLUSIVE", "unexercised_property"
                if primary_status == "PROVEN":
                    primary_status = "INCONCLUSIVE"
            if summary is not None:
                summary.contract_status = primary_status
        return SemanticResult(
            contract_coverage=report,
            mode=request.mode,
            symmetry=summary,
            status=status,
            search_extent=extent,
            reason=reason,
            bounds=bounds,
            candidate_hash=candidate.digest,
            states=nstates,
            transitions=attempts,
            coverage=coverage,
            witness=ordered[0] if ordered else None,
            findings=ordered,
        )

    inputs_bound = False
    observations = None
    try:
        if request.mode != "intent":
            check_time()
        machine = _Machine(candidate, request)
        machine.count_execution = count_execution
        inputs_bound = True
        coverage = machine.coverage
        if request.mode == "intent":
            observations = machine.checks.observe_search()
            check_time()
        start, initial = machine.initial()
        if observations is not None:
            for duty in machine.checks.graph:
                if duty.spec.kind == "closed_cycle":
                    row = observations[duty.spec.id]
                    row.scope(True)
                    row.applications += 1
                    row.related_state_reached = True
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
        keep_graph = (
            bool(machine.checks.graph or invariants) or graph_capture is not None
        )
        if graph_capture is not None:
            graph_capture.worlds = worlds
            graph_capture.parents = parents
            graph_capture.edges = edges
            graph_capture.choices = machine.choices
        cursor = 0
        nstates = 1
        if request.symmetry_inference and not machine.checks.checks:
            symmetry = SymmetryChecks(machine.c, symmetry_strategy, set(coverage))
            online = bool(symmetry.actions)
        horizon = False
        pending_dead_end = False

        mixed = any(b.basis == "inferred" for b in machine.checks.checks) and any(
            b.basis != "inferred" for b in machine.checks.checks
        )

        def save(
            obs: list[SemanticWitness], node: int, extra: Choice | None = None
        ) -> None:
            if mixed and len(obs) > 1:
                obs = sorted(obs, key=lambda w: w.basis == "inferred")
            for w in obs:
                key = w.property_id
                if key in omitted_risks:
                    continue
                first = found.get(key)
                if first is not None:
                    if extra is None or key in alternatives or w.actor != first.actor:
                        continue
                    if any(
                        w.observed[name] not in allowed
                        for name, allowed in domains.get(key, {}).items()
                    ):
                        alternatives[key] = (w, node, extra)
                        del domains[key]
                    continue
                if key in domains:
                    remaining = still_possible(
                        domains[key], w.observed, machine.c.model
                    )
                    if remaining:
                        domains[key] = remaining
                    else:
                        del domains[key]
                check_time()
                steps = _path(parents, node)
                if extra:
                    steps.append(extra)
                retain(key, w, steps)

        save(initial, 0)
        choices = machine.choices
        # Discovery order is BFS order. The world/depth arrays also serve as the queue.
        while cursor < nstates:
            check_time()
            if (
                coverage
                and observe_transition is None
                and graph_capture is None
                and not invariants
                and not domains
                and all(key in found or key in omitted_risks for key in coverage)
            ):
                return finish("CONFIRMED", "all_properties_have_counterexamples")
            node = cursor
            cursor += 1
            depth = depths[node]
            world = worlds[node]
            if depth == bounds.depth:
                horizon = True
                continue
            if node == 0:
                choices = (
                    machine.choices
                    if online or graph_capture is not None
                    else machine.checks.search_choices(check_time)
                )
            legal = False
            for choice in choices:
                check_time()
                if attempts >= bounds.transitions:
                    raise _Cutoff("transition_limit")
                attempts += 1
                cs = machine.c.step(world[0], choice.candidate)
                after, matches = machine.advance(world, cs)
                if observe_transition is not None:

                    def moves_to_edge(
                        node: int = node, move: Move = cs.move
                    ) -> list[BoardMove]:
                        return [
                            BoardMove.of(ch.candidate) for ch in _path(parents, node)
                        ] + [BoardMove.of(move)]

                    observe_transition(machine.c, cs, moves_to_edge)
                if online:
                    collect(cs, node)
                save(matches, node, choice)
                if after is None:
                    if graph_capture is not None:
                        graph_capture.rejections[cs.move.action, cs.reason] += 1
                    continue
                legal = True
                dest = ids.get(after)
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
                    if graph_capture is not None:
                        graph_capture.accepted(cs, node)
            if graph_capture is not None:
                graph_capture.expanded += 1
            if not legal and any(
                world[1][i] >= 0 for i in machine.checks.response_slots
            ):
                pending_dead_end = True
                if observations is not None:
                    for duty in machine.checks.checks:
                        if duty.spec.kind == "response" and any(
                            age >= 0
                            for age in world[1][
                                duty.offset : duty.offset + len(duty.players)
                            ]
                        ):
                            observations[duty.spec.id].incomplete = True
            for b in machine.checks.graph:
                if b.spec.kind == "deadlock":
                    coverage[b.spec.id] += 1
                    nonterminal_dead_end = not legal and not all(
                        machine.c.terminal(world[0], a) for a in machine.c.actors
                    )
                    if observations is not None:
                        row = observations[b.spec.id]
                        applicable = legal or nonterminal_dead_end
                        row.scope(applicable)
                        if applicable:
                            row.applications += 1
                            row.checks += 1
                            row.related_state_reached = True
                            row.violations += nonterminal_dead_end
                    if nonterminal_dead_end:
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
            entries = _independent_entries(
                machine,
                b,
                worlds,
                edges,
                invalid[key],
                bounds.depth,
                found[key],
                check_time,
            )
            for index, (w, history) in enumerate(entries):
                retain(f"{key}:writer:{index}", w, history)
        check_time()
        if horizon:
            return finish("BOUNDED_NO_FINDING", "depth_limit")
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
                        if observations is not None:
                            observations[p.id].violations += 1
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
                if observations is not None:
                    observations[p.id].checks += 1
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
                retain(p.id, w, history + cycle)
                if observations is not None:
                    observations[p.id].violations += 1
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
    symmetry: SymmetryChecks | None = None,
) -> list[SemanticWitness]:
    world, raw = machine.initial()
    path: list[Choice] = []
    steps: list[Step] = []
    first_observation: dict[tuple[str, str], int] = {}
    by_key = {move_key(c.candidate): c for c in machine.choices}
    for i, m in enumerate(moves):
        choice = by_key.get(move_key(Move(m.actor, m.action, tuple(m.params.items()))))
        if choice is None:
            raise ValueError("Trace attempts an unmodeled move.")
        step = machine.c.step(world[0], choice.candidate)
        steps.append(step)
        successor, raw = machine.advance(world, step)
        if symmetry is not None:
            observation = symmetry.observe(step, machine.c.step)
            if observation is not None:
                observation.first_violation_step = first_observation.setdefault(
                    (observation.property_id, observation.actor), i + 1
                )
                raw.append(observation)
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
        executed = tuple(steps)
        return [machine.attach(w, path, executed) for w in selected]
    except _Cutoff as e:
        raise ValueError(str(e)) from None


def semantic_trace_findings(
    candidate: Compiled,
    request: SemanticRequest,
    moves: Iterable[BoardMove],
    *,
    property_id: str | None = None,
    actor: str | None = None,
) -> list[SemanticWitness]:
    """Check last-step observations after a legal prefix, optionally on specific obligations."""
    path = list(islice(moves, request.bounds.depth + 1))
    if len(path) > request.bounds.depth:
        raise ValueError("Trace exceeds the specified depth.")
    machine = _Machine(candidate, request)
    symmetry = None
    if request.symmetry_inference:
        from .symmetry_observation import SymmetryChecks

        symmetry = SymmetryChecks(machine.c, DEFAULT_STRATEGY, set(machine.coverage))
    return _trace_findings(machine, path, property_id, actor, symmetry)


def semantic_trace(
    candidate: Compiled,
    request: SemanticRequest,
    moves: Iterable[BoardMove],
) -> SemanticWitness | None:
    """Check the last observation after a legal prefix. Graph properties require exploration."""
    outcome = semantic_trace_findings(candidate, request, moves)
    return outcome[0] if outcome else None


def previous_witnesses(
    candidate: Compiled, request: SemanticRequest, findings: Sequence[SemanticWitness]
) -> Iterable[SemanticWitness]:
    """Reconstruct pre-inference v2 source lists on the verified evidence word."""
    if not findings:
        return
    engine = Engine(candidate)
    checks = Checks(engine, request)
    for finding in findings:
        if finding.kind == "contradiction":
            yield finding
            continue
        # Symmetry observations have no pre-inference v2 representation.
        if finding.basis == "inferred" and finding.property_id not in checks.coverage:
            continue
        bound = next(b for b in checks.checks if b.spec.id == finding.property_id)
        steps = engine.replay(
            Move(m.actor, m.action, tuple(m.params.items())) for m in finding.moves
        ).steps
        sites = direct_causes(engine, finding, steps, bound)
        yield finding.model_copy(update={"causes": sites})


def prior_permission_receipts(
    candidate: Compiled, request: SemanticRequest, findings: Sequence[SemanticWitness]
) -> Iterable[SemanticWitness]:
    """Reconstruct old receipt fingerprints that grouped distinct permission arguments."""
    old = [w for w in findings if w.kind in {"ownership", "precondition"} and w.moves]
    if not old:
        return
    from .witness_timing import first_observation

    engine = Engine(candidate)
    checks = Checks(engine, request)
    for w in old:
        steps = engine.replay(
            Move(m.actor, m.action, tuple(m.params.items())) for m in w.moves
        ).steps
        obs = first_observation(w, checks, steps, grounded_permission=False)
        if obs and obs[0] != w.first_violation_step:
            prior = w.model_copy(update={"first_violation_step": obs[0]})
            yield prior
            yield from previous_witnesses(candidate, request, [prior])


def legacy_witnesses(
    candidate: Compiled,
    request: SemanticRequest,
    findings: Sequence[SemanticWitness],
) -> Iterable[SemanticWitness]:
    """Recreate the v1 evidence bytes on the same verified word and graph certificate."""
    if not findings:
        return
    c = Engine(candidate)
    checks = Checks(c, request)
    for w in findings:
        if (
            w.condition is not None
            and w.basis == "inferred"
            and w.property_id not in checks.coverage
        ):
            yield w
            continue
        old = w.model_copy(update={"first_violation_step": None})
        steps = c.replay(
            Move(m.actor, m.action, tuple(m.params.items())) for m in w.moves
        ).steps
        if w.kind != "contradiction":
            bound = next(b for b in checks.checks if b.spec.id == w.property_id)
            old.causes = direct_causes(c, old, steps, bound, legacy=True)
            old.locations = _places(c, bound, old, steps, legacy=True)
        yield old


def replay_semantic_witness(
    candidate: Compiled,
    request: SemanticRequest,
    witness: SemanticWitness,
) -> bool:
    """Verify evidence and snapshots; graph claims additionally require a fresh closure check."""
    if len(witness.moves) > request.bounds.depth:
        return False
    try:
        if witness.kind in {"deadlock", "closed_cycle", "reachability"}:
            matches = verify_semantic(candidate, request).findings
        else:
            matches = semantic_trace_findings(
                candidate,
                request,
                witness.moves,
                property_id=witness.property_id,
                actor=witness.actor,
            )
        submitted = json.dumps(witness.model_dump(), sort_keys=True)
        if any(
            json.dumps(w.model_dump(), sort_keys=True) == submitted for w in matches
        ):
            return True
        if any(
            json.dumps(w.model_dump(), sort_keys=True) == submitted
            for w in previous_witnesses(candidate, request, matches)
        ):
            return True
        if witness.first_violation_step is not None:
            return False
        return any(
            json.dumps(w.model_dump(), sort_keys=True) == submitted
            for w in legacy_witnesses(candidate, request, matches)
        )
    except ValueError:
        return False

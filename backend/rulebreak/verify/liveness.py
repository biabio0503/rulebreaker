"""Inspect reachable positions, executable branches and closed regions of a finite game.

Run `python -m rulebreak.verify.liveness MODEL [--target EXPR] [--contract FILE]`.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from collections.abc import Callable, Sequence
from pathlib import Path
from time import monotonic

from rulebreak.dsl.compiler import Compiled, compile_model
from rulebreak.dsl.expressions import Expr
from rulebreak.dsl.properties import PropertyBinder
from rulebreak.dsl.schema import SetEffect
from rulebreak.dsl.source import CompileError, load_source
from rulebreak.engine import Engine

from .board_types import BoardMove
from .finish import predecessors
from .liveness_capture import EdgeRef, GraphCapture
from .semantic_checks import env
from .semantic_graph import sinks
from .semantic_types import (
    SearchExtent,
    SemanticBounds,
    SemanticProperty,
    SemanticRequest,
)
from .semantic_v2 import verify_semantic


def _fact(
    node: int | None, missing: str, *, edge: EdgeRef | None = None
) -> dict[str, object]:
    if edge is not None:
        return {"status": "reachable", "proof": "accepted_edge", "edge": edge}
    if node is not None:
        return {"status": "reachable", "proof": "prefix", "node": node}
    return {
        "status": missing,
        "proof": "exhaustive_absence" if missing == "unreachable" else None,
    }


def _targets(
    engine: Engine,
    capture: GraphCapture,
    targets: Sequence[str],
    missing: str,
    check_time: Callable[[], None],
) -> list[dict[str, object]]:
    binder = PropertyBinder(engine.model)
    written = {
        eff.set
        for action in engine.model.actions
        for eff in action.effects
        if isinstance(eff, SetEffect)
    }
    immutable = engine.model.state.keys() - written
    compiled: list[tuple[str, Expr]] = []
    result: list[dict[str, object]] = []
    for source in targets:
        try:
            spec = SemanticProperty(id="query", kind="reachability", expect=source)
            compiled.append((source, binder.bind(spec).expect))
        except ValueError as exc:
            result.append(
                {"expression": source, "status": "unanalysable", "reason": str(exc)}
            )
    for source, expr in compiled:
        for actor in engine.actors:
            fact = _fact(None, missing)
            for node, (state, _) in enumerate(capture.worlds):
                check_time()
                try:
                    values = env(engine, state, actor)
                    observed = expr.evaluate(values)
                except ValueError as exc:
                    fact = {"status": "unanalysable", "reason": str(exc)}
                    continue
                if observed:
                    fact = _fact(node, missing)
                    break
                if expr.refs <= immutable:
                    fact = {
                        "status": "statically_unreachable",
                        "proof": "no_state_writers",
                        "values": {key: values[key] for key in sorted(expr.refs)},
                    }
                    break
            result.append({"expression": source, "actor": actor, **fact})
    return result


def analyze_liveness(
    compiled: Compiled,
    request: SemanticRequest,
    targets: Sequence[str] = (),
    *,
    cancelled: Callable[[], bool] | None = None,
) -> dict[str, object]:
    """Export an opt-in graph audit; all graph facts refer to the same BFS world IDs."""
    if len(targets) > 16:
        raise ValueError("Specify at most 16 state predicates.")
    deadline = monotonic() + request.bounds.seconds
    engine = Engine(compiled)
    # Bound materialized JSON as well as the number of BFS states. Record both budgets.
    cells = len(engine.actors) * (
        len(engine.model.state) + len(engine.model.contribution) + 4
    )
    duties = [*engine.model.obligations, *request.properties]
    cells += sum(
        len(engine.actors)
        for p in duties
        if p.kind in {"response", "action_limit"} or p.prerequisite_actions
    )
    bounds = request.bounds.model_copy(
        update={
            "states": min(request.bounds.states, 12000, max(1, 250000 // cells)),
            "transitions": min(request.bounds.transitions, 100000),
        }
    )
    capture = GraphCapture()
    run = verify_semantic(
        compiled,
        request.model_copy(update={"bounds": bounds, "symmetry_inference": False}),
        graph_capture=capture,
        cancelled=cancelled,
    )
    header = {
        "format": "rulebreak.liveness.v1",
        "model_hash": compiled.digest,
        "request": request.model_dump(mode="json"),
        "effective_bounds": bounds.model_dump(),
        "reason": run.reason,
        "search_extent": run.search_extent,
        "states": len(capture.worlds),
        "attempts": run.transitions,
        "expanded": capture.expanded,
    }

    def check_time() -> None:
        if cancelled and cancelled():
            raise TimeoutError("cancelled")
        if monotonic() >= deadline:
            raise TimeoutError("timeout")

    try:
        check_time()
        report = _describe(engine, capture, targets, run.search_extent, check_time)
        check_time()
        return {**header, **report}
    except TimeoutError as exc:
        return {
            **header,
            "analysis_status": str(exc),
            "graph_complete": None,
            "retained_findings": [w.model_dump(mode="json") for w in run.findings],
        }


def _describe(
    engine: Engine,
    capture: GraphCapture,
    targets: Sequence[str],
    extent: SearchExtent,
    check_time: Callable[[], None],
) -> dict[str, object]:
    nodes: list[dict[str, object]] = []
    ends: set[int] = set()
    unknown_ends: set[int] = set()
    outcomes: dict[str, int] = {}
    moves = {ch: i for i, ch in enumerate(capture.choices)}
    reverse: dict[int, set[int]] = defaultdict(set)
    for node, (state, memory) in enumerate(capture.worlds):
        check_time()
        parent = capture.parents[node]
        row = capture.edges[node]
        for dest, _ in row:
            reverse[dest].add(node)
        terminal: bool | None = None
        selected: str | None = None
        try:
            win = engine.winning_rule(state)
            if win:
                selected = engine.model.outcomes[win[0]].id
                outcomes.setdefault(selected, node)
            terminal = all(engine.terminal(state, a) for a in engine.actors)
        except ValueError:
            unknown_ends.add(node)
        if terminal:
            ends.add(node)
        labels = {ch.candidate.action for _, ch in row}
        nodes.append(
            {
                "parent": (parent[0], moves[parent[1]]) if parent else None,
                "views": {a: engine.snapshot(state, a) for a in engine.actors},
                "monitor": memory,
                "terminal": terminal,
                "outcome": selected,
                "expanded": node < capture.expanded,
                "edges": [(moves[ch], dest) for dest, ch in row],
                "only_action": next(iter(labels))
                if len(labels) == 1 and node < capture.expanded
                else None,
            }
        )
    invalid = extent in {"invalid_input", "evaluation_error"} or bool(unknown_ends)
    complete = bool(nodes) and capture.expanded == len(nodes) and not invalid
    missing = "unanalysable" if invalid else "unreachable" if complete else "unobserved"
    frontier = set(range(capture.expanded, len(nodes))) | unknown_ends
    # A known terminal at the depth boundary is a positive observation in its own right.
    may_finish = predecessors(reverse, ends, check_time)
    open_path = predecessors(reverse, frontier, check_time)
    trapped = set(range(len(nodes))) - may_finish - open_path if not invalid else set()
    components = []
    declared_actions = {action.id for action in engine.model.actions}
    for group in sinks(capture.edges, check_time):
        if group <= trapped and capture.edges[min(group)]:
            enabled = sorted(
                {ch.candidate.action for n in group for _, ch in capture.edges[n]}
            )
            components.append(
                {
                    "entry": min(group),
                    "members": sorted(group),
                    "enabled_actions": enabled,
                    "unavailable_actions": sorted(declared_actions.difference(enabled)),
                }
            )
    from rulebreak.graph.dependencies import effect_target

    writers: dict[str, list[list[str | int]]] = defaultdict(list)
    if complete and any(reason == "GUARD_FALSE" for _, reason in capture.rejections):
        for index, action in enumerate(engine.model.actions):
            for slot, clause in enumerate(action.effects):
                target, _, _ = effect_target(clause)
                writers[target].append(["actions", index, "effects", slot])
    actions = {}
    branches = {}
    for i, act in enumerate(engine.model.actions):
        actions[act.id] = {
            **_fact(None, missing, edge=capture.actions.get(act.id)),
            "source": ["actions", i],
            "rejections": {
                reason: count
                for (name, reason), count in capture.rejections.items()
                if name == act.id
            },
        }
        if (
            complete
            and act.id not in capture.actions
            and capture.rejections[act.id, "GUARD_FALSE"]
        ):
            guard = engine.compiled.expressions[("actions", i, "guard")]
            # These clauses can influence the guard. Closure proves absence,
            # while identifying a minimal repair would require a different proof.
            candidates: list[list[str | int]] = [["actions", i, "guard"]]
            for name in sorted(guard.refs - act.params.keys()):
                candidates.extend(writers.get(name, []))
            actions[act.id]["cause_candidates"] = candidates
        for j, effect in enumerate(act.effects):
            if effect.when is True:
                continue
            key = f"{act.id}.effects.{j}"
            branches[key] = {
                "source": ["actions", i, "effects", j, "if"],
                "taken": _fact(None, missing, edge=capture.branches.get((key, True))),
                "skipped": _fact(
                    None, missing, edge=capture.branches.get((key, False))
                ),
            }
    risks = []
    if complete and any(a not in capture.actions for a in actions):
        from .symmetry import symmetry_families

        for family in symmetry_families(engine.compiled):
            absent = [a for a in family if a not in capture.actions]
            if len(absent) == 1 and len(family) > 1:
                risks.append(
                    {
                        "certainty": "POTENTIAL_RISK",
                        "action": absent[0],
                        "family": family,
                        "playable_siblings": {
                            a: capture.actions[a]
                            for a in family
                            if a in capture.actions
                        },
                        "assumption": "Every sibling is intended to have a playable opportunity from this setup.",
                        "exception": "Asymmetric roles or an intentionally inactive setup may permit this.",
                    }
                )
    return {
        "analysis_status": "evaluation_error"
        if unknown_ends
        else extent
        if invalid
        else "complete",
        "graph_complete": complete,
        "terminal_evaluation_errors": sorted(unknown_ends),
        "moves": [BoardMove.of(ch.candidate).model_dump() for ch in capture.choices],
        "nodes": nodes,
        "targets": _targets(engine, capture, targets, missing, check_time),
        "actions": actions,
        "branches": branches,
        "ending": _fact(min(ends) if ends else None, missing),
        "outcomes": {
            o.id: _fact(outcomes.get(o.id), missing) for o in engine.model.outcomes
        },
        "can_finish": sorted(may_finish),
        "cannot_finish": sorted(trapped),
        "deadlocks": sorted(n for n in trapped if not capture.edges[n]),
        "undetermined_finish": sorted(set(range(len(nodes))) - may_finish - trapped),
        "closed_nonterminal_components": components,
        "risks": risks,
    }


def main() -> int:
    """Analyze a model with optional explicit monitor history and write the graph as JSON."""
    from .__main__ import _read

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--contract", type=Path)
    parser.add_argument("--target", action="append", default=[])
    for name, kind in (
        ("depth", int),
        ("states", int),
        ("transitions", int),
        ("seconds", float),
    ):
        parser.add_argument("--" + name, type=kind)
    args = parser.parse_args()
    try:
        model = compile_model(_read(args.model))
        data = {"mode": "rules"}
        if args.contract:
            doc, _ = load_source(_read(args.contract), contract=True)
            if not isinstance(doc, dict) or doc.get("mode", "intent") != "intent":
                raise ValueError("Supply an intent-mode contract document.")
            data = {"mode": "intent", **doc}
        request = SemanticRequest.model_validate(data)
        bounds = {
            name: getattr(args, name)
            for name in SemanticBounds.model_fields
            if getattr(args, name) is not None
        }
        request.bounds = SemanticBounds.model_validate(
            {**request.bounds.model_dump(), **bounds}
        )
        report = analyze_liveness(model, request, args.target)
        print(json.dumps(report, ensure_ascii=False))
        return (
            2
            if report["analysis_status"] in {"evaluation_error", "invalid_input"}
            else 0
        )
    except (CompileError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

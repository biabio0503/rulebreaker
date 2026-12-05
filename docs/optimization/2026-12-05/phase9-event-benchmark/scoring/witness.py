"""Validate submitted frames, obligation origins, graph certificates, and structured observations."""

import hashlib
import json

import yaml
from independent import (
    LEGACY_EVIDENCE,
    env,
    expression,
    key,
    names,
    same,
    target_word,
    views,
)


def span_map(source):
    spans = {}

    def walk(node, path):
        spans[path] = (node.start_mark.line + 1, node.start_mark.column + 1)
        if isinstance(node, yaml.MappingNode):
            for name, child in node.value:
                walk(child, path + (name.value,))
        if isinstance(node, yaml.SequenceNode):
            for i, child in enumerate(node.value):
                walk(child, path + (i,))

    walk(yaml.compose(source, Loader=yaml.SafeLoader), ())
    return spans


def certificate(graph, members, revision):
    model = graph.ref.model
    ids = {k: i for i, k in enumerate(graph.positions)}
    d = hashlib.sha256()
    count = 0
    for k in graph.positions:
        if k not in members:
            continue
        actors = sorted(model["actors"])
        local = sorted(
            f for f, v in model["state"].items() if v.get("scope", "actor") == "actor"
        )
        shared = sorted(set(model["state"]) - set(local))
        pos = graph.positions[k]
        state = [
            revision,
            [pos[actors[0]][f] for f in shared],
            [[pos[a][f] for f in local] for a in actors],
            [pos[a]["reward"] for a in actors],
            [[pos[a][f] for f in sorted(model["contribution"])] for a in actors],
        ]
        edges = [[ids[v], [actors[0], name, []]] for name, v in graph.edges[k].items()]
        d.update(
            json.dumps([ids[k], state, [], edges], separators=(",", ":")).encode()
            + b"\n"
        )
        count += len(edges)
    return {"members": len(members), "edges": count, "digest": d.hexdigest()}


def property_map(graph, contract, mode):
    model = graph.ref.model
    sources = [(p, "intent") for p in contract] if mode == "B" else []
    sources += [(p, "explicit") for p in model.get("obligations", [])]
    if mode == "A":
        for i, expr in enumerate(model.get("invariants", [])):
            sources.append(
                (
                    {
                        "id": f"invariant_{i}",
                        "kind": "invariant",
                        "expect": expr,
                        "source": f"invariants[{i}]",
                    },
                    "explicit",
                )
            )
    return {p["id"]: (p, basis) for p, basis in sources}


def scalar_truth(graph, p, word):
    """Return expected, actual, observed bindings at the last grounded decision, or None."""
    ref = graph.ref
    states, allowed = ref.replay(word)
    before, after = states[-2] if word else states[0], states[-1]
    m = word[-1] if word else None
    old, new = env(ref, before, m, after)
    kind = p["kind"]
    if kind in {"invariant", "terminal"}:
        if not all(allowed) or not expression(p.get("when", True), new):
            return None
        required = bool(expression(p["expect"], new))
        obs = {k: new[k] for k in names(p["expect"]) | names(p.get("when", True))}
        return (
            (True, required, obs)
            if kind == "invariant"
            else (required, key(after) in graph.terminals, obs)
        )
    if not m or not all(allowed[:-1]) or (not allowed[-1] and kind != "permission"):
        return None
    if p.get("action") and (
        p["action"] != m["action"]
        or any(not same(m["params"].get(k), v) for k, v in p.get("params", {}).items())
    ):
        return None
    if p.get("actor") not in (None, m["actor"]) or not expression(
        p.get("when", True), old
    ):
        return None
    facts = {"step_reason": LEGACY_EVIDENCE.reason(ref, before, m, allowed[-1])}
    if kind == "permission":
        expectation = bool(expression(p["expect"], old))
        if expectation and p.get("criterion") in {"ownership", "precondition"}:
            return None
        facts.update(
            {k: old[k] for k in names(p["expect"]) | names(p.get("when", True))}
        )
        return expectation, allowed[-1], facts
    if kind == "transition":
        if p.get("prerequisite_actions") or p.get("rotation"):
            raise ValueError(
                "Unsupported history-sensitive transition in registered event suite"
            )
        facts.update({k: new[k] for k in names(p["expect"])})
        return True, bool(expression(p["expect"], new)), facts
    if kind in {"resource_conservation", "resource_growth"}:
        total = lambda values: sum(
            p.get("weights", {}).get(f, 1) * values[f] for f in p["fields"]
        )
        expected = total(old) + expression(p.get("balance", 0), old)
        actual = total(new)
        facts["total_before"] = total(old)
        if kind == "resource_growth" and actual <= expected:
            return None
        return expected, actual, facts
    return None


def graph_truth(graph, w, p, states, allowed, revision):
    kind = p["kind"]
    last = key(states[-1])
    if not all(allowed):
        return None
    if kind == "deadlock" and graph.graph_breach(p, states[-1]):
        return (
            "legal successor or terminal",
            "no legal successor",
            {"tested_choices": len(graph.choices)},
        )
    if kind == "reachability" and not w["moves"] and graph.graph_breach(p):
        members = set(graph.positions)
        if same(w["certificate"], certificate(graph, members, revision)):
            return (
                True,
                False,
                {"target": str(p["expect"]), "reachable_states": len(members)},
            )
    if kind == "closed_cycle":
        start = w.get("loop_start")
        if (
            type(start) != int
            or not 0 <= start < len(allowed)
            or key(states[start]) != last
        ):
            return None
        for group in graph.sinks:
            if last in group and same(
                w["certificate"], certificate(graph, group, revision)
            ):
                return (
                    "progress exit",
                    "closed nonterminal component",
                    {"component_states": len(group)},
                )
    return None


def verify_symmetry(graph, w, word):
    if not word:
        return None
    ref = graph.ref
    states, decisions = ref.replay(word)
    start = states[-2]
    obs = w["observed"]
    m = {
        "action": obs["peer_action"],
        "actor": w["actor"],
        "params": {k[11:]: v for k, v in obs.items() if k.startswith("peer_param.")},
    }
    peer, ok = ref.step(start, m)
    expected_obs = {
        "step_reason": LEGACY_EVIDENCE.reason(ref, start, word[-1], decisions[-1]),
        "peer_action": m["action"],
        "peer_allowed": ok,
        "peer_reason": LEGACY_EVIDENCE.reason(ref, start, m, ok),
        **{"peer_param." + k: v for k, v in m["params"].items()},
    }
    if "field" not in obs:
        return ok, decisions[-1], expected_obs
    if not ok or not decisions[-1]:
        return None
    a = w["actor"]
    f, other = obs["field"], obs["peer_field"]
    expected_obs.update(field=f, peer_field=other, before=start[a][f])
    return peer[a][other], states[-1][a][f], expected_obs


def target_match(ctx, w, p, word, valid, *, inferred):
    target = ctx["case"]["target"]
    if not valid or not target:
        return False
    candidate, clean = ctx["candidate"], ctx["clean"]
    if not target_word(candidate, target, word) or target_word(
        clean, target, word, clean=True
    ):
        return False
    if w["property_id"] in target.get("properties", ()):
        return True
    # Distinct safety clauses may describe the same phenotype. Require a
    # changed shared observation on this very word, as in V2 attribution.
    if target["kind"] in {"deadlock", "closed_cycle", "unreachable"} or p["kind"] in {
        "deadlock",
        "closed_cycle",
        "reachability",
    }:
        same_kind = p["kind"] == {"unreachable": "reachability"}.get(
            target["kind"], target["kind"]
        )
        if not same_kind:
            return False
        if p["kind"] == "reachability":
            # Unreachable predicates have identical false values on every candidate
            # board. Their extension in the *clean* edition distinguishes goals.
            return all(
                bool(expression(target["expect"], v[clean.ref.default]))
                == bool(expression(p["expect"], v[clean.ref.default]))
                for v in clean.positions.values()
            )
        # The previously replayed word points at the same independently checked
        # dead end or entry into the same closed component.
        return True
    if target["kind"] == "permission":
        return (
            p["kind"] == "permission"
            and bool(word)
            and word[-1]["action"] == target["action"]
        )
    field_names = lambda expr: {
        v.removeprefix("pre_").removeprefix("post_") for v in names(expr)
    }
    shared = set(target.get("variables", ())) | field_names(target.get("expect", True))
    constrained = field_names(p.get("expect", True)) | set(p.get("fields", ()))
    if w["observed"].get("field"):
        constrained.add(w["observed"]["field"])
    c = candidate.ref.assertions(word)
    r = clean.ref.assertions(word)
    return any(not same(c.get(f), r.get(f)) for f in constrained & shared)


def check_claim(ctx, w, lane):
    graph = ctx["candidate"]
    ref = graph.ref
    word = w["moves"]
    states, allowed = ref.replay(word)
    p = w.get("condition") or {}
    prop_id = w["property_id"]
    inferred = w["certainty"] == "POTENTIAL_RISK"
    reg = ctx["properties"].get(prop_id)
    origin = (
        reg is not None
        and w["basis"] == reg[1]
        and same(LEGACY_EVIDENCE.DEFAULTS | reg[0], p)
        and w["source"] == reg[0].get("source", LEGACY_EVIDENCE.DEFAULTS["source"])
    )
    if inferred:
        origin = bool(p and w["source"] == p.get("source") and w["basis"] == "inferred")
    origin = (
        origin
        and w["actor"] == ref.default
        and w["kind"] == (p.get("criterion") or p.get("kind"))
    )
    condition_kind = p.get("kind")
    supported = condition_kind in {
        "deadlock",
        "reachability",
        "closed_cycle",
        "invariant",
        "terminal",
        "permission",
        "transition",
        "resource_growth",
        "resource_conservation",
    }
    frames = w["trace"]
    initial_ok = same(views(ref, states[0]), w["initial"])
    checked = []
    for i, (m, ok) in enumerate(zip(word, allowed)):
        frame = {
            "allowed": ok,
            "before": views(ref, states[i]),
            "after": views(ref, states[i + 1]),
            "reason": LEGACY_EVIDENCE.reason(ref, states[i], m, ok),
        }
        checked.append(i < len(frames) and same(frame, frames[i]))
    legal = all(allowed[:-1]) and (condition_kind == "permission" or all(allowed))
    trace_ok = legal and initial_ok and len(frames) == len(word) and all(checked)
    graph_kind = condition_kind in {"deadlock", "closed_cycle", "reachability"}
    if graph_kind:
        observed = graph_truth(graph, w, p, states, allowed, ctx["revision"])
    elif "peer_action" in w["observed"]:
        observed = verify_symmetry(graph, w, word)
    else:
        observed = scalar_truth(graph, p, word) if supported else None
    values = (
        observed is not None
        and not same(observed[0], observed[1])
        and same([w["expected"], w["actual"], w["observed"]], list(observed))
    )
    sources = []
    spans_valid = True
    for loc in [*w["locations"], *w["causes"]]:
        path = tuple(loc["path"])
        if loc["side"] == "intent":
            legal_path = (
                len(path) >= 2
                and path[0] == "properties"
                and type(path[1]) == int
                and path[1] in range(len(ctx["contract"]))
            )
            spans_valid &= (
                legal_path or inferred
            )  # proposed E1 contracts live in their own request
        else:
            point = (loc.get("line"), loc.get("column"))
            spans_valid &= (
                ctx["spans"].get(path, (None, None)) == point and path in ctx["spans"]
            )
    for loc in w["causes"]:
        if loc["side"] == "candidate" and loc["path"][:1] != ["invariants"]:
            sources.append(loc["path"])
    valid = bool(
        trace_ok
        and origin
        and values
        and w["source"]
        and w["locations"]
        and spans_valid
    )
    graph_only = condition_kind in {"closed_cycle", "reachability"}
    first = None
    if not graph_only:
        if condition_kind == "deadlock" or "peer_action" in w["observed"]:
            first = len(word)
        elif supported:
            for i in range(len(word) + 1):
                if condition_kind == "permission" and (
                    not i or not same(word[i - 1], word[-1])
                ):
                    continue
                o = scalar_truth(graph, p, word[:i])
                if (
                    o
                    and not same(o[0], o[1])
                    and (condition_kind != "permission" or same(o[1], w["actual"]))
                ):
                    first = i
                    break
    marker = w.get("first_violation_step")
    matched = target_match(ctx, w, p, word, valid, inferred=inferred)
    return {
        "lane": lane,
        "kind": w["kind"],
        "property": prop_id,
        "matched": matched,
        "replayed": valid,
        "origin": origin,
        "supported": supported,
        "frame_count": len(word),
        "frames_passed": sum(checked),
        "initial_passed": initial_ok,
        "sequence_valid": legal,
        "values_passed": values,
        "source_spans_passed": spans_valid,
        "causes": sources,
        "explanation": None
        if graph_only
        else bool(valid and first is not None and first == marker),
        "graph_explanation": bool(valid and marker is None) if graph_only else None,
        "independent_first_step": first,
        "submitted_first_step": marker,
        "actions": [m["action"] for m in word],
    }

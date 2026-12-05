"""Independent exhaustive oracle for the explicitly bounded one-seat Boolean boards."""

import argparse
import ast
import hashlib
import json
from collections import deque
from copy import deepcopy
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE_HASH = "96280d5e22a7d6d02d48ca0d4024872271b1933f2ec1adf73ef344e9d452a1c1"


def read_cases():
    data = (HERE / "cases.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != CASE_HASH:
        raise ValueError("frozen case hash mismatch")
    return json.loads(data)["cases"]


class Unsupported(ValueError):
    """The submitted edit cannot be checked by this finite Boolean oracle."""


def interpret(term, bindings):
    if type(term) is bool:
        return term

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (bool, str):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in ("true", "false"):
                return node.id == "true"
            if node.id not in bindings:
                raise Unsupported("undeclared expression variable")
            return bindings[node.id]
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            a, b = visit(node.left), visit(node.comparators[0])
            if isinstance(node.ops[0], ast.Eq):
                return type(a) is type(b) and a == b
            if isinstance(node.ops[0], ast.NotEq):
                return type(a) is not type(b) or a != b
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not visit(node.operand)
        if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
            operation = all if isinstance(node.op, ast.And) else any
            return operation(visit(item) for item in node.values)
        raise Unsupported(f"outside Boolean target language: {term}")

    return visit(ast.parse(term, mode="eval").body)


def initial(model):
    assert model["actors"] == ["seat"]
    assert all(field["type"] == "bool" for field in model["state"].values())
    return {k: v["initial"] for k, v in model["state"].items()}


def step(model, state, action):
    bindings = state | {"active_player": model["actors"][0]}
    if (
        interpret(model["terminal"], bindings)
        or (action.get("actors") and model["actors"][0] not in action["actors"])
        or not interpret(action.get("guard", True), bindings)
    ):
        return False, state
    writes = {}
    for item in action["effects"]:
        if set(item) - {"set", "value", "if"} or item.get("set") not in state:
            raise Unsupported("outside finite Boolean state effects")
        if interpret(item.get("if", True), bindings):
            value = interpret(item["value"], bindings)
            if item["set"] in writes or type(value) is not bool:
                raise Unsupported("invalid simultaneous Boolean assignment")
            writes[item["set"]] = value
    return True, state | writes


def applicable(prop, move, before, allowed):
    if prop["kind"] not in ("permission", "transition"):
        raise Unsupported("unsupported obligation kind")
    if move != prop["action"] or (prop["kind"] == "transition" and not allowed):
        return False
    bindings = before | {"pre_" + k: v for k, v in before.items()}
    return bool(interpret(prop["when"], bindings))


def obligation_ok(prop, move, before, allowed, after):
    if not applicable(prop, move, before, allowed):
        return True
    bindings = before | {"pre_" + k: v for k, v in before.items()}
    if prop["kind"] == "permission":
        return allowed == interpret(prop["expect"], bindings)
    assert prop["kind"] == "transition"
    return (not allowed) or interpret(
        prop["expect"], bindings | after | {"post_" + k: v for k, v in after.items()}
    )


def examine_graph(model, properties):
    seen = {tuple(initial(model).items())}
    queue = deque([(initial(model), [])])
    violations = {}
    exercised = set()
    edges = 0
    while queue:
        state, prefix = queue.popleft()
        for move in model["actions"]:
            action = move["id"]
            allowed, after = step(model, state, move)
            edges += 1
            for p in properties:
                if applicable(p, action, state, allowed):
                    exercised.add(p["id"])
                if p["id"] not in violations and not obligation_ok(
                    p, action, state, allowed, after
                ):
                    violations[p["id"]] = prefix + [action]
            key = tuple(after.items())
            if key not in seen:
                seen.add(key)
                queue.append((after, prefix + [action]))
    return len(seen), edges, violations, exercised


def enumerate_graph(model, properties):
    states, edges, violations, _ = examine_graph(model, properties)
    return states, edges, violations


def replay(model, trace):
    actions = {m["id"]: m for m in model["actions"]}
    state = initial(model)
    flags = []
    before = state
    for m in trace["moves"]:
        before = state
        allowed, state = step(model, state, actions[m])
        flags.append(allowed)
    return before, flags, state


def matches(trace, flags, after):
    return flags == trace["allowed"] and all(
        after[k] == v for k, v in trace["after"].items()
    )


def intervene(model, edits):
    result = deepcopy(model)
    for e in edits:
        *prefix, key = e["path"]
        point = result
        for p in prefix:
            point = point[p]
        if e["op"] == "replace":
            point[key] = e["value"]
        else:
            assert e["op"] == "append"
            point[key].append(deepcopy(e["value"]))
    return result


def powerset(items):
    return (subset for n in range(len(items) + 1) for subset in combinations(items, n))


def apply_reported_edits(model, edits):
    """Apply exact before/after replacements on the submitted model's source tree."""
    result = deepcopy(model)
    sites = []
    for edit in edits:
        path = edit["path"]
        if path == ["terminal"]:
            site = path
        elif (
            len(path) >= 3
            and path[0] == "actions"
            and type(path[1]) is int
            and 0 <= path[1] < len(model["actions"])
        ):
            if len(path) == 3 and path[2] in ("guard", "actors"):
                site = path
            elif (
                len(path) in (4, 5)
                and path[2] == "effects"
                and type(path[3]) is int
                and path[3] >= 0
                and (len(path) == 4 or path[4] in ("value", "if", "set"))
            ):
                site = path[:-1] if len(path) == 4 and edit["before"] is None else path
            else:
                raise Unsupported("outside executable edit locations")
        else:
            raise Unsupported("outside executable edit locations")
        if site in sites:
            raise Unsupported("duplicate source site")
        sites.append(site)
        parent = result
        for part in path[:-1]:
            parent = parent[part]
        leaf = path[-1]
        if isinstance(parent, list) and leaf == len(parent) and edit["before"] is None:
            parent.append(deepcopy(edit["after"]))
            continue
        # The product may expand the DSL's implicit default guard/effect condition.
        default = True if leaf in ("guard", "if") else None
        previous = (
            parent.get(leaf, default) if isinstance(parent, dict) else parent[leaf]
        )
        if type(previous) is not type(edit["before"]) or previous != edit["before"]:
            raise ValueError("source before-value mismatch")
        parent[leaf] = deepcopy(edit["after"])
    return result, sites


def compare_choices(original, changed, props, target):
    """Compare obligations and decisions along all shared reachable prefixes."""
    start = (initial(original), initial(changed))
    queue = deque([start])
    pair_key = (tuple(start[0].values()), tuple(start[1].values()))
    visited = {pair_key}
    issues = set()
    for_old = original["actions"]
    for_new = changed["actions"]
    while queue:
        old_state, new_state = queue.popleft()
        for left, right in zip(for_old, for_new, strict=True):
            name = left["id"]
            old_ok, old_after = step(original, old_state, left)
            new_ok, new_after = step(changed, new_state, right)
            for prop in props:
                if not applicable(prop, name, old_state, old_ok):
                    continue
                if not applicable(prop, name, new_state, new_ok):
                    issues.add("lost_applicability/" + prop["id"])
                if prop["kind"] == "permission":
                    expected_before = interpret(prop["expect"], old_state)
                    expected_after = interpret(prop["expect"], new_state)
                    if expected_before != expected_after:
                        issues.add("changed_required_permission/" + prop["id"])
            if old_ok != new_ok:
                intended = (
                    target["kind"] == "permission"
                    and not obligation_ok(target, name, old_state, old_ok, old_after)
                    and applicable(target, name, new_state, new_ok)
                    and obligation_ok(target, name, new_state, new_ok, new_after)
                )
                if not intended:
                    issues.add("lost_or_gained_normal_permission")
            if old_ok and new_ok:
                key = (tuple(old_after.values()), tuple(new_after.values()))
                if key not in visited:
                    queue.append((old_after, new_after))
                    visited.add(key)
    return len(visited), sorted(issues)


def inspect_reported_subset(case, edits, witness, exercised_before):
    model, _ = apply_reported_edits(case["model"], edits)
    props = [case["target"], *case["protected_obligations"]]
    states, edges, violations, exercised = examine_graph(model, props)
    vacant = sorted(exercised_before - exercised)
    failed = []
    for i, trace in enumerate(case["protected_traces"]):
        _, flags, after = replay(model, trace)
        if not matches(trace, flags, after):
            failed.append(i)
    before, flags, after = replay(model, {"moves": witness})
    target = case["target"]
    paired_states, paired_failures = compare_choices(
        case["model"], model, props, target
    )
    same_obligation = (
        bool(flags)
        and all(flags[:-1])
        and applicable(target, witness[-1], before, flags[-1])
        and obligation_ok(target, witness[-1], before, flags[-1], after)
    )
    return {
        "states": states,
        "attempts": edges,
        "exercised": sorted(exercised),
        "newly_vacuous": vacant,
        "violated": sorted(violations),
        "failed_protections": failed,
        "paired_states": paired_states,
        "paired_preservation_failures": paired_failures,
        "same_witness_obligation_satisfied": same_obligation,
        "success": same_obligation
        and not violations
        and not vacant
        and not failed
        and not paired_failures,
    }


def verify_reported(case, intervention, witness):
    """Verify every strict subset of these concrete edits, including the empty set."""
    try:
        edits = intervention["edits"]
        if not 1 <= len(edits) <= 8:
            raise Unsupported("outside finite audit subset budget")
        _, sites = apply_reported_edits(case["model"], edits)
        props = [case["target"], *case["protected_obligations"]]
        _, _, _, exercised_before = examine_graph(case["model"], props)
        original_before, flags, original_after = replay(
            case["model"], {"moves": witness}
        )
        if (
            not flags
            or not all(flags[:-1])
            or obligation_ok(
                case["target"], witness[-1], original_before, flags[-1], original_after
            )
        ):
            raise ValueError("source trace is not a target violation")
        records = []
        for indices in powerset(list(range(len(edits)))):
            subset = [edits[i] for i in indices]
            checked = inspect_reported_subset(case, subset, witness, exercised_before)
            records.append({"indices": list(indices), **checked})
        minimal = records[-1]["success"] and not any(r["success"] for r in records[:-1])
        return {
            "status": "verified" if minimal else "refuted",
            "sites": sites,
            "subsets": records,
        }
    except (Unsupported, SyntaxError) as exc:
        return {"status": "unsupported", "reason": str(exc)}
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        return {"status": "invalid", "reason": str(exc)}


def audit(case):
    target = case["target"]
    props = [target, *case["protected_obligations"]]
    target_witness = case["witness"]
    records = {}
    for subset in powerset(case["interventions"]):
        model = intervene(case["model"], subset)
        before, flags, after = replay(model, target_witness)
        target_last = target_witness["moves"][-1]
        witnessed = all(flags[:-1]) and not obligation_ok(
            target, target_last, before, flags[-1], after
        )
        nodes, edges, bad = enumerate_graph(model, props)
        failed_traces = []
        for index, trace in enumerate(case["protected_traces"]):
            _, trace_flags, last = replay(model, trace)
            if not matches(trace, trace_flags, last):
                failed_traces.append(index)
        failures = sorted(bad.keys() - {target["id"]})
        if not subset:
            assert matches(target_witness, flags, after) and witnessed
            assert target["id"] in bad and not failed_traces and not failures
        ids = tuple(e["id"] for e in subset)
        records[ids] = {
            "interventions": list(ids),
            "states": nodes,
            "edges": edges,
            "baseline_witness_cleared": not witnessed,
            "target_cleared": target["id"] not in bad,
            "protected_trace_failures": failed_traces,
            "protected_contract_failures": failures,
            "counterexamples": bad,
            "success": not witnessed and not bad and not failed_traces,
        }
    minimal = []
    for ids, row in records.items():
        proper = [p for p in powerset(ids) if len(p) < len(ids)]
        row["proper_subsets_checked"] = [list(p) for p in proper]
        row["minimal"] = row["success"] and not any(
            records[p]["success"] for p in proper
        )
        if row["minimal"]:
            minimal.append(list(ids))
    assert minimal == case["expected_minimal_intervention_sets"], (case["id"], minimal)
    assert len(records) == 2 ** len(case["interventions"])
    return {
        "case": case["id"],
        "minimal": minimal,
        "models_checked": len(records),
        "records": list(records.values()),
    }


def main():
    opts = argparse.ArgumentParser(description=__doc__)
    opts.add_argument("--out", type=Path)
    args = opts.parse_args()
    results = [audit(case) for case in read_cases()]
    output = {
        "case_sha256": CASE_HASH,
        "cases": results,
        "models": sum(r["models_checked"] for r in results),
    }
    if args.out:
        args.out.write_text(json.dumps(output, indent=2) + "\n")
    print(
        json.dumps(
            {
                "verified": len(results),
                "models": output["models"],
                "minimal": {r["case"]: r["minimal"] for r in results},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

"""Independently enumerate the frozen synthetic v1 corpus using benchmarks/oracle.py."""

import argparse
import json
from collections import Counter, defaultdict, deque
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from oracle import Reference, expression


def read_json(path):
    return json.loads(path.read_bytes())


def canonical(value):
    """Keep JSON scalars type-sensitive when comparing values or indexing states."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(actual, expected, description):
    # Evaluator logs must not reveal validation rows, predictions or answer keys.
    require(canonical(actual) == canonical(expected), f"Mismatch in {description}")


def interpreter(model):
    oracle = Reference(model)
    # The reference interpreter's public corpus predates this implicit DSL binding.
    # Synthetic v1 has no parameter or state name that shadows it.
    require("active_player" not in model["state"], "Unsupported state shadowing")
    for action in model["actions"]:
        require(
            "active_player" not in action.get("params", {}),
            "Unsupported parameter shadowing",
        )
    for actor, row in oracle.initial.items():
        row["active_player"] = actor
    return oracle


def enumerate_game(oracle):
    moves = list(oracle.grounded())
    depths = {canonical(oracle.initial): 0}
    frontier = deque([oracle.initial])
    edges = defaultdict(list)
    rejected = 0
    while frontier:
        state = frontier.popleft()
        parent = canonical(state)
        for move in moves:
            successor, allowed = oracle.step(state, move)
            child = canonical(successor)
            if not allowed:
                require(child == parent, "A rejected attempt changed the state")
                rejected += 1
                continue
            edges[parent].append((move, child))
            if child not in depths:
                depths[child] = depths[parent] + 1
                frontier.append(successor)
    return depths, edges, rejected


def terminal(oracle, state):
    condition = oracle.model.get("terminal", False)
    return all(expression(condition, row) for row in state.values())


def observation(oracle, state, actor, allowed, fields):
    result = {}
    for name in fields:
        if name == "accepted":
            result[name] = allowed
        elif name == "terminal":
            result[name] = terminal(oracle, state)
        elif name == "enabled_actions":
            result[name] = sorted(
                {
                    move["action"]
                    for move in oracle.grounded()
                    if oracle.step(state, move)[1]
                }
            )
        else:
            result[name] = state[actor][name]
    return result


def check_scenario(oracle, scenario, result_field):
    moves = scenario["moves"]
    states, decisions = oracle.replay(moves)
    actor = moves[-1]["actor"]
    if result_field == "actual":
        require(all(decisions), "A scenario contains an unexpected rejection")
        before = observation(oracle, states[-2], actor, True, scenario["before"])
        compare(before, scenario["before"], "scenario pre-state")
        if "attempt" in scenario:
            _, allowed = oracle.step(states[-1], scenario["attempt"])
            compare(allowed, scenario["attempt_accepted"], "follow-up attempt")
    expected = scenario[result_field]
    observed = observation(oracle, states[-1], actor, decisions[-1], expected)
    compare(observed, expected, f"scenario {result_field} projection")


def transition_outcome(prop, before, after, move):
    pre_fields = {"pre_" + name: value for name, value in before.items()}
    post_fields = {"post_" + name: value for name, value in after.items()}
    inputs = before | pre_fields | move["params"]
    if not expression(prop.get("when", True), inputs):
        return "excluded"
    values = inputs | after | post_fields | move["params"]
    return "holds" if expression(prop["expect"], values) else "violated"


def reachable_opportunities(oracle, depths, edges, prop):
    """Derive every scope unit from the reachable graph, independently of the key."""
    require(prop["kind"] in {"deadlock", "transition"}, "Unsupported contract kind")
    opportunities = {}
    for parent, distance in depths.items():
        before = json.loads(parent)
        if prop["kind"] == "deadlock":
            if terminal(oracle, before):
                outcome = "excluded"
            else:
                outcome = "holds" if edges[parent] else "violated"
            opportunities[parent, None] = outcome, distance
            continue
        for move, child in edges[parent]:
            if move["action"] == prop["action"]:
                actor = move["actor"]
                outcome = transition_outcome(
                    prop, before[actor], json.loads(child)[actor], move
                )
                opportunities[parent, canonical(move)] = outcome, distance + 1
    return opportunities


def is_legal_exception(oracle, exception, primary, outcome, moves, states):
    """Apply the registered exception treatment to the observed state or edge."""
    treatment = exception["treatment"]
    if treatment == "excluded_by_when":
        return primary and outcome == "excluded"
    if treatment == "excluded_by_when_and_checked_by_companion":
        return outcome == ("excluded" if primary else "holds")
    if treatment == "excluded_terminal":
        row = states[-1][oracle.default]
        projection = exception["scenario"]["actual"]
        return primary and all(
            row[name] == value
            for name, value in projection.items()
            if name in oracle.model["state"]
        )
    if treatment == "included_and_satisfies_disjunct":
        row = states[-2][moves[-1]["actor"]]
        return primary and all(
            row[name] == value
            for name, value in exception["scenario"]["before"].items()
        )
    raise ValueError("Unknown exception treatment")


def check_coverage(oracle, depths, edges, key, prop, totals):
    primary = prop["id"] == key["primary_contract_id"]
    coverage = key["coverage"][prop["id"]]
    by_unit = reachable_opportunities(oracle, depths, edges, prop)
    depths_by_outcome = defaultdict(list)
    represented = set()
    exception_count = 0
    state_property = prop["kind"] == "deadlock"
    compare(
        coverage["unit"],
        "reachable_state" if state_property else "accepted_action_edge",
        "coverage unit",
    )
    for entry in coverage["opportunities"]:
        moves = entry["moves"]
        states, decisions = oracle.replay(moves)
        require(all(decisions), "Unreachable opportunity")
        if state_property:
            unit = canonical(states[-1]), None
        else:
            unit = canonical(states[-2]), canonical(moves[-1])
        require(
            unit in by_unit and unit not in represented,
            "Invalid or repeated coverage unit",
        )
        represented.add(unit)
        outcome, shortest = by_unit[unit]
        compare(entry["outcome"], outcome, "opportunity outcome")
        compare(len(moves), shortest, "shortest path to opportunity")
        depths_by_outcome[outcome].append(shortest)
        exception = is_legal_exception(
            oracle, key["exception"], primary, outcome, moves, states
        )
        compare(entry["legal_exception"], exception, "legal exception")
        exception_count += exception
    require(represented == by_unit.keys(), "Missing reachable coverage units")
    failures = depths_by_outcome["violated"]
    holds = depths_by_outcome["holds"]
    applicable = holds + failures
    excluded = depths_by_outcome["excluded"]
    counts = {
        "scope_count": len(by_unit),
        "applicable_count": len(applicable),
        "excluded_count": len(excluded),
        "violation_count": len(failures),
        "holds_count": len(holds),
        "legal_exception_count": exception_count,
        "vacuous": not applicable,
        "first_applicable_depth": min(applicable, default=None),
    }
    for field, value in counts.items():
        compare(coverage[field], value, field)
    if primary:
        compare(key["label"] == "positive", bool(failures), "case polarity")
        compare(
            key["earliest_violation"]["accepted_move_depth"],
            min(failures, default=None),
            "earliest violation",
        )
    totals.update(
        contracts=1,
        opportunities=len(by_unit),
        applicable=len(applicable),
        excluded=len(excluded),
        violated=len(failures),
        holds=len(holds),
        vacuous=int(not applicable),
        exception_opportunities=exception_count,
    )


def audit_case(model, normal, contract, key, totals):
    oracle = interpreter(model)
    depths, edges, rejected = enumerate_game(oracle)
    totals.update(
        models=1,
        states=len(depths),
        legal=sum(map(len, edges.values())),
        rejected=rejected,
    )
    for scenario in key["protected"]:
        check_scenario(oracle, scenario, "actual")
        check_scenario(normal, scenario, "expected")
        totals["protected"] += 1
    require(
        key["exception"]["scenario"] in key["protected"], "Missing protected exception"
    )
    totals["legal_exception_scenarios"] += 1
    require(
        bool(key["witness"]) == (key["label"] == "positive"),
        "Incorrect witness presence",
    )
    if key["witness"]:
        check_scenario(oracle, key["witness"], "actual")
        check_scenario(normal, key["witness"], "expected")
        totals["positive_witnesses"] += 1
    for prop in contract["properties"]:
        check_coverage(oracle, depths, edges, key, prop, totals)


def check_singleton_cause(normal_model, altered_model, cause_sets):
    """Restore the registered expression and compare the entire pair of documents."""
    require(
        len(cause_sets) == 1 and len(cause_sets[0]) == 1, "Expected one singleton cause"
    )
    pointer = cause_sets[0][0]
    require(pointer.startswith("/actions/"), "Cause outside executable actions")
    restored = deepcopy(altered_model)
    reference_node, changed_node = normal_model, restored
    path = pointer[1:].split("/")
    for component in path[:-1]:
        name = int(component) if isinstance(reference_node, list) else component
        reference_node, changed_node = reference_node[name], changed_node[name]
    leaf = int(path[-1]) if isinstance(reference_node, list) else path[-1]
    require(
        canonical(reference_node[leaf]) != canonical(changed_node[leaf]),
        "Unchanged registered cause",
    )
    changed_node[leaf] = reference_node[leaf]
    compare(restored, normal_model, "single-expression restoration")


def verify_manifest(root):
    manifest = root / "manifest.sha256"
    registered = set()
    for record in manifest.read_text(encoding="utf-8").splitlines():
        digest, filename = record.split("  ")
        path = root / filename
        require(path not in registered, "Duplicate manifest path")
        require(
            path.resolve().is_relative_to(root.resolve()),
            "Manifest path outside the corpus",
        )
        require(
            sha256(path.read_bytes()).hexdigest() == digest, "Manifest digest mismatch"
        )
        registered.add(path)
    actual = {path for path in root.rglob("*") if path.is_file() and path != manifest}
    require(actual == registered, "Manifest file set mismatch")


def audit_corpus(root):
    verify_manifest(root)
    families = defaultdict(dict)
    for case in read_json(root / "splits.json")["cases"]:
        model = read_json(root / case["input"])
        key = read_json(root / case["key"])
        contract = read_json(root / case["contract"])
        family = families[case["family_id"]]
        require(key["label"] not in family, "Repeated class within a family")
        family[key["label"]] = (model, key, contract, case["split"])
    totals = Counter()
    for family in families.values():
        require(set(family) == {"positive", "negative"}, "Incomplete family pair")
        clean_model, clean_key, clean_contract, clean_split = family["negative"]
        changed_model, changed_key, changed_contract, changed_split = family["positive"]
        compare(clean_split, changed_split, "family split")
        compare(clean_contract, changed_contract, "family contract")
        require(
            not clean_key["accepted_cause_sets"], "Cause attached to a normal control"
        )
        check_singleton_cause(
            clean_model, changed_model, changed_key["accepted_cause_sets"]
        )
        totals["singleton_interventions"] += 1
        reference = interpreter(clean_model)
        for model, key, contract, _split in family.values():
            audit_case(model, reference, contract, key, totals)
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "corpus",
        type=Path,
        nargs="?",
        default=Path.cwd(),
        help="Frozen synthetic corpus directory",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.exit(2, "Run this evaluator with Python optimization disabled.\n")
    print(json.dumps(audit_corpus(args.corpus), sort_keys=True))


if __name__ == "__main__":
    main()

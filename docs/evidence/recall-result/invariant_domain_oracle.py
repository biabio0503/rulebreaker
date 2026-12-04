"""Check disjunctive invariant evidence on small paired rules and designer contracts.

An independent interpreter exhausts every action word up to the written depth.
The designated compound symptom is a reachable inventory value excluded by both
alternatives. An earlier status/quantity mismatch alone does not reproduce it.
The same obligation is embedded in A and supplied externally in B. Run --projection
on the revised backend to check the compiler helper against independent truth tables.
"""

import argparse
import hashlib
import itertools
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

import yaml
from permission_cycle_oracle import ROOT, check_trace

sys.path.insert(0, str(ROOT / "benchmarks"))
from oracle import Reference, expression


def formula_check():
    from rulebreak.dsl.expressions import BOOL, INT, parse_expression
    from rulebreak.dsl.invariant_domains import alternative_domains

    atoms = ("x == 0", "1 == x", "y == 1", "x == y", "x < 0", "flag", "not flag")
    rows = [
        {"x": x, "y": y, "flag": flag}
        for x, y, flag in itertools.product((-1, 0, 1), (-1, 0, 1), (False, True))
    ]
    counts = Counter()
    for a, b, c, op in itertools.product(atoms, atoms, atoms, ("and", "or")):
        source = f"({a} {op} {b}) or ({c} and flag)"
        parsed = parse_expression(source, {"x": INT, "y": INT, "flag": BOOL}, BOOL)
        projection = alternative_domains(parsed)
        counts["formulas"] += 1
        counts["nonempty_projections"] += bool(projection)
        for row in rows:
            counts["assignments"] += 1
            if expression(source, row) and projection:
                counts["satisfying_assignments_with_projection"] += 1
                assert all(row[name] in allowed for name, allowed in projection.items())
    return counts


def case(mode, scenario, low, depth):
    high = low + 1
    in_transit = f"transit and {low} == quantity"
    at_home = f"not transit and quantity == {high}"
    clauses = (in_transit, at_home) if low == 1 else (at_home, in_transit)
    invariant = f"({clauses[0]}) or ({clauses[1]})"
    actions = [
        {
            "id": "dispatch",
            "guard": "not transit",
            "effects": [
                {"set": "transit", "value": True},
                {"set": "quantity", "value": low if scenario == "normal" else high},
            ],
        },
        {
            "id": "adjust",
            "guard": "transit",
            "effects": [
                {"set": "quantity", "value": 0 if scenario == "compound" else low}
            ],
        },
    ]
    model = {
        "schema_version": 1,
        "id": "depot",
        "actors": ["operator"],
        "state": {
            "transit": {"type": "bool", "initial": False},
            "quantity": {"type": "int", "min": 0, "max": high, "initial": high},
        },
        "actions": actions,
        "normal_actions": [],
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"log": {"min": 0, "max": 0, "initial": 0}},
    }
    request = {"mode": mode, "bounds": {"depth": depth}}
    if mode == "rules":
        model["invariants"] = [invariant]
    else:
        request["properties"] = [
            {
                "id": "stock",
                "kind": "invariant",
                "expect": invariant,
                "source": "Depot contract",
            }
        ]
    return model, request, invariant


def assess(mode, scenario, low, depth):
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

    model, request, invariant = case(mode, scenario, low, depth)
    oracle = Reference(model)
    expected = False
    expected_any = False
    for n in range(1, depth + 1):
        for word in itertools.product(("dispatch", "adjust"), repeat=n):
            states, decisions = oracle.replay(word)
            if all(decisions) and not expression(invariant, states[-1]["operator"]):
                expected_any = True
                expected |= states[-1]["operator"]["quantity"] not in (low, low + 1)
    result = verify_semantic(
        compile_model(yaml.safe_dump(model)), SemanticRequest.model_validate(request)
    )
    recovered = False
    submitted = []
    for witness in result.findings:
        if witness.certainty != "CONFIRMED":
            continue
        assert witness.kind == "invariant"
        assert witness.basis == ("explicit" if mode == "rules" else "intent")
        assert witness.condition.expect == invariant
        assert witness.source == (
            "invariants[0]" if mode == "rules" else "Depot contract"
        )
        moves = [m.model_dump() for m in witness.moves]
        states, decisions = oracle.replay(moves)
        assert all(decisions) and not expression(invariant, states[-1]["operator"])
        check_trace(witness.trace, states, decisions, oracle)
        recovered |= states[-1]["operator"]["quantity"] not in (low, low + 1)
        submitted.append([m["action"] for m in moves])
    return {
        "mode": mode,
        "scenario": scenario,
        "lower_literal": low,
        "depth": depth,
        "any_violation_expected": expected_any,
        "out_of_domain_expected": expected,
        "out_of_domain_recovered": recovered,
        "submitted": submitted,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, default=ROOT / "backend")
    parser.add_argument("--projection", action="store_true")
    args = parser.parse_args()
    backend = args.backend.resolve()
    sys.path.insert(0, str(backend))
    digest = hashlib.sha256()
    for path in sorted((backend / "rulebreak").rglob("*.py")):
        digest.update(
            str(path.relative_to(backend)).encode() + b"\0" + path.read_bytes()
        )
    start = perf_counter()
    output = {"backend_sha256": digest.hexdigest()}
    if args.projection:
        output["projection"] = formula_check()
    modes = {}
    rows = []
    for mode in ("rules", "intent"):
        counts = Counter(
            dict.fromkeys(
                (
                    "tp",
                    "fp",
                    "fn",
                    "tn",
                    "confirmed_witnesses",
                    "normal_cases",
                    "normal_alarms",
                    "any_violation_expected",
                    "any_violation_recovered",
                ),
                0,
            )
        )
        for scenario, low, depth in itertools.product(
            ("normal", "mismatch_only", "compound"), (1, 3), (1, 2)
        ):
            row = assess(mode, scenario, low, depth)
            rows.append(row)
            key = (row["out_of_domain_expected"], row["out_of_domain_recovered"])
            counts[
                {
                    (True, True): "tp",
                    (True, False): "fn",
                    (False, True): "fp",
                    (False, False): "tn",
                }[key]
            ] += 1
            counts["confirmed_witnesses"] += len(row["submitted"])
            counts["normal_cases"] += scenario == "normal"
            counts["normal_alarms"] += scenario == "normal" and bool(row["submitted"])
            counts["any_violation_expected"] += row["any_violation_expected"]
            counts["any_violation_recovered"] += bool(row["submitted"])
        modes[mode] = counts
    output.update(
        modes=modes, rows=rows, elapsed_seconds=round(perf_counter() - start, 4)
    )
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()

"""Collect actual product outputs first, then grade against the frozen development table."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text())


def collect(cases):
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

    model = compile_model((HERE / "model.json").read_text())
    predictions = {}
    for case in cases:
        request = SemanticRequest.model_validate(
            {
                "mode": "intent",
                "properties": case["contracts"],
                "bounds": {"depth": case.get("depth", 24), "seconds": 3},
            }
        )
        predictions[case["label"]] = verify_semantic(model, request).model_dump(
            mode="json"
        )
    return predictions


def members(rows, name):
    return {value for row in rows for value in row[name]}


def grade(cases, predictions):
    model = read("model.json")
    actions = {action["id"] for action in model["actions"]}
    variables = model["state"].keys() | model["contribution"].keys() | {"reward"}
    tests = {}
    differences = []

    def check(metric, case_key, got, want):
        if isinstance(got, set):
            got, want = sorted(got), sorted(want)
        matches = got == want
        row = tests.setdefault(metric, {"correct": 0, "total": 0})
        row["correct"] += int(matches)
        row["total"] += 1
        if not matches:
            differences.append(
                {"metric": metric, "case": case_key, "actual": got, "expected": want}
            )

    for case in cases:
        label = case["label"]
        report = predictions[label]["contract_coverage"]
        static = report["static"]
        specs = static["duties"]
        dynamic = report["dynamic"]
        expected = case["expected"]
        duties = {entry["id"] for entry in expected}
        check("duty_ids", label, set(dynamic) & set(specs), duties)
        for k in expected:
            name, ref = k["id"], label + "/" + k["id"]
            row, shape = dynamic[name], specs[name]
            for key, payload in (
                ("direct", "direct_actions"),
                ("reads", "read_variables"),
                ("constraints", "constraint_variables"),
            ):
                check("static_" + key, ref, shape[payload], k[key])
            counts = [
                row[x]
                for x in (
                    "opportunities",
                    "antecedent_true",
                    "applications",
                    "checks",
                    "violations",
                )
            ]
            check("dynamic_counts", ref, counts, k["counts"])
            check("status", ref, row["status"], k["status"])
            if k["status"] in ("vacuous", "not_reached_within_bounds", "exercised"):
                check("status_" + k["status"], ref, row["status"], k["status"])
            check(
                "checked_actions_per_duty",
                ref,
                set(row["checked_actions"]) & actions,
                k["verified_actions"],
            )
            check(
                "checked_variables_per_duty",
                ref,
                set(row["checked_variables"]) & variables,
                k["verified_variables"],
            )

        checked_a, checked_v = (
            members(expected, key) for key in ("verified_actions", "verified_variables")
        )
        static_a, static_v = (
            members(specs.values(), key)
            for key in ("assertion_actions", "constraint_variables")
        )
        dynamic_a, dynamic_v = (
            members(dynamic.values(), key)
            for key in ("checked_actions", "checked_variables")
        )
        for mode, covered, gaps in (
            (
                "static",
                (static_a & actions, static_v & variables),
                (actions - static_a, variables - static_v),
            ),
            (
                "dynamic",
                (dynamic_a & actions, dynamic_v & variables),
                (actions - dynamic_a, variables - dynamic_v),
            ),
            (
                "combined",
                (set(report["verified_actions"]), set(report["verified_variables"])),
                (
                    set(report["additional_contract_actions"]),
                    set(report["additional_contract_variables"]),
                ),
            ),
        ):
            check(
                mode + "_exercised_regions",
                label,
                list(map(sorted, covered)),
                [sorted(checked_a), sorted(checked_v)],
            )
            check(
                mode + "_additional_regions",
                label,
                list(map(sorted, gaps)),
                [case["additional_actions"], case["additional_vars"]],
            )
        check(
            "unverified_regions",
            label,
            [report["unverified_actions"], report["unverified_variables"]],
            [sorted(actions - checked_a), sorted(variables - checked_v)],
        )
        check(
            "unapplied",
            label,
            report["unapplied_contracts"],
            sorted(k["id"] for k in expected if k["counts"][2] == 0),
        )
        check(
            "no_false_confirmed",
            label,
            predictions[label]["status"] == "CONFIRMED",
            any(k["status"] == "violated" for k in expected),
        )
        if any(
            k["status"] in {"vacuous", "incomplete", "not_reached_within_bounds"}
            for k in expected
        ):
            check(
                "no_false_proven",
                label,
                predictions[label]["status"] == "PROVEN",
                False,
            )
        if "depth" in case:
            check(
                "limited_contracts", label, report["limited_contracts"], sorted(duties)
            )
        for want, key in (
            ("duplicates", "duplicate_candidates"),
            ("conflicts", "conflict_candidates"),
        ):
            check(
                key,
                label,
                sorted(sorted(pair) for pair in static[key]),
                case.get(want, []),
            )
    return {"cases": len(cases), "metrics": tests, "differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("collect", "grade"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for line in (HERE / "protocol.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest
    cases = read("cases.json")
    if args.stage == "collect":
        data = json.dumps(collect(cases), sort_keys=True).encode()
        with args.output.open("xb") as dest:
            dest.write(gzip.compress(data, mtime=0))
    else:
        result = grade(cases, json.loads(gzip.decompress(args.output.read_bytes())))
        print(json.dumps(result, indent=2))
        diagnostic = {"static_exercised_regions", "dynamic_additional_regions"}
        raise SystemExit(
            any(d["metric"] not in diagnostic for d in result["differences"])
        )


if __name__ == "__main__":
    main()

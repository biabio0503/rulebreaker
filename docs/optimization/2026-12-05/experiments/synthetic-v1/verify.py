"""Verify the frozen evaluation package and optionally type-check the public DSL."""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / name).read_bytes())


def digest(name):
    return sha256((ROOT / name).read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_pointer(document, pointer):
    node = document
    for step in pointer[1:].split("/"):
        node = node[int(step)] if isinstance(node, list) else node[step]
    return node


def check_moves(moves, model, actions):
    for move in moves:
        action = actions[move["action"]]
        check(move["actor"] in model["actors"], "invalid actor")
        check(set(move["params"]) == set(action.get("params", {})), "parameter names")
        for name, value in move["params"].items():
            domain = action["params"][name]
            if domain["type"] == "enum":
                check(value in domain["values"], "enum parameter")
            elif domain["type"] == "int":
                check(
                    type(value) is int and domain["min"] <= value <= domain["max"],
                    "integer parameter",
                )
            else:
                check(type(value) is bool, "boolean parameter")


def check_ledger(entry, model, actions):
    ledger = entry["opportunities"]
    counts = Counter(row["outcome"] for row in ledger)
    check(set(counts) <= {"violated", "excluded", "holds"}, "invalid outcome")
    check(len(ledger) == entry["scope_count"], "scope count")
    check(counts["excluded"] == entry["excluded_count"], "excluded count")
    check(counts["violated"] == entry["violation_count"], "violation count")
    check(counts["holds"] == entry["holds_count"], "holds count")
    check(
        counts["holds"] + counts["violated"] == entry["applicable_count"],
        "applicable count",
    )
    check(
        sum(row["legal_exception"] for row in ledger) == entry["legal_exception_count"],
        "exception count",
    )
    depths = []
    traces = set()
    for row in ledger:
        moves = row["moves"]
        check_moves(moves, model, actions)
        trace = json.dumps(moves, sort_keys=True)
        check(trace not in traces, "duplicate coverage opportunity")
        traces.add(trace)
        if row["outcome"] != "excluded":
            depths.append(len(moves))
    check(entry["vacuous"] == (not depths), "vacuity")
    check(
        entry["first_applicable_depth"] == min(depths, default=None),
        "first applicable depth",
    )


def verify_case(row, compile_dsl, private_ids):
    files = ("input", "contract", "key")
    check(
        all(digest(row[k]) == row["sha256"][k] for k in files), "case digest mismatch"
    )
    model, contract, key = [read(row[k]) for k in files]
    props = contract["properties"]
    source = (ROOT / row["input"]).read_text(encoding="utf-8")
    check(key["case_id"] == row["case_id"], "external case ID mismatch")
    check(model["id"] == "arena" and model["id"] != key["case_id"], "product model ID")
    check(
        all(identifier not in source for identifier in private_ids),
        "private identifier in input",
    )
    check(
        set(model)
        == {
            "schema_version",
            "id",
            "actors",
            "state",
            "reward",
            "contribution",
            "actions",
            "normal_actions",
            "terminal",
        },
        "unexpected model metadata",
    )
    check(
        model["normal_actions"] == [action["id"] for action in model["actions"]],
        "annotated action subset",
    )
    for action in model["actions"]:
        check(
            set(action) <= {"id", "guard", "effects", "params", "actors"},
            "unexpected action metadata",
        )
    check(
        key["family_id"] == row["family_id"] and key["split"] == row["split"],
        "family mismatch",
    )
    check("obligations" not in model and "invariants" not in model, "embedded intent")
    check(key["primary_contract_id"] == props[0]["id"], "primary contract ID")
    check({p["id"] for p in props} == key["coverage"].keys(), "contract coverage")
    actions = {a["id"]: a for a in model["actions"]}
    for entry in key["coverage"].values():
        check_ledger(entry, model, actions)
    check(
        key["protected"] and key["exception"]["scenario"] in key["protected"],
        "protected exception",
    )
    for scenario in key["protected"]:
        check_moves(scenario["moves"], model, actions)
        check(scenario["expected"] == scenario["actual"], "protected observation")
    positive = key["label"] == "positive"
    check(key["label"] in {"positive", "negative"}, "label")
    primary = key["coverage"][props[0]["id"]]
    check(positive == bool(primary["violation_count"]), "primary polarity")
    check(not primary["vacuous"], "primary contract vacuous")
    check(
        bool(key["witness"]) == positive == bool(key["accepted_cause_sets"]),
        "witness or source cause",
    )
    for alternative in key["accepted_cause_sets"]:
        check(bool(alternative), "empty cause alternative")
        for pointer in alternative:
            check(pointer.startswith("/actions/"), "cause pointer scope")
            read_pointer(model, pointer)
    if positive:
        witness = key["witness"]
        check_moves(witness["moves"], model, actions)
        check(witness["actual"] != witness["expected"], "identical target observations")
        violations = [
            r["moves"] for r in primary["opportunities"] if r["outcome"] == "violated"
        ]
        depth = key["earliest_violation"]["accepted_move_depth"]
        check(
            witness["moves"] in violations and len(witness["moves"]) == depth,
            "unmatched target witness",
        )
        check(depth == min(map(len, violations)), "earliest violation")
    else:
        check(
            key["earliest_violation"]["accepted_move_depth"] is None, "violation depth"
        )
    if compile_dsl:
        from rulebreak.dsl.compiler import compile_model

        compile_model(source)
        compile_model(json.dumps({**model, "obligations": props}))
    return key["label"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "validation", "all"], default="dev")
    parser.add_argument("--compile", action="store_true")
    args = parser.parse_args()
    rows = read("splits.json")["cases"]
    selected = [r for r in rows if args.split in {"all", r["split"]}]
    check(len({r["case_id"] for r in rows}) == len(rows), "duplicate ID")
    by_family = defaultdict(set)
    for r in rows:
        by_family[r["family_id"]].add(
            (r["split"], r["contract"], r["sha256"]["contract"])
        )
    check(
        all(len(v) == 1 for v in by_family.values()),
        "family leakage or contract divergence",
    )
    private_ids = {r[k] for r in rows for k in ("case_id", "family_id")}
    labels = defaultdict(list)
    for row in selected:
        labels[row["family_id"]].append(verify_case(row, args.compile, private_ids))
    check(
        all(sorted(v) == ["negative", "positive"] for v in labels.values()),
        "family class balance",
    )
    if args.split == "all":
        grouped = {
            field: {r[field] for r in rows} for field in ["input", "key", "contract"]
        }
        groups = {
            "inputs": grouped["input"],
            "keys": grouped["key"],
            "contracts": grouped["contract"],
            "split": {"splits.json"},
        }
        metadata = read("digests.json")["groups"]
        for group, files in groups.items():
            stream = "".join(
                digest(name) + "  " + name + "\n" for name in sorted(files)
            )
            check(
                metadata[group]["sha256"] == sha256(stream.encode()).hexdigest(),
                "group digest",
            )
            check(metadata[group]["file_count"] == len(files), "group size")
    print(
        f"verified {len(selected)} cases / {len(labels)} families / {2 * len(selected) if args.compile else 0} compiler calls"
    )


if __name__ == "__main__":
    main()

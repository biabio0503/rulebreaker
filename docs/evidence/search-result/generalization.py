"""Public development game. Run from the repository root with .venv/bin/python."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Variant:
    names: bool = False
    actions: bool = False
    reverse: bool = False
    stamp_first: bool = False
    signed: bool = False
    seats: int = 2
    amount: int = 1
    extra: bool = False


BASE = Variant()
VARIANTS = {
    "original": BASE,
    "rename_fields": replace(BASE, names=True),
    "rename_actions_and_duty": replace(BASE, actions=True),
    "reverse_declarations": replace(BASE, reverse=True),
    "different_play_order": replace(BASE, stamp_first=True),
    "initial_signature": replace(BASE, signed=True),
    "three_seats": replace(BASE, seats=3),
    "four_seats": replace(BASE, seats=4),
    "larger_transfer": replace(BASE, amount=4),
    "extra_approval": replace(BASE, extra=True),
    "combined": Variant(True, True, True, True, False, 4, 3, True),
}


def warehouse(v, emergency, faulty):
    fields = ["marked", "stamped", "packed", "cleared", "spent", "urgent", "paid"]
    verbs = ["sign", "stamp", "pack", "clear", "release", "emergency_release"]
    mark, stamp, pack, clear, done, urgent, paid = (
        ["tag", "seal", "ready", "checked", "closed", "relief", "stock"]
        if v.names
        else fields
    )
    sign, seal, store, review, issue, rescue = (
        ["reserve", "record", "bind", "endorse", "publish", "relieve"]
        if v.actions
        else verbs
    )
    actors = ["fern", "oak", "ash", "elm"][: v.seats]
    flags = {mark: v.signed, stamp: False, pack: False, done: False, urgent: emergency}
    if v.extra:
        flags[clear] = False
    state = {
        k: {"type": "bool", "initial": value, "scope": "shared"}
        for k, value in flags.items()
    }
    state[paid] = {"type": "int", "min": 0, "max": 30, "initial": 2, "scope": "shared"}

    def action(name, seat, guard, *writes):
        return {
            "id": name,
            "actors": [actors[seat % len(actors)]],
            "guard": guard,
            "effects": [{"set": k, "value": value} for k, value in writes],
        }

    # Two players must corroborate, then a packing move consumes both signatures.
    # In the alternate play order the stamp must precede the signature.
    actions = [
        action(
            sign,
            0,
            f"not {mark}" + (f" and {stamp}" if v.stamp_first else ""),
            (mark, True),
        ),
        action(
            seal,
            1,
            f"not {stamp}" + ("" if v.stamp_first else f" and {mark}"),
            (stamp, True),
        ),
        action(store, 2, f"{mark} and {stamp} and not {pack}", (pack, True)),
    ]
    gate = pack
    if v.extra:
        actions.append(action(review, 3, f"{pack} and not {clear}", (clear, True)))
        gate = clear
    actions.extend(
        [
            action(
                issue,
                -1,
                f"{gate} and not {urgent}",
                (done, True),
                (paid, f"{paid}+{v.amount * (2 if faulty else 1)}"),
            ),
            action(
                rescue,
                -1,
                f"{gate} and {urgent}",
                (done, True),
                (paid, f"{paid}+{2 * v.amount}"),
            ),
        ]
    )
    if v.reverse:
        state = dict(reversed(state.items()))
        actors = actors[::-1]
        actions.reverse()
        for entry in actions:
            entry["effects"].reverse()
    prop = {
        "kind": "invariant",
        "id": "settlement" if not v.actions else "balance",
        "expect": f"not {done} or ({urgent} and {paid} == {2 + 2 * v.amount}) or (not {urgent} and {paid} == {2 + v.amount})",
    }
    model = {
        "schema_version": 1,
        "id": "public-warehouse",
        "actors": actors,
        "state": state,
        "reward": {"min": 0, "max": 1, "initial": 0},
        "contribution": {"orders": {"min": 0, "max": 1, "initial": 0}},
        "actions": actions,
        "terminal": done,
        "normal_actions": [],
    }
    return model, prop, paid, done, issue


def legal_leaves(oracle, current):
    # Each accepted move irreversibly changes a stage or ends the game.
    children = [
        child
        for m in oracle.grounded()
        for child, ok in [oracle.step(current, m)]
        if ok
    ]
    if not children:
        return [current]
    return [leaf for child in children for leaf in legal_leaves(oracle, child)]


def audit():
    from oracle import Reference
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

    counts = Counter()
    rows = []
    digest = hashlib.sha256()
    for label, variant in VARIANTS.items():
        for case in ("clean", "ordinary_double", "authorized_double"):
            emergency = case == "authorized_double"
            raw, duty, paid, done, issue = warehouse(
                variant, emergency, case != "clean"
            )
            normal = warehouse(variant, emergency, False)[0]
            co, ro = Reference(raw), Reference(normal)
            actor = raw["actors"][0]
            leaves = legal_leaves(co, co.initial)
            assert leaves and all(leaf[actor][done] is True for leaf in leaves)
            expected = 2 + variant.amount * (2 if emergency else 1)
            wrong = any(leaf[actor][paid] != expected for leaf in leaves)
            assert wrong == (case == "ordinary_double")
            for mode in ("rules", "intent", "reference"):
                options = {
                    "mode": mode,
                    "bounds": {
                        "depth": 24,
                        "states": 12000,
                        "transitions": 100000,
                        "seconds": 3.0,
                    },
                }
                cc = raw
                if mode == "rules":
                    cc = raw | {"obligations": [duty]}
                elif mode == "intent":
                    options["properties"] = [duty]
                else:
                    options["reference_policy"] = {"required": [f"state.{paid}"]}
                sources = [yaml.safe_dump(doc, sort_keys=False) for doc in (cc, normal)]
                digest.update(json.dumps([options, *sources], sort_keys=True).encode())
                report = verify_semantic(
                    compile_model(sources[0]),
                    SemanticRequest.model_validate(options),
                    reference=compile_model(sources[1])
                    if mode == "reference"
                    else None,
                )
                assert report.status == ("CONFIRMED" if wrong else "PROVEN"), (
                    label,
                    mode,
                    case,
                    report.status,
                    report.reason,
                )
                assert bool(report.findings) == wrong
                for witness in report.findings:
                    word = [m.model_dump() for m in witness.moves]
                    states, ok = co.replay(word)
                    base, accepted = ro.replay(word)
                    assert all(ok) and all(accepted)
                    assert len(word) == 4 + int(variant.extra) - int(variant.signed)
                    assert word[-1]["action"] == issue
                    assert len({m["actor"] for m in word}) >= 2
                    assert states[-1][actor][paid] != expected == base[-1][actor][paid]
                    assert all(not s[actor][done] for s in states[:-1])
                    assert witness.certainty == "CONFIRMED"
                    assert witness.first_violation_step == len(word)
                    if mode == "reference":
                        assert (witness.expected, witness.actual) == (
                            expected,
                            states[-1][actor][paid],
                        )
                        index = next(
                            i for i, a in enumerate(cc["actions"]) if a["id"] == issue
                        )
                        effect = next(
                            i
                            for i, e in enumerate(cc["actions"][index]["effects"])
                            if e["set"] == paid
                        )
                        assert [
                            [p.path for p in group]
                            for group in witness.counterfactual_causes
                        ] == [[["actions", index, "effects", effect, "value"]]]
                        counts["counterfactual_causes"] += 1
                    else:
                        assert witness.expected is True and witness.actual is False
                    counts["independent_witness_replays"] += 1
                counts[f"{mode}_{case}"] += 1
                rows.append(
                    [
                        label,
                        case,
                        mode,
                        report.status,
                        len(report.findings),
                        len(report.witness.moves) if wrong else None,
                    ]
                )
    return {
        "input_sha256": digest.hexdigest(),
        "models": 3 * len(VARIANTS),
        "checks": len(rows),
        "counts": counts,
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, default=Path("backend"))
    args = parser.parse_args()
    sys.path[:0] = [str(args.backend.resolve()), str(Path("benchmarks").resolve())]
    print(json.dumps(audit(), indent=2))

"""Independent compound-gate and repeated-transition challenges using the trace API.

Use --backend to test a current or previously extracted backend tree. Only the
model, request, action sequence and queried property cross into the worker.
"""

import argparse
import hashlib
import itertools
import json
import runpy
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]


def capture(backend):
    fence = runpy.run_path(str(ROOT / "benchmarks/worker.py"))["restrict_reads"]
    sys.path.insert(0, str(backend))
    fence(backend)
    from rulebreak.api import detection_result
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine
    from rulebreak.verify.board_types import BoardMove
    from rulebreak.verify.semantic_v2 import SemanticRequest, semantic_trace_findings

    for text in sys.stdin:
        query = json.loads(text)
        candidate = compile_model(query["candidate"])
        request = SemanticRequest.model_validate(query["request"])
        ms = [BoardMove(actor="seat", action=m) for m in query["moves"]]
        results = semantic_trace_findings(
            candidate,
            request,
            ms,
            property_id=query["property"],
            reference=compile_model(query["reference"])
            if "reference" in query
            else None,
        )
        answers = []
        for w in results:
            if hasattr(w, "first_violation_step"):
                step = w.first_violation_step
            else:
                step = detection_result.violation_step(Engine(candidate), w)
            answers.append(
                {
                    "first": step,
                    "expected": w.expected,
                    "actual": w.actual,
                    "actor": w.actor,
                    "moves": [m.action for m in w.moves],
                    "observed": w.observed,
                    "causes": [p.path for p in w.causes],
                    "alternatives": [
                        [p.path for p in g]
                        for g in getattr(w, "counterfactual_causes", [])
                    ],
                }
            )
        print(json.dumps(answers), flush=True)


def board(fields, actions):
    return yaml.safe_dump(
        {
            "schema_version": 1,
            "id": "ballot",
            "actors": ["seat"],
            "state": fields,
            "reward": {"min": 0, "max": 5, "initial": 0},
            "contribution": {"votes": {"min": 0, "max": 10, "initial": 0}},
            "actions": actions,
            "normal_actions": [],
        },
        sort_keys=False,
    )


def position(bits, formula):
    return board(
        {
            f: {"type": "bool", "initial": False, "scope": "shared"}
            for f in ("a", "b", "c", "cloth", "proof")
        },
        [
            {
                "id": "vote",
                "effects": [
                    {"set": f, "value": v}
                    for f, v in zip(("a", "b", "c", "cloth"), bits, strict=True)
                ],
            },
            {"id": "seal", "effects": [{"set": "proof", "value": formula}]},
            {"id": "seat_entry", "guard": "proof", "effects": []},
        ],
    )


def scenarios():
    contrast = ("a != b", "(a or b) and (not c)", "(a and b) or (b and c) or (c and a)")
    for formula in contrast:
        zero = (False,) * 4
        for bits in itertools.product((False, True), repeat=3):
            # The fourth edit always changes a printed flag unobserved by the gate.
            yield (
                "gate",
                {
                    "candidate": position((*bits, True), formula),
                    "reference": position(zero, formula),
                    "moves": ["vote", "seal", "seat_entry"],
                    "property": "permission",
                    "request": {
                        "mode": "reference",
                        "reference_policy": {"required": ["permission"]},
                    },
                },
            )
    for amount, threshold, length in itertools.product((1, 2), (1, 3), (1, 3, 5)):
        yield (
            "duty",
            {
                "candidate": board(
                    {"count": {"type": "int", "min": 0, "max": 10, "initial": 0}},
                    [
                        {
                            "id": "count_vote",
                            "effects": [{"set": "count", "value": f"count+{amount}"}],
                        },
                    ],
                ),
                "moves": ["count_vote"] * length,
                "property": "quota",
                "request": {
                    "mode": "intent",
                    "properties": [
                        {
                            "kind": "transition",
                            "action": "count_vote",
                            "id": "quota",
                            "expect": f"post_count <= {threshold}",
                        }
                    ],
                },
            },
        )


def audit(backend):
    sys.path.insert(0, str(ROOT / "benchmarks"))
    from oracle import Reference, expression

    batches = list(scenarios())
    data = "".join(json.dumps(q) + "\n" for _, q in batches)
    report = subprocess.run(
        [sys.executable, "-I", "-B", __file__, "--worker", "--backend", str(backend)],
        input=data,
        check=True,
        capture_output=True,
        text=True,
    )
    totals = Counter()
    for (label, q), text in zip(batches, report.stdout.splitlines(), strict=True):
        response = json.loads(text)
        word = q["moves"]
        model = yaml.safe_load(q["candidate"])
        states, ok = Reference(model).replay(word)
        if label == "gate":
            _, normal = Reference(yaml.safe_load(q["reference"])).replay(word)
            is_defect = normal[-1] != ok[-1]
            expect, actual = normal[-1], ok[-1]
            groups = []
            for size in range(5):
                for restored in itertools.combinations(range(4), size):
                    if any(set(g) <= set(restored) for g in groups):
                        continue
                    hybrid = yaml.safe_load(q["candidate"])
                    for i in restored:
                        hybrid["actions"][0]["effects"][i]["value"] = False
                    if Reference(hybrid).replay(word)[1][-1] == normal[-1]:
                        groups.append(restored)
            desired = {
                frozenset(("actions", 0, "effects", i, "value") for i in g)
                for g in groups
            }
            first = len(word)
        else:
            expr = q["request"]["properties"][0]["expect"]
            values = [
                expression(expr, {"post_count": s["seat"]["count"]}) for s in states[1:]
            ]
            expect, actual = True, values[-1]
            is_defect = not actual
            first = next((i for i, valid in enumerate(values, 1) if not valid), None)
        totals[f"{label}_positive" if is_defect else f"{label}_negative"] += 1
        if not is_defect:
            totals[f"{label}_quiet"] += not response
            continue
        totals[f"{label}_detected"] += len(response) == 1
        if len(response) != 1:
            continue
        w = response[0]
        totals[f"{label}_observed_occurrence"] += (
            w["actor"] == "seat"
            and w["moves"] == word
            and w["expected"] is expect
            and w["actual"] is actual
            and w["first"] == first
            and (
                label != "duty"
                or w["observed"].get("post_count") == states[-1]["seat"]["count"]
            )
        )
        if label == "gate":
            verified = {frozenset(map(tuple, g)) for g in w["alternatives"]}
            asserted = set(map(tuple, w["causes"]))
            totals["gate_candidates_match_union"] += asserted == set.union(
                set(), *desired
            )
            totals["gate_exact_minimal_alternatives"] += verified == desired
            totals["gate_multiple_alternatives"] += len(desired) > 1
            totals["gate_joint_required"] += any(len(s) > 1 for s in desired)
    digest = hashlib.sha256()
    for path in sorted((backend / "rulebreak").rglob("*.py")):
        digest.update(
            str(path.relative_to(backend)).encode() + b"\0" + path.read_bytes()
        )
    return {
        "input_sha256": hashlib.sha256(data.encode()).hexdigest(),
        "backend_sha256": digest.hexdigest(),
        "scope": "24 supplied start/copy/decision words and 12 repeated action words",
        "counts": totals,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", type=Path, default=ROOT / "backend")
    p.add_argument("--worker", action="store_true")
    args = p.parse_args()
    if args.worker:
        capture(args.backend.resolve())
    else:
        print(json.dumps(audit(args.backend.resolve()), indent=2, sort_keys=True))

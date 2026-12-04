"""Independent, paired test of evidence selection at a reversible permission divergence.

Run with the project Python. Pass --backend /path/to/backend for a different
revision. The fixed observation is a required permission difference whose final,
accepted move restores that edition's entire initial position after leaving it.
Only the measured analyzer receives the compiled models. Ground truth enumerates
all words directly against the independent board oracle.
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

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "benchmarks"))
from oracle import Reference


def document(permitted, ledger, actor):
    advance = [{"set": "level", "value": 1}]
    if ledger:
        advance.append({"add_contribution": "visits", "value": 1})
    return {
        "schema_version": 1,
        "id": "position",
        "actors": [actor],
        "state": {"level": {"type": "int", "min": 0, "max": 1, "initial": 0}},
        "reward": {"min": 0, "max": 4, "initial": 0},
        "contribution": {"visits": {"min": 0, "max": 10, "initial": 0}},
        "normal_actions": [],
        "actions": [
            {"id": "advance", "guard": "level == 0", "effects": advance},
            {
                "id": "toggle",
                "guard": permitted,
                "effects": [{"set": "level", "value": "1 - level"}],
            },
        ],
    }


def forbidden_return(states, decisions, ref_states, ref_decisions):
    if not all(decisions[:-1]) or not all(ref_decisions[:-1]):
        return False
    if decisions[-1] == ref_decisions[-1]:
        return False
    admitted = states if decisions[-1] else ref_states
    return admitted[0] == admitted[-1] and admitted[-2] != admitted[-1]


def check_trace(witness, states, decisions, oracle):
    assert len(witness) == len(decisions)
    for i, (frame, allowed) in enumerate(zip(witness, decisions, strict=True)):
        assert frame.allowed is allowed
        assert frame.reason == ("ALLOWED" if allowed else "GUARD_FALSE")
        for view, position in ((frame.before, states[i]), (frame.after, states[i + 1])):
            assert set(view) == set(position)
            for actor, values in position.items():
                item = view[actor]
                assert item.state == {k: values[k] for k in oracle.model["state"]}
                assert item.contribution == {
                    k: values[k] for k in oracle.model["contribution"]
                }
                assert item.reward == values["reward"] and not item.terminal
                assert item.outcome is None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, default=ROOT / "backend")
    args = parser.parse_args()
    backend = args.backend.resolve()
    sys.path.insert(0, str(backend))
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.verify.semantic_v2 import SemanticRequest, verify_semantic

    digest = hashlib.sha256()
    for path in sorted((backend / "rulebreak").rglob("*.py")):
        digest.update(
            str(path.relative_to(backend)).encode() + b"\0" + path.read_bytes()
        )
    counts = Counter(dict.fromkeys(["tp", "fp", "fn", "tn", "confirmed_traces"], 0))
    rows = []
    started = perf_counter()
    for reverse, ledger, required, depth, actor in itertools.product(
        (False, True), (False, True), (False, True), (1, 2), ("west", "east")
    ):
        left = document(not reverse, ledger, actor)
        right = document(reverse, ledger, actor)
        refc, refr = Reference(left), Reference(right)
        policy = {("required" if required else "allowed"): ["permission"]}
        request = SemanticRequest.model_validate(
            {
                "mode": "reference",
                "bounds": {"depth": depth},
                "reference_policy": policy,
            }
        )
        result = verify_semantic(
            compile_model(yaml.safe_dump(left)),
            request,
            reference=compile_model(yaml.safe_dump(right)),
        )
        found = False
        confirmed = []
        for witness in result.findings:
            if witness.certainty != "CONFIRMED":
                continue
            assert witness.kind == "permission" and required
            moves = [m.model_dump() for m in witness.moves]
            assert moves == [m.model_dump() for m in witness.reference_moves]
            states, decisions = refc.replay(moves)
            ref_states, ref_decisions = refr.replay(moves)
            assert all(decisions[:-1]) and all(ref_decisions[:-1])
            assert decisions[-1] != ref_decisions[-1]
            assert (
                decisions[-1] is witness.actual
                and ref_decisions[-1] is witness.expected
            )
            check_trace(witness.trace, states, decisions, refc)
            check_trace(witness.reference_trace, ref_states, ref_decisions, refr)
            found |= forbidden_return(states, decisions, ref_states, ref_decisions)
            counts["confirmed_traces"] += 1
            confirmed.append([m["action"] for m in moves])
        expected = any(
            required and forbidden_return(*refc.replay(word), *refr.replay(word))
            for length in range(1, depth + 1)
            for word in itertools.product(("advance", "toggle"), repeat=length)
        )
        counts[
            {
                (True, True): "tp",
                (True, False): "fp",
                (False, True): "fn",
                (False, False): "tn",
            }[found, expected]
        ] += 1
        rows.append(
            {
                "reverse": reverse,
                "ledger": ledger,
                "required": required,
                "depth": depth,
                "actor": actor,
                "expected_return": expected,
                "submitted_return": found,
                "confirmed_paths": confirmed,
            }
        )
    print(
        json.dumps(
            {
                "backend_sha256": digest.hexdigest(),
                "elapsed_seconds": round(perf_counter() - started, 4),
                "counts": counts,
                "rows": rows,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

"""Replay two synthetic findings against the exact original and corrected Git revisions."""

import argparse
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REVISIONS = (
    "dbb731a42da173d75561933e4381b2dcb2d0b681",
    "ffd8482b99a39e62f72d5e3f2142380e172f4d21",
)


def measure() -> dict:
    import yaml
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.engine import Engine, Move
    from rulebreak.patch.board import repair_board
    from rulebreak.search import Bounds, run_hunt
    from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board

    # Same independently specified rack/dock shipment used to find the counterexample.
    raw = {
        "schema_version": 1,
        "id": "ship",
        "actors": ["pilot"],
        "state": {
            "rack": {"type": "int", "min": 0, "max": 3, "initial": 2},
            "dock": {"type": "int", "min": 0, "max": 3, "initial": 0},
            "lamp": {"type": "bool", "initial": False},
        },
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"plays": {"min": 0, "max": 0, "initial": 0}},
        "actions": [
            {
                "id": "dispatch",
                "params": {"ship": {"type": "bool", "initial": False}},
                "guard": "rack > 0",
                "effects": [
                    {"set": "rack", "value": "rack - 1", "if": "ship"},
                    {"set": "lamp", "value": "not lamp"},
                ],
            },
            {
                "id": "manual",
                "guard": "rack > 0",
                "effects": [
                    {"set": "rack", "value": "rack - 1"},
                    {"set": "dock", "value": "dock + 1"},
                ],
            },
        ],
        "terminal": "dock == 2",
        "normal_actions": ["dispatch", "manual"],
        "invariants": ["rack + dock == 2"],
    }
    model = compile_model(yaml.safe_dump(raw))
    engine = Engine(model)
    hunt = run_hunt(engine, Bounds(depth=6, max_states=1000))
    repairs = repair_board(model, hunt)
    candidates = []
    for c in repairs.candidates:
        fixed = Engine(compile_model(c.source))
        outcomes = []
        for send in (False, True):
            step = fixed.step(
                fixed.initial, Move("pilot", "dispatch", (("ship", send),))
            )
            outcomes.append(
                {
                    "ship": send,
                    "allowed": step.allowed,
                    "state": fixed.snapshot(step.after, "pilot")["state"],
                }
            )
        candidates.append(
            {
                "sha256": c.digest,
                "edit": list(c.edit.path),
                "outcomes": outcomes,
                "collapsed": outcomes[0]["state"] == outcomes[1]["state"],
            }
        )

    raw["state"]["step_reason"] = {"type": "bool", "initial": True}
    raw["actions"][0]["effects"].append({"set": "step_reason", "value": False})
    checked = compile_model(yaml.safe_dump(raw))
    prop = BoardRequest.model_validate(
        {
            "mode": "intent",
            "properties": [
                {
                    "id": "lamp_on",
                    "kind": "transition",
                    "action": "dispatch",
                    "expect": "step_reason",
                }
            ],
        }
    )
    report = verify_board(checked, prop)
    w = report.witness
    assert report.status == "CONFIRMED" and w is not None
    return {
        "shipment_model": model.digest,
        "intent_model": checked.digest,
        "search_status": hunt.status,
        "repair_status": repairs.status,
        "repairs": candidates,
        "intent_status": report.status,
        "intent_observed": w.observed,
        "intent_moves": [m.model_dump() for m in w.moves],
        "witness_replayed": replay_board_witness(checked, prop, w),
    }


def compare(output: Path) -> None:
    records = {}
    for revision in REVISIONS:
        with tempfile.TemporaryDirectory(prefix="rulebreak-synthetic-review-") as temp:
            tree = Path(temp).resolve()
            selected = subprocess.check_output(
                ["git", "archive", revision, "--", "backend"], cwd=ROOT
            )
            with tarfile.open(fileobj=io.BytesIO(selected)) as source:
                source.extractall(tree, filter="data")
            archived = tree / "backend"
            env = dict(
                os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(archived)
            )
            source_path = subprocess.check_output(
                [
                    sys.executable,
                    "-c",
                    "import rulebreak.dsl.compiler as c; print(c.__file__)",
                ],
                cwd=tree,
                env=env,
                text=True,
            )
            assert Path(source_path.strip()).resolve().is_relative_to(archived)
            raw = subprocess.check_output(
                [sys.executable, str(Path(__file__).resolve()), "--worker"],
                cwd=tree,
                env=env,
                text=True,
            )
            records[revision] = json.loads(raw)
    before, after = (records[k] for k in REVISIONS)
    assert before["shipment_model"] == after["shipment_model"]
    assert before["intent_model"] == after["intent_model"]
    assert before["intent_moves"] == after["intent_moves"]
    assert all(
        r["search_status"] == "COMPLETE" and r["repair_status"] == "CANDIDATES"
        for r in records.values()
    )
    assert (
        sum(c["collapsed"] for c in before["repairs"]) == 1
        and len(before["repairs"]) == 2
    )
    assert before["intent_observed"] == {"step_reason": "ALLOWED"}
    (retained,) = after["repairs"]
    assert retained["sha256"] in {
        c["sha256"] for c in before["repairs"] if not c["collapsed"]
    }
    assert retained["outcomes"] == [
        {"ship": False, "allowed": True, "state": {"rack": 2, "dock": 0, "lamp": True}},
        {"ship": True, "allowed": True, "state": {"rack": 1, "dock": 1, "lamp": True}},
    ]
    assert after["intent_observed"] == {"step_reason": False, "$step_reason": "ALLOWED"}
    assert after["witness_replayed"] and before["witness_replayed"]
    output.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(measure()))
    else:
        compare(args.out)

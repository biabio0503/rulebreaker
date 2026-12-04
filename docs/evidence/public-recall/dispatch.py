"""Paired stress panel derived from the published four-seat development model.

All four models get the same three explicit duties. Sixty additional parameter
values are unreachable from every seat. Score frozen worker packets using a
separate transition interpreter.
"""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "docs/evidence/search-result"), str(ROOT / "benchmarks")]
from oracle import Reference, expression
from team_budget import model

BOUNDS = {"depth": 24, "states": 12000, "transitions": 1000000, "seconds": 3}
DUTIES = ["reward <= 1", "cargo == delivered", "team >= delivered"]
CASES = ["control", "overpayment", "extra_cargo", "reset_total"]


def source(case):
    doc = yaml.safe_load(model())
    doc["actions"][0]["params"]["destination"]["max"] = 63
    settle = doc["actions"][1]
    settle["guard"] = "team >= 23 and reward == 0"
    settle["effects"] = [{"add_reward": 2 if case == "overpayment" else 1}]
    if case == "extra_cargo":
        settle["effects"].append({"add_contribution": "cargo", "value": 1})
    if case == "reset_total":
        settle["effects"].append({"set": "team", "value": 0})
    doc["invariants"] = DUTIES
    return doc


def score(doc, case, prediction):
    oracle = Reference(doc)
    # This older independent interpreter predates per-seat setup.
    for actor, seat in doc["setup"].items():
        oracle.initial[actor].update(seat["state"])
    observed = []
    for w in prediction["findings"]:
        if w["certainty"] != "CONFIRMED":
            continue
        moves = w["moves"]
        states, allowed = oracle.replay(moves)
        assert all(allowed) and len(w["trace"]) == len(moves)
        for i, frame in enumerate(w["trace"]):
            assert frame["allowed"]
            for key, j in (("before", i), ("after", i + 1)):
                for actor, view in frame[key].items():
                    assert states[j][actor] == (
                        view["state"]
                        | view["contribution"]
                        | {"reward": view["reward"]}
                    )
        condition = w["condition"]["expect"]
        assert not expression(condition, states[-1][w["actor"]])
        observed.append(condition)
    target = None if case == "control" else DUTIES[CASES.index(case) - 1]
    return {
        "hit": target in observed,
        "normal_fp": case == "control" and bool(observed),
        "unmatched": sum(c != target for c in observed),
        "verified_witnesses": len(observed),
    }


def run(backends, dest):
    dest.mkdir()
    rows = []
    for repeat in range(4):
        for idx, case in enumerate(CASES):
            doc = source(case)
            payload = json.dumps(
                {
                    "candidate": yaml.safe_dump(doc, sort_keys=False),
                    "request": {"mode": "rules", "bounds": BOUNDS},
                }
            ).encode()
            order = range(2) if (repeat + idx) % 2 == 0 else (1, 0)
            for v in order:
                with tempfile.TemporaryDirectory() as tmp:
                    raw = subprocess.check_output(
                        [
                            sys.executable,
                            "-I",
                            "-B",
                            str(ROOT / "benchmarks/v2/worker.py"),
                            str(backends[v].resolve()),
                        ],
                        cwd=tmp,
                        input=payload,
                        env={"PATH": os.defpath, "LANG": "C"},
                        timeout=18,
                    )
                pred = json.loads(raw)
                assert pred["rss_bytes"] <= 512 * 2**20
                filename = f"r{repeat}-{case}-v{v}.json.gz"
                (dest / filename).write_bytes(gzip.compress(raw, mtime=0))
                rows.append(
                    {
                        "repeat": repeat,
                        "case": case,
                        "version": v,
                        "file": filename,
                        "input_sha256": hashlib.sha256(payload).hexdigest(),
                        **{
                            k: pred[k]
                            for k in (
                                "elapsed_ms",
                                "states",
                                "transitions",
                                "reason",
                                "status",
                                "rss_bytes",
                            )
                        },
                    }
                )
    # Open every recorded packet for scoring only after both versions finish.
    for row in rows:
        packet = json.loads(gzip.decompress((dest / row["file"]).read_bytes()))
        row.update(score(source(row["case"]), row["case"], packet))
    (dest / "rows.json").write_text(json.dumps(rows, indent=2) + "\n")
    print(Counter((r["version"], r["case"], r["hit"], r["normal_fp"]) for r in rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("backends", type=Path, nargs=2)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    run(a.backends, a.out)

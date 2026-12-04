"""Compare response checking with a path-history oracle on two new synthetic protocol families."""

import argparse
import hashlib
import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import yaml
from rulebreak.dsl.compiler import compile_model
from rulebreak.verify.board import BoardRequest, replay_board_witness, verify_board

DEPTH = 8


@dataclass(frozen=True)
class Game:
    name: str
    edges: tuple[tuple[int, int], ...]
    trigger: int
    reply: int
    end: tuple[int, ...]
    exempt: tuple[int, ...]
    limit: int


def games():
    # Development positions form a one-track delivery chain with optional waits.
    for length in (1, 2, 3):
        for limit in (1, 2, 3):
            for wait in (False, True):
                edges = [(i, i + 1) for i in range(length + 1)]
                if wait:
                    edges.append((1, 1))
                yield (
                    "dev",
                    Game(
                        f"relay_{length}_{limit}_{int(wait)}",
                        tuple(edges),
                        1,
                        length + 1,
                        (length + 1,),
                        (),
                        limit,
                    ),
                )
    # Validation uses branching merge points and an independent interruption:
    # a private signal may go through a return lane, terminal stop, or exempt bay.
    for limit in (1, 2, 3):
        for interruption in ("reply", "terminal", "exemption", "repeat"):
            edges = [(0, 1), (0, 2), (2, 0), (1, 3), (1, 4), (3, 5)]
            end = [5]
            exempt = []
            if interruption == "reply":
                edges.append((4, 5))
            elif interruption == "terminal":
                end.append(4)
            elif interruption == "exemption":
                exempt.append(4)
                edges.append((4, 4))
            else:
                edges.append((4, 1))
            yield (
                "validation",
                Game(
                    f"junction_{interruption}_{limit}",
                    tuple(edges),
                    1,
                    5,
                    tuple(end),
                    tuple(exempt),
                    limit,
                ),
            )


def is_one_of(states):
    return " or ".join(f"station == {v}" for v in states) if states else False


def public_inputs(g):
    fields = {
        "type": "int",
        "min": 0,
        "max": max(max(edge) for edge in g.edges),
        "initial": 0,
    }
    model = {
        "schema_version": 1,
        "id": "route",
        "actors": ["player"],
        "state": {"station": fields},
        "reward": {"min": 0, "max": 0, "initial": 0},
        "contribution": {"turns": {"min": 0, "max": 0, "initial": 0}},
        "terminal": is_one_of(g.end),
        "normal_actions": [],
        "actions": [
            {
                "id": f"route_{a}_{b}",
                "guard": f"station == {a}",
                "effects": [{"set": "station", "value": b}],
            }
            for a, b in g.edges
        ],
    }
    contract = {
        "mode": "intent",
        "bounds": {"depth": DEPTH, "states": 2000, "seconds": 2.0},
        "properties": [
            {
                "kind": "response",
                "id": "delivery",
                "when": is_one_of([g.trigger]),
                "expect": is_one_of([g.reply]),
                "exempt_when": is_one_of(g.exempt),
                "within": g.limit,
            }
        ],
    }
    return yaml.safe_dump(model, sort_keys=False), contract


def violated(history, g):
    # Independent definition over entire accepted state words, with one
    # obligation per matching position; it never reads the analyzer's age.
    for start, node in enumerate(history):
        if node != g.trigger:
            continue
        for end, current in enumerate(history[start:], start):
            if current == g.reply or current in g.exempt:
                break
            if current in g.end or end - start == g.limit:
                return True
    return False


def oracle(g):
    words = deque([(0,)])
    checked = 0
    while words:
        word = words.popleft()
        checked += 1
        if violated(word, g):
            return len(word) - 1, checked
        if len(word) - 1 < DEPTH and word[-1] not in g.end:
            words.extend((*word, to) for src, to in g.edges if src == word[-1])
    return None, checked


def evaluate():
    results = []
    for split, game in games():
        source, contract = public_inputs(game)
        model = compile_model(source)
        req = BoardRequest.model_validate(contract)
        output = verify_board(model, req)
        expected, checked = oracle(game)
        w = output.witness
        replay = None
        if w:
            state = 0
            history = [state]
            for m in w.moves:
                matches = [
                    dest
                    for src, dest in game.edges
                    if src == state
                    and state not in game.end
                    and m.actor == "player"
                    and not m.params
                    and m.action == f"route_{src}_{dest}"
                ]
                if len(matches) != 1:
                    raise ValueError("Independent trace contained an illegal move")
                state = matches[0]
                history.append(state)
            replay = violated(tuple(history), game) and replay_board_witness(
                model, req, w
            )
        matched = (
            (
                output.status == "CONFIRMED"
                and w is not None
                and len(w.moves) == expected
                and replay is True
            )
            if expected is not None
            else (output.status in {"PROVEN", "BOUNDED_NO_FINDING"} and w is None)
        )
        results.append(
            {
                "split": split,
                "case": game.name,
                "candidate_hash": model.digest,
                "contract_sha256": hashlib.sha256(
                    json.dumps(contract, sort_keys=True).encode()
                ).hexdigest(),
                "oracle_words": checked,
                "oracle_distance": expected,
                "status": output.status,
                "verified": matched,
                "states": output.states,
                "transitions": output.transitions,
                "reason": output.reason,
                "replayed": replay,
                "witness": w.model_dump() if w else None,
            }
        )
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    results = evaluate()
    summary = {}
    for split in ("dev", "validation"):
        rows = [r for r in results if r["split"] == split]
        summary[split] = {
            "cases": len(rows),
            "oracle_violations": sum(r["oracle_distance"] is not None for r in rows),
            "alerts": sum(r["status"] == "CONFIRMED" for r in rows),
            "proofs": sum(r["status"] == "PROVEN" for r in rows),
            "bounded": sum(r["status"] == "BOUNDED_NO_FINDING" for r in rows),
            "unknown": sum(r["status"] == "INCONCLUSIVE" for r in rows),
            "all_class_and_distance_matches": sum(r["verified"] for r in rows),
            "checked_words": sum(r["oracle_words"] for r in rows),
        }
    out = {"schema_version": 1, "depth": DEPTH, "summary": summary, "cases": results}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary, ensure_ascii=False))
    if not all(row["verified"] for row in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

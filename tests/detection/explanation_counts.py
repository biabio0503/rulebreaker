"""Audit raw live target explanations and known edits on the finite acceptance table."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app
from scenarios import TYPES
from test_finding_oracle import Table, check_witness, model_and_intent, source_locations


def typed(x):
    return (type(x), x)


def expected_observation(table, w):
    moves = w["moves"]
    state = table.initial
    before = state
    reason = None
    for m in moves:
        before = state
        state, reason = table.step(state, m)
    k = w["kind"]
    actor = w["actor"]
    i = table.actors.index(actor)
    post = table.views(state)[actor]
    result = (True, False)
    edge = {"step_reason": reason}
    if k == "invariant":
        fields = {"pieces": state.pieces}
    elif k in {"resource_conservation", "resource_growth"}:
        old = before.pieces + before.bank
        result = (old, state.pieces + state.bank)
        fields = edge | {"total_before": old}
    elif k in {"permission", "precondition", "ownership"}:
        result = (k == "permission" and w["property_id"] == "duty", reason == "ALLOWED")
        fields = edge | (
            {"stage": before.stage}
            if k == "permission"
            else {"turn": before.turn, "active_player": moves[-1]["actor"]}
            if k == "ownership"
            else {"pieces": before.pieces}
        )
    elif k == "action_limit":
        result = (
            1,
            sum(m["action"] == "finish" and m["actor"] == actor for m in moves),
        )
        fields = edge
    elif k in {"response", "required_action"}:
        first = next(
            i
            for i, m in enumerate(moves)
            if m["action"] == "prepare" and m["actor"] == actor
        )
        fields = {
            "age": len(moves) - 1 - first,
            "within": 1,
            "stage": state.stage,
            "reason": "terminal" if post["terminal"] else "deadline",
        }
        if k == "required_action":
            fields.update(
                required_action="finish",
                matched_response_move=moves[-1]["action"] == "finish",
            )
    elif k == "action_order":
        fields = edge | {
            "prerequisites_met": any(
                m["action"] == "prepare" and m["actor"] == actor for m in moves[:-1]
            )
        }
    elif k == "turn_transition":
        fields = edge | {"pre_turn": before.turn, "post_turn": state.turn}
    elif k in {"transition", "interaction"}:
        fields = edge | {"pre_pieces": before.pieces, "post_pieces": state.pieces}
        if k == "interaction":
            fields["prerequisites_met"] = any(
                m["action"] == "prepare" and m["actor"] == actor for m in moves[:-1]
            )
    elif k == "deadlock":
        result = ("legal successor or terminal", "no legal successor")
        fields = {"tested_choices": len(list(table.choices()))}
    elif k == "closed_cycle":
        result = ("progress exit", "closed nonterminal component")
        fields = {"component_states": len(table.reachable(state)[0])}
    elif k == "reachability":
        fields = {
            "target": "pieces == 1",
            "reachable_states": len(table.reachable(table.initial)[0]),
        }
    elif k == "terminal":
        result = (state.stage == 2, post["terminal"])
        fields = {"stage": state.stage}
    elif k == "victory":
        fields = {"stage": state.stage, "game_result": post["outcome"]}
    elif k == "reward":
        fields = edge | {"pre_reward": before.reward[i], "post_reward": state.reward[i]}
    elif k == "contradiction":
        result = ("one consistent permission", "both required and prohibited")
        fields = {
            "requires_legal": "duty",
            "requires_denied": "other",
            "allowed": reason == "ALLOWED",
        }
    else:
        raise AssertionError(k)
    return result, fields


def edits(a, b, path=()):
    if type(a) != type(b):
        yield path
    elif isinstance(a, list):
        for i in range(max(len(a), len(b))):
            if i >= len(a) or i >= len(b):
                yield path + (i,)
            else:
                yield from edits(a[i], b[i], path + (i,))
    elif isinstance(a, dict):
        for k in a.keys() | b.keys():
            if k not in a or k not in b:
                yield path + (k,)
            else:
                yield from edits(a[k], b[k], path + (k,))
    elif a != b:
        yield path


def main():
    result = []
    with (
        TemporaryDirectory() as temp,
        TestClient(
            create_app(Path(temp) / "audit.db"), base_url="http://127.0.0.1:8000"
        ) as client,
    ):
        for k in TYPES:
            candidate, conditions = model_and_intent(k, "mutant")
            normal, nc = model_and_intent(k, "normal")
            sites = {("candidate", p) for p in edits(normal, candidate)} | {
                ("intent", p) for p in edits(nc, conditions, ("properties",))
            }
            for variant in ("mutant", "compound"):
                m, props = model_and_intent(k, variant)
                source = yaml.safe_dump(m, sort_keys=False)
                data = {
                    "source": source,
                    "contract": {
                        "mode": "intent",
                        "properties": props,
                        "bounds": {"depth": 16},
                    },
                }
                p = client.post(
                    "/api/v1/semantic/result?include_violation_step=true", json=data
                ).json()
                table = Table(k, variant)
                for w, d in zip(
                    p["analysis"]["findings"], p["finding_details"], strict=True
                ):
                    check_witness(table, w, d, source_locations(source))
                    expected, facts = expected_observation(table, w)
                    assert tuple(map(typed, expected)) == tuple(
                        map(typed, [w["expected"], w["actual"]])
                    )
                    assert {k: typed(v) for k, v in w["observed"].items()} == {
                        k: typed(v) for k, v in facts.items()
                    }
                    cause = [
                        (site["side"], tuple(site["path"])) for site in w["causes"]
                    ]
                    # Clause or exact field, and evidence within an inserted action, qualify.
                    hit = any(
                        side == ref and (p[: len(q)] == q or q[: len(p)] == p)
                        for ref, p in sites
                        for side, q in cause
                    )
                    result.append(
                        {
                            "game": k,
                            "variant": variant,
                            "kind": w["kind"],
                            "asserted_facts": facts,
                            "expected": expected[0],
                            "actual": expected[1],
                            "known_edit": sorted(sites),
                            "returned_causes": cause,
                            "initial_and_frame_check": True,
                            "target_verified": True,
                            "causal_clause_contains_edit": hit,
                        }
                    )
    primary = [r for r in result if r["kind"] == r["game"]]
    print(
        "verified",
        len(result),
        "complete observations, fields",
        sum(len(r["asserted_facts"]) for r in result),
    )
    print(
        "primary located",
        sum(r["causal_clause_contains_edit"] for r in primary),
        "of",
        len(primary),
    )
    print(
        "missed kinds",
        sorted({r["kind"] for r in primary if not r["causal_clause_contains_edit"]}),
    )
    print(
        "all warnings located",
        sum(r["causal_clause_contains_edit"] for r in result),
        "of",
        len(result),
    )
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(main(), indent=2) + "\n")

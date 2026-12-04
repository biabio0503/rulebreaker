"""Independent checks of reported scalar observations, trace legality and input attribution."""

import ast

from oracle import expression, inside
from reference_score import key


def names(expr):
    return {
        n.id
        for n in ast.walk(ast.parse(str(expr), mode="eval"))
        if isinstance(n, ast.Name)
    } - {"true", "false"}


def reason(oracle, position, m, allowed):
    if allowed:
        return "ALLOWED"
    actor = m["actor"]
    rule = oracle.actions.get(m["action"])
    if actor not in oracle.model["actors"]:
        return "UNKNOWN_ACTOR"
    if not rule:
        return "UNKNOWN_ACTION"
    if actor not in (rule.get("actors") or oracle.model["actors"]):
        return "ACTOR_RESTRICTED"
    params = m.get("params", {})
    if rule.get("params", {}).keys() != params.keys() or any(
        not inside(v, rule["params"][k]) for k, v in params.items()
    ):
        return "PARAMETER"
    row = {"active_player": actor, **position[actor]}
    if expression(oracle.model.get("terminal", False), row):
        return "TERMINAL"
    if not expression(rule.get("guard", True), row | params):
        return "GUARD_FALSE"
    try:
        for effect in rule["effects"]:
            if not expression(effect.get("if", True), row | params):
                continue
            if (
                "add_contribution" in effect
                and expression(effect["value"], row | params) < 0
            ):
                return "NEGATIVE_CONTRIBUTION"
        return "OUT_OF_RANGE"
    except OverflowError:
        return "EVALUATION_ERROR"


DEFAULTS = {
    "basis": "intent",
    "expect": True,
    "when": True,
    "actor": None,
    "action": None,
    "params": {},
    "within": None,
    "exempt_when": False,
    "fields": [],
    "limit": None,
    "reset_action": None,
    "weights": {},
    "balance": 0,
    "source": "User-supplied property",
}


def evidence(trial, w, c, r, mode):
    word = w["moves"]
    states, decisions = c.replay(word)
    actor = w["actor"]
    kind = w["kind"]
    props = trial.properties if mode == "intent" else []
    expected_basis = "intent"
    p = next(
        (x for x in props if x["id"] == w["property_id"] and x["kind"] == kind), None
    )
    if (
        mode == "rules"
        and kind == "invariant"
        and w["property_id"].startswith("invariant_")
    ):
        suffix = w["property_id"][len("invariant_") :]
        if suffix.isdigit() and int(suffix) < len(c.model.get("invariants", [])):
            p = {
                "id": w["property_id"],
                "kind": "invariant",
                "expect": c.model["invariants"][int(suffix)],
                "source": f"invariants[{suffix}]",
            }
            expected_basis = "explicit"
    if mode == "reference":
        if (
            w["condition"] is not None
            or w["basis"] != "reference"
            or w["source"] != "required edition observable"
        ):
            return False
        values = {"edition_requirement": True}
        if word:
            clean, normal = r.replay(word)
            values.update(
                candidate_reason=reason(c, states[-2], word[-1], decisions[-1]),
                reference_reason=reason(r, clean[-2], word[-1], normal[-1]),
            )
        return key(values) == key(w["observed"])
    if (
        not p
        or w["basis"] != expected_basis
        or w["source"] != p.get("source", DEFAULTS["source"])
    ):
        return False
    condition = DEFAULTS | p
    # Schemas may omit defaults or add future fields; an unknown field requires adjudication.
    if key(DEFAULTS | (w.get("condition") or {})) != key(condition):
        return False
    before = {"active_player": actor, **states[max(0, len(states) - 2)][actor]}
    post = {"active_player": actor, **states[-1][actor]}
    params = word[-1].get("params", {}) if word else {}
    if p.get("action") and (
        not word
        or word[-1]["actor"] != actor
        or not all(
            k in params and key(v) == key(params[k])
            for k, v in p.get("params", {}).items()
        )
    ):
        return False
    old = before | {"pre_" + f: v for f, v in before.items()} | params
    after = old | post | {"post_" + f: v for f, v in post.items()} | params
    if kind in ("invariant", "terminal"):
        values = {
            n: post[n] for n in names(condition["expect"]) | names(condition["when"])
        }
    elif kind in (
        "permission",
        "transition",
        "resource_conservation",
        "resource_growth",
    ):
        if not word:
            return False
        values = {"step_reason": reason(c, states[-2], word[-1], decisions[-1])}
        if kind == "permission":
            values.update(
                {
                    n: old[n]
                    for n in names(condition["expect"]) | names(condition["when"])
                }
            )
        elif kind == "transition":
            values.update({n: after[n] for n in names(condition["expect"])})
        else:
            values["total_before"] = total(c, states[-2], p)
    else:
        return False
    return key(values) == key(w["observed"])


def total(oracle, state, prop):
    return sum(
        prop.get("weights", {}).get(f, 1)
        * sum(
            row[f]
            for i, row in enumerate(state.values())
            if not i or oracle.model["state"][f].get("scope") != "shared"
        )
        for f in prop["fields"]
    )

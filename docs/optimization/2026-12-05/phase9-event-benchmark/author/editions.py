"""Small constructors used to transcribe the independent event scenarios."""

from __future__ import annotations


def action(name, guard, *effects):
    built = []
    for field, value in effects:
        if field == "reward":
            built.append({"add_reward": value})
        elif field == "visits":
            built.append({"add_contribution": field, "value": value})
        else:
            built.append({"set": field, "value": value})
    return {"id": name, "guard": guard, "effects": built}


def invariant(id, expect, text):
    return {"id": id, "kind": "invariant", "expect": expect, "source": text}


def require(id, action, expect, text):
    return {
        "id": id,
        "kind": "permission",
        "action": action,
        "expect": expect,
        "criterion": "precondition",
        "source": text,
    }


def transition(id, action, expect, text):
    return {
        "id": id,
        "kind": "transition",
        "action": action,
        "expect": expect,
        "source": text,
    }


def graph(id, kind, text, expect=None):
    p = {"id": id, "kind": kind, "source": text}
    if expect is not None:
        p["expect"] = expect
    return p


def state(expect, *ids):
    return {"kind": "state", "expect": expect, "properties": list(ids)}


def edge(action, expect, *ids):
    return {
        "kind": "transition",
        "action": action,
        "expect": expect,
        "when": True,
        "properties": list(ids),
    }


def permission(action, expect, *ids):
    return {
        "kind": "permission",
        "action": action,
        "expect": expect,
        "when": True,
        "criterion": "precondition",
        "properties": list(ids),
    }


def graph_target(kind, *ids, expect=None):
    p = {"kind": kind, "properties": list(ids)}
    if expect is not None:
        p["expect"] = expect
    return p


def mutate(label, phenotype, target, witness, *edits, tags=()):
    return {
        "label": label,
        "defect_type": phenotype,
        "target": target,
        "witness": witness.split(),
        "edits": edits,
        "tags": list(tags),
    }


def trace(moves, **expected):
    return {
        "actions": [x.removeprefix("!") for x in moves.split()],
        "expected": {
            "allowed": [not x.startswith("!") for x in moves.split()],
            **expected,
        },
    }


def family(
    name,
    summary,
    fields,
    actions,
    finish,
    contracts,
    traces,
    mutants,
    *,
    explicit=(),
    duties=(),
    source=None,
    exception="",
):
    return {
        "name": name,
        "summary": summary,
        "fields": fields,
        "actions": actions,
        "finish": finish,
        "contracts": contracts,
        "traces": traces,
        "mutants": mutants,
        "explicit": explicit,
        "duties": duties,
        "source": source,
        "exception": exception,
    }

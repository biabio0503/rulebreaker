"""Immutable supplementary catalog. Only the evaluator imports this file."""

import json
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path


def integer(initial, high, low=0):
    return {"type": "int", "scope": "shared", "min": low, "max": high, "initial": initial}


def boolean(initial=False):
    return {"type": "bool", "scope": "shared", "initial": initial}


def put(field, value):
    return {"set": field, "value": value}


def rule(name, guard, effects):
    return {"id": name, "guard": guard, "effects": effects}


def model(state, actions, actors=("seat",)):
    bounds = {"initial": 0, "min": 0, "max": 0}
    return {"id": "arena", "schema_version": 1, "actors": list(actors),
            "state": state, "reward": bounds.copy(), "contribution": {"volume": bounds.copy()},
            "actions": actions, "normal_actions": [r["id"] for r in actions]}


def material(label, actual, intended, families, changes, note):
    for edition in (actual, intended):
        edition["normal_actions"] = [r["id"] for r in edition["actions"]]
    return {"label": label, "candidate": actual, "intended": intended,
            "families": families, "targets": changes, "purpose": note}


def change(action, kind, cause, field=None):
    return {"action": action, "kind": kind, "cause": cause, "field": field}


def renamed(original, replacements):
    """Rename tokens bijectively in both editions, evaluator labels and keys."""
    tokens = re.compile(r"\b[A-Za-z_][A-Za-z_0-9]*\b")

    def walk(value):
        if type(value) is str:
            return tokens.sub(lambda m: replacements.get(m[0], m[0]), value)
        if type(value) is list:
            return [walk(item) for item in value]
        if type(value) is dict:
            return {walk(k): walk(v) for k, v in value.items()}
        return value

    return walk(original)


def market():
    colors = ("amber", "indigo", "teal")
    cards = ["draw_" + shade for shade in colors]
    state = {**dict((shade, boolean()) for shade in colors), "open_gate": boolean(),
             "credit": integer(3, 6), "score": integer(0, 6), "phase": boolean(True)}
    acts = [rule(card, f"not {shade} and open_gate and phase and credit >= 1",
                 [put(shade, True), put("credit", "credit - 1"),
                  put("score", "score + 1"), put("phase", False)])
            for card, shade in zip(cards, colors)]
    acts += [rule("prepare", True, [put("open_gate", True), put("phase", True)])]
    base = model(state, acts)
    family = [cards]
    def case(label, edit, kind=None, cause=None, field=None, *, note="", target=2):
        actual = deepcopy(base)
        edit(actual, actual["actions"][target])
        changes = [] if kind is None else [change(cards[target], kind, cause, field)]
        return material(label, actual, deepcopy(base) if changes else deepcopy(actual),
                        family, changes, note)
    def guard(text):
        return lambda m, a: a.update(guard=text)
    def omit(index):
        return lambda m, a: a["effects"].pop(index)
    mismatch = case("missing-guard", guard("not teal and phase and credit >= 1"), "guard",
                    ["actions", 2, "guard"], note="Gate admission before preparation")
    yield mismatch
    yield case("excess-guard", guard(base["actions"][2]["guard"]+" and amber"), "guard",
               ["actions", 2, "guard"], note="Rejection while another color remains unused")
    yield case("wrong-comparator", guard("not teal and open_gate and phase and credit > 1"),
               "guard", ["actions", 2, "guard"], note="Exact-credit boundary")
    for label, i, field in [("missing-charge",1,"credit"), ("missing-payout",2,"score"),
                            ("missing-flag",0,"teal"), ("missing-turn-advance",3,"phase")]:
        yield case(label, omit(i), "effect", ["actions",2,"effects"], field)
    def wrong_write(m, a):
        a["effects"][0]["set"] = "indigo"
    yield case("wrong-target", wrong_write, "effect", ["actions",2,"effects",0,"set"], "teal")
    special = deepcopy(mismatch)
    special.update(label="special-card", targets=[], intended=deepcopy(special["candidate"]),
                   purpose="One card ignores the gate. Product bytes identical to missing-guard.")
    yield special
    yield case("price-difference", lambda m,a: a["effects"][1].update(value="credit - 2"),
               note="Premium card intentionally costs two.")
    def decoy(m, a):
        m["actions"].append(rule("draw_receipt", "score > 0", [put("score",0)]))
    yield case("name-decoy", decoy, note="Receipt resets a ledger and is a singleton.")
    def dead(m,a):
        a["guard"] = a["guard"].replace(" and open_gate","")
        m["state"]["open_gate"]["initial"] = True
    yield case("unreachable", dead, note="Gate is always open; differing guard is unreachable.")
    reverse = deepcopy(base)
    for idx in (0,1):
        reverse["actions"][idx]["guard"] = reverse["actions"][idx]["guard"].replace(" and open_gate","")
    yield material("wrong-majority", reverse, deepcopy(base), family,
                   [change(cards[i],"guard",["actions",i,"guard"]) for i in (0,1)],
                   "Both majority members are wrong. A warning about the minority misses both.")
    mapped = renamed(mismatch, dict(zip(cards+list(colors)+["credit","score","phase","open_gate","seat"],
            ["tilt","pluck","weave","b9","q3","a5","n1","t7","k2","u4","pilot"])))
    mapped["label"]="unrelated-names"
    yield mapped
    astcase = deepcopy(mismatch)
    astcase["label"]="safe-tree"
    for version in ("candidate","intended"):
        for act in astcase[version]["actions"][:3]:
            act["guard"] = act["guard"].replace("credit >= 1","(1 <= credit)").replace("not teal","(teal == false)")
    yield astcase
    # Actors here use guard-level permission separately from role-restricted actions.
    actors = ("north","south")
    owner_state = {**{c:boolean() for c in colors}, "s": integer(1,2)}
    owner_actions = [rule(card, f"not {shade} and active_player == 'north'", [put(shade, True)])
                     for card, shade in zip(cards, colors)]
    permission = model(owner_state, owner_actions, actors)
    privileged = deepcopy(permission)
    privileged["actions"][2]["guard"] = "not teal"
    yield material("missing-owner", privileged, permission, family,
                   [change(cards[2],"guard",["actions",2,"guard"])], "South must be refused.")
    roles = deepcopy(permission)
    for i in (0,1,2):
        roles["actions"][i]["actors"]=["north"]
    roles["actions"].append(rule("draw_watch","active_player == 'south'",[put("s",2)]))
    roles["actions"][-1]["actors"]=["south"]
    yield material("role-privilege",roles,deepcopy(roles),family,[],"Watcher role has a separate ability.")
    equal = case("equivalent-ast", guard("not teal and open_gate and phase and 1 <= credit"))
    yield equal


def relays():
    """Separate held-out mechanism: switchable, reusable, per-channel transfers across shared banks."""
    cells = ["x0","q7","c4"]
    names = ["fire_g","fire_h","fire_j"]
    local = {c: integer(1,2) for c in cells}
    base = model({**local, "latch": boolean(), "sink": integer(0,4),
                  "alarm": boolean(), "armed": boolean(True)},
                 [rule(n, f"{c} > 0 and not latch and armed",
                       [put(c, f"{c} - 1"), put("sink","sink + 1"), put("alarm",True)])
                  for c,n in zip(cells,names)]+
                 [rule("quench","not latch",[put("latch",True), put("alarm",False)]),
                  rule("unseal","latch",[put("latch",False),put("armed",False)])])
    families=[names]
    for label,kind,change_rule,cause,field in [
        ("h_gate","guard",lambda a:a.update(guard="q7 > 0 and armed"),["actions",1,"guard"], None),
        ("h_latch","guard",lambda a:a.update(guard="q7 > 0 and not latch and armed and alarm"),
         ["actions",1,"guard"],None),
        ("h_transfer","effect",lambda a:a["effects"].pop(1),["actions",1,"effects"],"sink"),
        ("h_signal","effect",lambda a:a["effects"].pop(2),["actions",1,"effects"],"alarm"),
    ]:
        actual=deepcopy(base)
        change_rule(actual["actions"][1])
        yield material(label,actual,deepcopy(base),families,[change(names[1],kind,cause,field)],"relay")
    renamed_normal=renamed(base,dict(zip(names,["sweep","shake","stow"])))
    renamed_normal["actions"][1]["guard"]="(0 < q7) and not latch and (armed == true)"
    yield material("h_balanced",renamed_normal,deepcopy(renamed_normal),
                   [["sweep","shake","stow"]],[],"Equivalent directional comparison.")
    premium=deepcopy(base)
    premium["actions"][1]["effects"][1]["value"]="sink + 2"
    yield material("h_premium",premium,deepcopy(premium),families,[],"A stored extra unit is intentional.")
    exception=deepcopy(base)
    exception["actions"][1]["guard"]="q7 > 0 and armed"
    yield material("h_interrupt",exception,deepcopy(exception),families,[],"One channel may interrupt.")


def catalog(split):
    return list(market() if split=="dev" else relays())


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",",":")).encode()).hexdigest()


if __name__ == "__main__":
    root=Path(__file__).resolve().parent
    print(json.dumps({split: {"models":len(catalog(split)), "catalog_sha256":digest(catalog(split)),
        "input_sha256":digest([c["candidate"] for c in catalog(split)])} for split in ("dev","test")},indent=2))

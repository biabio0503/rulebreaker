"""Evaluator-owned public V2 development and validation positions, not product code."""

import sys
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import yaml

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))
from build import dump, edited
from reference_run import records

BOUNDS = {"depth": 24, "states": 12000, "seconds": 3.0, "transitions": 1000000}
FIDE = "FIDE Laws of Chess 2023, articles 3.7.3.3–3.7.3.5"
WCDF = "WCDF Rules of Draughts 2012, articles 1.16 and 1.19"


@dataclass
class Trial:
    key: str
    panel: str
    split: str
    game: str
    candidate: str
    reference: str
    properties: list
    policy: dict
    truth: list
    edits: list
    protected: list
    baseline: dict | None = None

    def input(self, mode, *, repair=False):
        request = {"mode": mode, "bounds": BOUNDS}
        payload = {"candidate": self.candidate, "request": request}
        if mode == "intent":
            request["properties"] = self.properties
        elif mode == "reference":
            payload["reference"] = self.reference
            request["reference_policy"] = self.policy
        if repair:
            payload["repair"] = True
        return payload


def integer(lo, hi, initial):
    return {"type": "int", "min": lo, "max": hi, "initial": initial}


def effect(field, value):
    return {"set": field, "value": value}


def position(state, actions, invariant):
    return {
        "schema_version": 1,
        "id": "position",
        "actors": ["table"],
        "state": state | {"turn": integer(0, 1, 0), "notation": integer(0, 1, 0)},
        "terminal": "turn == 1",
        "invariants": [invariant],
        "actions": actions,
        "contribution": {"plays": {"min": 0, "max": 0, "initial": 0}},
        "reward": {"min": 0, "max": 0, "initial": 0},
        "normal_actions": [a["id"] for a in actions],
    }


def prop(id_, kind, source, **fields):
    return {"id": id_, "kind": kind, "source": source, **fields}


def chess(rook_only=False):
    # Preselected legal push a7-a8, white king c3 and black king h6.
    pieces = {"queen": 4, "rook": 3, "bishop": 2, "knight": 1}
    actions, properties = [], []
    for name, code in pieces.items():
        guard = "rank == 7" if not rook_only or name == "rook" else False
        actions.append(
            {
                "id": name,
                "guard": guard,
                "effects": [
                    effect("rank", 8),
                    effect("piece", code),
                    effect("turn", 1),
                ],
            }
        )
        source = "Declared training variant: only rook promotion" if rook_only else FIDE
        properties.extend(
            [
                prop(
                    name + "_available",
                    "permission",
                    source,
                    action=name,
                    when="turn == 0",
                    expect=guard,
                ),
                prop(
                    name + "_result",
                    "transition",
                    source,
                    action=name,
                    expect=f"post_rank == 8 and post_piece == {code} and post_turn == 1",
                ),
            ]
        )
    return position(
        {"rank": integer(7, 8, 7), "piece": integer(0, 4, 0)},
        actions,
        "rank != 8 or piece != 0",
    ), properties


def draughts():
    # Red on d6, white c7/e7/g7, empty b8/f8/h6; both capturing routes crown.
    actions, properties = [], []
    for name, landing in (("left", 2), ("right", 6)):
        actions.append(
            {
                "id": name,
                "guard": "file == 4",
                "effects": [
                    effect("file", landing),
                    effect("rank", 8),
                    effect("crowned", True),
                    effect("turn", 1),
                ],
            }
        )
        properties.extend(
            [
                prop(
                    name + "_available",
                    "permission",
                    WCDF,
                    action=name,
                    when="turn == 0",
                    expect="rank == 6 and file == 4",
                ),
                prop(
                    name + "_result",
                    "transition",
                    WCDF,
                    action=name,
                    expect=f"post_file == {landing} and post_rank == 8 and post_crowned and post_turn == 1",
                ),
            ]
        )
    return position(
        {
            "rank": integer(6, 8, 6),
            "file": integer(2, 6, 4),
            "crowned": {"type": "bool", "initial": False},
        },
        actions,
        "rank != 8 or crowned",
    ), properties


def new_positions():
    pos, props = chess()
    # Every truth predicate is independently evaluated on a product-selected word.
    # A co-occurring defect cannot satisfy a different labeled transition.
    quiet = []
    cases = [
        (
            "chess",
            "dev",
            "promotion_piece",
            pos,
            props,
            [("actions.bishop.effects.1.value", 0)],
            ["action == 'bishop' and allowed and rank == 8 and piece == 0"],
        ),
        (
            "chess",
            "dev",
            "choice",
            pos,
            props,
            [("actions.knight.guard", False)],
            ["action == 'knight' and prev_rank == 7 and not allowed"],
        ),
        (
            "chess",
            "dev",
            "interaction",
            pos,
            props,
            [
                ("actions.bishop.effects.1.value", 1),
                ("actions.rook.effects.2.value", 0),
            ],
            [
                "action == 'bishop' and allowed and piece != 2",
                "action == 'rook' and allowed and turn == 0",
            ],
        ),
        ("chess", "dev", "orthodox", pos, props, [], quiet),
        (
            "chess",
            "dev",
            "notation",
            pos,
            props,
            [("state.notation.initial", 1)],
            quiet,
        ),
    ]
    house, house_props = chess(True)
    restricted = [
        (f"actions.{name}.guard", False) for name in ("queen", "bishop", "knight")
    ]
    cases += [
        ("chess", "dev", "training_edition", house, house_props, [], quiet),
        (
            "chess",
            "dev",
            "edition_conflict",
            pos,
            props,
            restricted,
            [
                f"action == '{n}' and prev_rank == 7 and not allowed"
                for n in ("queen", "bishop", "knight")
            ],
        ),
    ]
    pos, props = draughts()
    cases += [
        (
            "draughts",
            "validation",
            "crown",
            pos,
            props,
            [("actions.right.effects.2.value", False)],
            ["action == 'right' and allowed and rank == 8 and not crowned"],
        ),
        (
            "draughts",
            "validation",
            "choice",
            pos,
            props,
            [("actions.left.guard", False)],
            ["action == 'left' and prev_rank == 6 and not allowed"],
        ),
        (
            "draughts",
            "validation",
            "crown_handoff",
            pos,
            props,
            [
                ("actions.right.effects.2.value", False),
                ("actions.right.effects.3.value", 0),
            ],
            [
                "action == 'right' and allowed and not crowned",
                "action == 'right' and allowed and turn == 0",
            ],
        ),
        ("draughts", "validation", "standard", pos, props, [], quiet),
        (
            "draughts",
            "validation",
            "notation",
            pos,
            props,
            [("state.notation.initial", 1)],
            quiet,
        ),
    ]
    for game, split, key, ref, props, edits, truth in cases:
        candidate, _ = edited(ref, edits)
        protected = [
            [action["id"]]
            for action in ref["actions"]
            if action["guard"] is not False
            and not any(e[0].startswith(f"actions.{action['id']}.") for e in edits)
        ]
        yield Trial(
            game + "_" + key,
            "new",
            split,
            game,
            dump(candidate),
            dump(ref),
            props,
            {"required": ["*"], "allowed": ["state.notation"]},
            truth,
            [path for path, _ in edits] if truth else [],
            protected,
        )


def legacy_trials():
    from legacy_intents import properties_for

    cases = records()
    controls = {}
    for case in cases:
        if case["role"] == "control":
            controls.setdefault(case["game"], []).append(case["witness"])
    for case in cases:
        slug, key = case["game"], case["id"]
        ref = (BENCH / "games" / slug / "model.yaml").read_text()
        source = (BENCH / "mutations" / (key + ".yaml")).read_text()

        # The crosswalk supplies one public design policy per modeled edition:
        # an identical opening position must preserve permissions and outcomes;
        # alternative openings have no normative reference. A wrong warning
        # on an original legitimate variant is still scored as a false positive.
        def opening(raw):
            model = yaml.safe_load(raw)
            return {
                k: {n: v["initial"] for n, v in model[k].items()}
                for k in ("state", "contribution")
            } | {"reward": model["reward"]["initial"]}

        policy = (
            {"required": ["permission", "terminal", "reward"]}
            if opening(source) == opening(ref)
            else {}
        )
        yield Trial(
            key,
            "legacy",
            case["split"],
            slug,
            source,
            ref,
            properties_for(slug),
            policy,
            [case["check"]] if case["role"] == "mutant" else [],
            [p for p, _ in case["edits"]],
            deepcopy(controls[slug]),
            case,
        )


def all_trials():
    return [*new_positions(), *legacy_trials()]


def panel_trials(panel):
    if panel == "new":
        return list(new_positions())
    if panel == "legacy":
        return list(legacy_trials())
    raise ValueError("Unknown position panel")

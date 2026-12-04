"""Materialize anonymous inputs separately from source mappings and scorer-only answers."""

import hashlib
import importlib
import json
from copy import deepcopy
from pathlib import Path

import yaml
from oracle import Reference

ROOT = Path(__file__).resolve().parent
CATALOG = {
    "dev_table": {"dev"},
    "economy": {"dev", "validation", "archive-validation"},
    "final_games": {"first-final"},
    "holdout_cards": {"final"},
    "holdout_rows": {"final"},
}


class PlainDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def dump(model):
    return yaml.dump(
        model, Dumper=PlainDumper, allow_unicode=True, sort_keys=False, width=1000
    )


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def edited(base, edits):
    result = deepcopy(base)
    before = []
    for path, value in edits:
        parent = result
        for key in path.split(".")[:-1]:
            if isinstance(parent, list):
                parent = (
                    parent[int(key)]
                    if key.isdigit()
                    else next(a for a in parent if a["id"] == key)
                )
            else:
                parent = parent[key]
        key = path.split(".")[-1]
        if isinstance(parent, list):
            key = int(key)
        before.append(
            [path, parent[key] if isinstance(parent, list) else parent.get(key)]
        )
        parent[key] = deepcopy(value)
    return result, before


def case_id(slug, role, index):
    return hashlib.sha256(f"boardgames-v1/{slug}/{role}/{index}".encode()).hexdigest()[
        :16
    ]


def materialize(game, *, archived_families=None, replacements=None):
    base = deepcopy(game["model"])
    base["id"] = "position"
    clean = Reference(base)
    game_dir = ROOT / "games" / game["slug"]
    game_dir.mkdir(exist_ok=True, parents=True)
    (game_dir / "model.yaml").write_text(dump(base))
    save(
        game_dir / "reference.json",
        {k: v for k, v in game.items() if k not in {"model", "mutants", "controls"}},
    )
    rows = []
    if len(game["mutants"]) < 10 or len(game["controls"]) < 5:
        raise ValueError(f"Insufficient cases for {game['slug']}")
    for role, entries in (("mutant", game["mutants"]), ("control", game["controls"])):
        for i, item in enumerate(entries):
            family = item.get("family")
            if archived_families is not None and family not in archived_families:
                continue
            identifier_index = i
            if replacements and family in replacements:
                item = replacements[family]
                identifier_index = f"v2-{i}"
            ident = case_id(game["slug"], role, identifier_index)
            model, before = edited(base, item["edits"])
            ref = Reference(model)
            witness = item["witness"]
            assertion = item["check"]
            states, accepted = ref.replay(witness)
            if not ref.check(witness, assertion):
                raise ValueError(
                    f"{game['slug']} {item['title']} {role} failed independently: {ref.assertions(witness)}"
                )
            if role == "mutant" and (
                clean.check(witness, assertion) or not all(accepted[:-1])
            ):
                raise ValueError(
                    f"{game['slug']} {item['title']}: clean also matches or unreachable prefix {accepted}"
                )
            source = dump(model)
            (ROOT / "mutations" / f"{ident}.yaml").write_text(source)
            rows.append(
                {
                    "id": ident,
                    "role": role,
                    "game": game["slug"],
                    "source": game["source"],
                    "edition": game["edition"],
                    "split": "archive-validation"
                    if archived_families
                    else game["split"],
                    "sha256": hashlib.sha256(source.encode()).hexdigest(),
                    **item,
                    "original_values": before,
                    "expected_detection": item.get("abnormal", "no defect"),
                    "reference_decisions": accepted,
                    "reference_states": states,
                }
            )
    save(ROOT / "ground_truth" / rows[0]["split"] / (game["slug"] + ".json"), rows)
    return rows


def build(splits):
    rows = []
    for module, available in CATALOG.items():
        if not available.intersection(splits):
            continue
        for game in importlib.import_module("catalog." + module).GAMES:
            if module == "final_games":
                game = {**game, "split": "first-final"}
            if game["slug"] == "coup" and {
                "validation",
                "archive-validation",
            }.intersection(splits):
                from catalog.validation_replacements import replacement_mutants

                replacements = replacement_mutants()
                if "archive-validation" in splits:
                    rows.extend(materialize(game, archived_families=set(replacements)))
                if "validation" in splits:
                    rows.extend(materialize(game, replacements=replacements))
            elif game["split"] in splits:
                rows.extend(materialize(game))
    families = {}
    for path in sorted(
        p for split in splits for p in (ROOT / "ground_truth" / split).glob("*.json")
    ):
        for item in json.loads(path.read_text()):
            if "family" in item:
                previous = families.setdefault(item["family"], item["split"])
                if previous != item["split"]:
                    raise ValueError("Mutation family crosses split: " + item["family"])
    return rows

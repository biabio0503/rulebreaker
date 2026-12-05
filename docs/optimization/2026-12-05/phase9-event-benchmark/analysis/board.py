"""Read only the five public V2 captures and the associated public input builders."""

import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[5]
PUBLIC = ROOT / "docs/optimization/2026-12-05/phase8/public-final"


def spread(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return {"n": 0, "min": None, "median": None, "max": None}
    return {
        "n": len(values),
        "min": values[0],
        "median": median(values),
        "max": values[-1],
    }


def contract_scope(model, props):
    """Count declared state names explicitly referenced by supplied B predicates."""
    state = set(model["state"])
    names = set()
    kinds = Counter()
    for p in props:
        kinds[p["kind"]] += 1
        # Walk the value-bearing contract fields, excluding its source, ID and commentary.
        for key, value in p.items():
            if key in {"source", "id", "description", "kind", "action", "criterion"}:
                continue
            for token in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", json.dumps(value)):
                names.add(re.sub(r"^(pre_|post_|prev_)", "", token))
    return {
        "fields_named": len(names & state),
        "field_count": len(state),
        "kinds": dict(kinds),
    }


def site_group(paths):
    if len(paths) > 1:
        return "multisite"
    parts = paths[0] if paths else []
    if "guard" in parts:
        return "single_guard"
    if "effects" in parts:
        return "single_effect"
    return "other_site"


def length_band(length):
    if not length:
        return "no_registered_finite_word"
    return "word_1_2" if length <= 2 else "word_3_plus"


def stratum(states, properties):
    return (
        "states_1_64" if states <= 64 else "states_65_plus",
        "duties_0_2" if properties <= 2 else "duties_3_plus",
    )


def board():
    import yaml

    sys.path.insert(0, str(ROOT / "benchmarks/v2"))
    from panels import panel_trials

    metrics = json.loads((PUBLIC / "metrics.json").read_text())
    cases = []
    for panel, name, splits in [
        ("legacy", "crosswalk", ("dev", "validation", "final")),
        ("new", "v2", ("dev", "validation")),
    ]:
        for split in splits:
            capture = PUBLIC / "capture" / f"{name}-{split}"
            rows = json.loads(gzip.decompress((capture / "rows.json.gz").read_bytes()))
            trials = {t.key: t for t in panel_trials(panel, split)}
            for row in rows:
                if row["mode"] != "intent":
                    continue
                trial = trials[row["id"]]
                model = yaml.safe_load(trial.candidate)
                props = trial.properties
                scope = contract_scope(model, props)
                witness = (
                    trial.baseline["witness"]
                    if trial.baseline and row["positive"]
                    else None
                )
                cases.append(
                    {
                        "positive": row["positive"],
                        "detected": row["detected"],
                        "actions": len(model["actions"]),
                        "variables": len(model["state"]),
                        "actors": len(model["actors"]),
                        "states": row["states"],
                        "site": site_group([p.split(".") for p in trial.edits]),
                        "model_assertions": len(model.get("invariants", []))
                        + len(model.get("obligations", [])),
                        "obligations": len(props),
                        "fields_named": scope["fields_named"],
                        "kinds": scope["kinds"],
                        "witness": len(witness) if witness is not None else None,
                    }
                )
    assert len(cases) == 162 and sum(c["positive"] for c in cases) == 107
    cells = {}
    for c in cases:
        if c["positive"]:
            states, duties = stratum(c["states"], c["obligations"])
            for key in (
                states,
                duties,
                states + "/" + duties,
                c["site"],
                length_band(c["witness"]),
            ):
                cell = cells.setdefault(key, [0, 0])
                cell[0] += c["detected"]
                cell[1] += 1
    fields = (
        "actions",
        "variables",
        "actors",
        "states",
        "model_assertions",
        "obligations",
        "fields_named",
        "witness",
    )
    kinds = Counter()
    for c in cases:
        kinds.update(c["kinds"])
    return {
        "source": "fb922c7, phase8/public-final, crosswalk dev/validation/public-final + v2 dev/validation",
        "mode": {k: metrics["by_mode"][k] for k in ("A", "B")},
        "panels": {
            k: v
            for k, v in metrics["by_panel_and_mode"].items()
            if not k.startswith("v1-")
        },
        "levels": {
            k: {
                level: v["recall"]
                for level, v in metrics["by_mode_and_level"][k].items()
            }
            for k in ("A", "B")
        },
        "categories": {
            k: {
                cat: v["recall"]
                for cat, v in metrics["by_mode_and_category"][k].items()
            }
            for k in ("A", "B")
        },
        "complexity_B": {k: spread(c[k] for c in cases) for k in fields},
        "B_static_field_exposure": [
            sum(c["fields_named"] for c in cases),
            sum(c["variables"] for c in cases),
        ],
        "B_duty_kind_instances": dict(kinds),
        "strata_B_positive": cells,
    }


if __name__ == "__main__":
    print(json.dumps(board(), ensure_ascii=False, indent=2))

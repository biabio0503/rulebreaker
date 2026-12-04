"""Verify the separately authored reference corrections after freezing blind runs.

These are supervised corrections, never proposed or consumed by the detector.
Each inverse edit is applied to the actual anonymous mutated input, checked against
the retained game, and passed through production compile/search/replay.
"""

import json
from copy import deepcopy

import yaml
from build import ROOT, dump, edited, save
from oracle import Reference, move
from rulebreak.dsl.compiler import compile_model
from rulebreak.engine import Engine, Move
from rulebreak.search import Bounds, run_hunt


def restore(model, base, edits):
    result = deepcopy(model)
    for path, _ in reversed(edits):
        target, original = result, base
        parts = path.split(".")
        for key in parts[:-1]:
            if isinstance(original, list):
                idx = (
                    int(key)
                    if key.isdigit()
                    else next(i for i, a in enumerate(original) if a["id"] == key)
                )
                original, target = original[idx], target[idx]
            else:
                original, target = original[key], target[key]
        key = int(parts[-1]) if isinstance(original, list) else parts[-1]
        if isinstance(original, list) or key in original:
            target[key] = deepcopy(original[key])
        else:
            del target[key]
    return result


def check_trace(model, path):
    reference = Reference(model)
    states, accepted = reference.replay(path)
    engine = Engine(compile_model(dump(model)))
    word = [move(m, reference.default) for m in path]
    replay = engine.replay(
        Move(m["actor"], m["action"], tuple(m["params"].items())) for m in word
    )
    observed = []
    for state in (engine.initial, *(s.after for s in replay.steps)):
        frame = {}
        for a in engine.actors:
            sn = engine.snapshot(state, a)
            frame[a] = {**sn["state"], **sn["contribution"], "reward": sn["reward"]}
        observed.append(frame)
    return observed == states and accepted == [s.allowed for s in replay.steps]


def main():
    result = []
    for file in sorted((ROOT / "ground_truth").glob("*/*.json")):
        cases = json.loads(file.read_text())
        base = yaml.safe_load(
            (ROOT / "games" / cases[0]["game"] / "model.yaml").read_text()
        )
        normal_cases = cases
        if cases[0]["split"] == "archive-validation":
            normal_cases = json.loads(
                (ROOT / "ground_truth" / "validation" / file.name).read_text()
            )
        controls = [r for r in normal_cases if r["role"] == "control"]
        assert len(controls) >= 5
        for case in (r for r in cases if r["role"] == "mutant"):
            policy = yaml.safe_load(
                (ROOT / "mutations" / (case["id"] + ".yaml")).read_text()
            )
            corrected = restore(policy, base, case["edits"])
            assert corrected == base, case["id"]
            ref = Reference(corrected)
            fixed = not ref.check(case["witness"], case["check"]) and check_trace(
                corrected, case["witness"]
            )
            protected = []
            for c in controls:
                position, _ = edited(corrected, c["edits"])
                protected.append(
                    check_trace(position, c["witness"])
                    and Reference(position).check(c["witness"], c["check"])
                )
            scan = run_hunt(Engine(compile_model(dump(corrected))), Bounds(8, 12000, 3))
            result.append(
                {
                    "id": case["id"],
                    "exact_restoration": corrected == base,
                    "witness_fixed": fixed,
                    "preserved": sum(protected),
                    "protected": len(controls),
                    "fresh_status": scan.status,
                    "fresh_findings": len(scan.violations)
                    + len(scan.pairs)
                    + len(scan.progress_findings),
                }
            )
    save(ROOT / "results" / "reference-corrections.json", result)


if __name__ == "__main__":
    main()

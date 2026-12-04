"""Audit corpus composition and identify edit templates that warrant human review."""

import ast
import json
from collections import defaultdict
from itertools import combinations

from build import ROOT, save


def shape(case):
    # Preserve relationships among identifiers/constants across both sides.
    # Ignore game vocabulary. Generic shape collisions are review candidates,
    # even when the underlying mechanics or trigger histories differ.
    names, values = {}, {}

    def atom(v):
        if isinstance(v, str):
            return names.setdefault(v, "v" + str(len(names)))
        if isinstance(v, bool) or v is None:
            return str(v)
        return values.setdefault(v, "k" + str(len(values)))

    def tree(n):
        if isinstance(n, ast.Name):
            return atom(n.id)
        if isinstance(n, ast.Constant):
            return atom(n.value)
        return [type(n).__name__, *[tree(c) for c in ast.iter_child_nodes(n)]]

    def norm(v):
        if isinstance(v, list):
            return [norm(x) for x in v]
        if isinstance(v, dict):
            return {k: norm(x) for k, x in sorted(v.items())}
        if isinstance(v, str):
            return tree(ast.parse(v.strip(), mode="eval").body)
        return atom(v)

    operations = []
    for (path, old), (_, new) in zip(
        case["original_values"], case["edits"], strict=True
    ):
        parts = path.split(".")
        if parts[0] == "actions":
            parts[1] = "action"
            if len(parts) > 3 and parts[2] == "effects":
                parts[3] = "slot"
        operations.append([parts, norm(old), norm(new)])
    return json.dumps(operations, sort_keys=True)


def audit(splits):
    cases = [
        r
        for s in splits
        for f in sorted((ROOT / "ground_truth" / s).glob("*.json"))
        for r in json.loads(f.read_text())
    ]
    by_key = defaultdict(list)
    for case in cases:
        if case["role"] == "mutant":
            by_key[shape(case)].append(case)
    collisions = []
    for items in by_key.values():
        for a, b in combinations(items, 2):
            if a["split"] != b["split"]:
                collisions.append(
                    [
                        {
                            "id": c["id"],
                            "game": c["game"],
                            "title": c["title"],
                            "condition": c["condition"],
                            "category": c["category"],
                            "witness": c["witness"],
                            "family": c["family"],
                        }
                        for c in (a, b)
                    ]
                )
    duplicate_sources = defaultdict(list)
    for c in cases:
        duplicate_sources[c["sha256"]].append(c)
    across = [v for v in duplicate_sources.values() if len({r["split"] for r in v}) > 1]
    families = defaultdict(set)
    for c in cases:
        if "family" in c:
            families[c["family"]].add(c["split"])
    return {
        "case_count": len(cases),
        "unique_yaml": len(duplicate_sources),
        "duplicate_inputs_across_splits": [[r["id"] for r in a] for a in across],
        "family_id_overlap": [k for k, v in families.items() if len(v) > 1],
        "structural_review_pairs": collisions,
    }


if __name__ == "__main__":
    save(ROOT / "results" / "family-audit.json", audit(["dev", "validation", "final"]))

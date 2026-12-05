"""Validate submitted edits against the immutable input before considering a repaired model."""

from copy import deepcopy
from itertools import combinations

from evaluation_common import key


def defaults(model):
    tree = deepcopy(model)
    for k, value in (
        ("context", []),
        ("normal_paths", []),
        ("invariants", []),
        ("patch_allowlist", []),
        ("obligations", []),
        ("terminal", False),
        ("endpoint", True),
    ):
        tree.setdefault(k, value)
    for field in tree["state"].values():
        field.setdefault("scope", "actor")
        if field.get("type") == "enum":
            field.setdefault("labels", {})
    for act in tree["actions"]:
        act.setdefault("params", {})
        act.setdefault("guard", True)
        for param in act["params"].values():
            if param.get("type") == "enum":
                param.setdefault("labels", {})
        for effect in act["effects"]:
            effect.setdefault("if", True)
    return tree


def apply(base, edits):
    tree = deepcopy(base)
    seen = []
    for edit in edits:
        path = tuple(edit["path"])
        if not path or any(
            path[: len(old)] == old or old[: len(path)] == path for old in seen
        ):
            raise ValueError("Overlapping edit paths")
        seen.append(path)
        parent = tree
        for part in path[:-1]:
            parent = parent[part]
        k = path[-1]
        if isinstance(parent, list):
            if type(k) is not int or not 0 <= k <= len(parent):
                raise ValueError("Invalid list edit")
            before = parent[k] if k < len(parent) else None
        else:
            before = parent.get(k)
        if key(before) != key(edit["before"]) or key(before) == key(edit["after"]):
            raise ValueError("Edit does not describe the original value")
        if isinstance(parent, list) and k == len(parent):
            parent.append(edit["after"])
        else:
            parent[k] = edit["after"]
    return tree


def exact_script(base, fixed, edits):
    if not edits or len(edits) > 8:
        return False
    try:
        return key(apply(defaults(base), edits)) == key(defaults(fixed))
    except (KeyError, IndexError, TypeError, ValueError):
        return False


def proper_subsets(base, edits):
    for size in range(len(edits)):
        for subset in combinations(edits, size):
            yield apply(defaults(base), subset)

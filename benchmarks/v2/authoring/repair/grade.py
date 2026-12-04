"""Replay submitted A witnesses and check the top edit against both finite models."""

from collections import deque
from itertools import combinations

import yaml
from panel import Table, expression, key
from repair_audit import apply, defaults


def normalized(tree):
    result = defaults(tree)
    for prop in result.get("obligations", []):
        for field, fallback in (
            ("basis", "intent"),
            ("expect", True),
            ("when", True),
            ("exempt_when", False),
            ("fields", []),
            ("weights", {}),
            ("params", {}),
            ("balance", 0),
        ):
            prop.setdefault(field, fallback)
    if "game" in result:
        for field, fallback in (("components", []), ("roles", {})):
            result["game"].setdefault(field, fallback)
    return result


def duty(table, prop, state, choice=None):
    """Return violated expected/actual values; reachability is checked graph-wide."""
    actor = prop.get("actor") or next(iter(state))
    kind = prop["kind"]
    if kind == "reachability":
        reaches = any(expression(prop["expect"], s[actor]) for s in table.states())
        return None if reaches else (True, False)
    if (
        choice is None
        or prop.get("action", choice[1]) != choice[1]
        or prop.get("actor", choice[0]) != choice[0]
    ):
        return None
    row = state[choice[0]]
    if not expression(prop.get("when", True), row):
        return None
    after, ok, _ = table.try_move(state, choice)
    if kind == "permission":
        expected, actual = expression(prop["expect"], row), ok
    elif kind == "resource_conservation" and ok:

        def total(position):
            return sum(
                view[name] * prop.get("weights", {}).get(name, 1)
                for i, view in enumerate(position.values())
                for name in prop["fields"]
                if i == 0 or table.model["state"][name].get("scope") != "shared"
            )

        expected = total(state) + expression(prop.get("balance", 0), row)
        actual = total(after)
    else:
        return None
    return None if expected == actual else (expected, actual)


def holds(table):
    prop = table.model["obligations"][0]
    if prop["kind"] == "reachability":
        return duty(table, prop, table.initial) is None
    return all(
        duty(table, prop, s, m) is None for s in table.states() for m in table.choices
    )


def witnessed(table, w):
    if w.get("certainty") != "CONFIRMED" or w.get("basis") != "explicit":
        return False
    prop = table.model["obligations"][0]
    if (
        w.get("property_id") != prop["id"]
        or w.get("kind") != prop["kind"]
        or w.get("source") != prop["source"]
    ):
        return False
    if w.get("actor") not in table.model["actors"]:
        return False
    if not any(
        loc["side"] == "candidate" and loc["path"][:2] == ["obligations", 0]
        for loc in w.get("locations", [])
    ):
        return False
    state = table.initial
    if key(w["initial"]) != key(table.views(state)):
        return False
    moves = w["moves"]
    frames = w["trace"]
    if len(moves) != len(frames):
        return False
    choice = None
    prior = state
    for i, (move, frame) in enumerate(zip(moves, frames, strict=True)):
        choice = (move["actor"], move["action"])
        if move.get("params") or choice not in table.choices:
            return False
        prior = state
        state, ok, why = table.try_move(prior, choice)
        if not ok and i < len(moves) - 1:
            return False
        wanted = {
            "allowed": ok,
            "reason": why,
            "before": table.views(prior),
            "after": table.views(state),
        }
        if key(frame) != key(wanted):
            return False
    if choice and choice[0] != w["actor"]:
        return False
    actual = duty(table, prop, prior, choice)
    return actual is not None and key(list(actual)) == key([w["expected"], w["actual"]])


def protected(original, ref, fixed):
    """Replay the reference prefixes; protect previously matching legal decisions."""
    pending = deque([(original.initial, ref.initial, fixed.initial)])
    checked = matched = 0
    seen = set()
    exercised = set()
    while pending:
        a, r, f = pending.popleft()
        marker = key([a, r, f])
        if marker in seen:
            continue
        if len(seen) >= 12000:
            raise ValueError("Protection state limit")
        seen.add(marker)
        for choice in ref.choices:
            new_ref, ref_ok, _ = ref.try_move(r, choice)
            if not ref_ok:
                continue
            exercised.add(choice[1])
            new_a, a_ok, _ = original.try_move(a, choice)
            if choice not in fixed.choices:
                return 0, 1, exercised
            new_f, f_ok, _ = fixed.try_move(f, choice)
            if (
                a_ok
                and original.visible(a) == ref.visible(r)
                and original.visible(new_a) == ref.visible(new_ref)
            ):
                checked += 1
                matched += int(
                    f_ok
                    and fixed.visible(f) == ref.visible(r)
                    and fixed.visible(new_f) == ref.visible(new_ref)
                )
            pending.append((new_a, new_ref, new_f))
    return matched, checked, exercised


def grade(case, detection, repair):
    from panel import equivalent

    game, family, candidate, ref, positive = case
    status = detection.get("status")
    supported = status in {
        "PROVEN",
        "CONFIRMED",
        "POTENTIAL_RISK",
        "NEEDS_INTENT",
        "BOUNDED_NO_FINDING",
    }
    assert holds(ref)
    target = (not holds(candidate)) and positive
    claims = detection.get("findings", [])
    confirmed = [w for w in claims if w.get("certainty") == "CONFIRMED"]
    valid = [witnessed(candidate, w) for w in confirmed]
    row = {
        "game": game,
        "feature": family,
        "positive": positive,
        "declared_breach": target,
        "status": status,
        "reason": detection.get("reason"),
        "supported_observation": supported,
        "reproduced": bool(target and any(valid)),
        "reported": len(confirmed),
        "replayed_and_attributed": sum(valid) if target else 0,
        "offered": bool(repair.get("candidates")),
        "accepted": False,
        "strict": False,
        "normal_checked": 0,
        "normal_preserved": 0,
        "equivalent": False,
        "repair_status": repair.get("status"),
        "repair_reason": repair.get("reason"),
    }
    if not row["offered"]:
        return row
    patch = repair["candidates"][0]
    row["accepted"] = patch.get("verification") == "PROVEN"
    try:
        edits = patch["edits"]
        if (
            not edits
            or len(edits) > 8
            or any(e["path"][0] in {"obligations", "invariants"} for e in edits)
        ):
            return row
        base = normalized(candidate.model)
        fixed = Table(yaml.safe_load(patch["source"]), game)
        if key(apply(base, edits)) != key(normalized(fixed.model)):
            return row
        same = equivalent(ref, fixed)
        passed, total, exercised = protected(candidate, ref, fixed)
        sites = {
            base["actions"][e["path"][1]]["id"]
            for e in edits
            if e["path"][0] == "actions"
        }
        # Top candidate cannot get credit for deleting a choice, avoiding the duty
        # or touching a feature without any independently exercised reference path.
        minimal = same and all(
            not equivalent(Table(apply(base, ss), game), ref)
            for n in range(len(edits))
            for ss in combinations(edits, n)
        )
        row.update(
            equivalent=same,
            normal_preserved=passed,
            normal_checked=total,
            strict=bool(
                row["accepted"]
                and row["reproduced"]
                and holds(fixed)
                and minimal
                and exercised
                and sites <= exercised
                and passed == total
            ),
        )
    except (ValueError, KeyError, TypeError, IndexError):
        row["malformed_candidate"] = True
    return row

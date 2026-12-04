"""Independent fixed-size SMT encoding of the club; run in the isolated Z3 env."""

import json
from importlib.metadata import version

import z3
from club_oracle import DEPTH, Scope, enumerate_club

# STOP pads shorter words. A stopped word cannot subsequently resume.
STOP, JOIN, ATTEND, LEAVE = range(4)


def optimum(scope: Scope, attends: int, normal: bool) -> int | None:
    """Maximize one reward ledger with the requested normal policy and contribution."""
    opt = z3.Optimize()
    opt.set(timeout=10000)
    actions = [z3.Int(f"action_{t}") for t in range(DEPTH)]
    active = z3.BoolVal(False)
    in_period = z3.BoolVal(False)
    ever = z3.BoolVal(False)
    total = z3.IntVal(0)

    for t, action in enumerate(actions):
        opt.add(action >= STOP, action <= LEAVE)
        if t:
            opt.add(z3.Implies(actions[t - 1] == STOP, action == STOP))
        opt.add(z3.Implies(action == JOIN, z3.Not(active)))
        opt.add(z3.Implies(z3.Or(action == ATTEND, action == LEAVE), active))
        paid = in_period if scope == "membership" else ever
        total += z3.If(action == ATTEND, 10 + z3.If(paid, 0, 20), 0)
        in_period = z3.If(action == JOIN, False, z3.Or(action == ATTEND, in_period))
        ever = z3.Or(ever, action == ATTEND)
        active = z3.Or(action == JOIN, z3.And(action != LEAVE, active))

    opt.add(active, z3.Sum([z3.If(a == ATTEND, 1, 0) for a in actions]) == attends)
    has_leave = z3.Or([a == LEAVE for a in actions])
    opt.add(z3.Not(has_leave) if normal else has_leave)
    target = opt.maximize(total)
    status = opt.check()
    if status == z3.unsat:
        return None
    if status != z3.sat:
        raise RuntimeError(f"Incomplete solver run: {opt.reason_unknown()}")
    lower, upper = target.lower(), target.upper()
    if not z3.eq(lower, upper):
        raise RuntimeError(f"Open optimization bounds: {lower} .. {upper}")
    return lower.as_long()


def compare() -> dict:
    """Check every attainable and unattainable class against the word oracle."""
    results = []
    for scope in ("membership", "lifetime"):
        reference = enumerate_club(scope)
        for count in range(DEPTH + 1):
            row = next((r for r in reference["rows"] if r["attended"] == count), {})
            actual = {}
            for normal, name in [(True, "normal"), (False, "alternative")]:
                expected = row[name]["reward"] if row.get(name) else None
                actual[name] = optimum(scope, count, normal)
                if actual[name] != expected:
                    raise AssertionError((scope, count, normal, expected, actual[name]))
            results.append({"scope": scope, "attended": count, **actual})
    return {
        "z3_solver_package": version("z3-solver"),
        "z3_engine": z3.get_version_string(),
        "depth": DEPTH,
        "checked_optimization_problems": len(results) * 2,
        "rows": results,
    }


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))

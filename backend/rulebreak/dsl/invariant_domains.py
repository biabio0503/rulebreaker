"""Necessary single-field domains of alternative cases in a state assertion."""

from .expressions import Expr, Scalar
from .schema import EnumField, Model, Range


def necessary_values(expr: Expr) -> dict[str, set[Scalar]]:
    """Project literal equalities conservatively; an absent field is unconstrained."""
    if expr.op == "eq":
        left, right = expr.children
        if right.op == "name":
            left, right = right, left
        if left.op == "name" and right.op == "literal":
            return {str(left.value): {right.value}}
    if expr.op not in {"and", "or"}:
        return {}
    first, *rest = expr.children
    result = necessary_values(first)
    for child in rest:
        other = necessary_values(child)
        if expr.op == "or":
            result = {k: result[k] | other[k] for k in result.keys() & other.keys()}
        else:
            for name, values in other.items():
                result[name] = result[name] & values if name in result else values
    return result


def alternative_domains(expr: Expr) -> dict[str, set[Scalar]]:
    """Fields for which alternative branches require one of several literal values."""
    return {
        name: values
        for name, values in necessary_values(expr).items()
        if len(values) > 1
    }


def still_possible(
    domains: dict[str, set[Scalar]], observed: dict[str, Scalar], model: Model
) -> dict[str, set[Scalar]]:
    """Keep fields that fit the first witness and admit an out-of-set value."""

    def can_leave(name: str, values: set[Scalar]) -> bool:
        field = model.state.get(name) or model.contribution.get(name)
        if name == "reward":
            field = model.reward
        if isinstance(field, Range):
            covered = sum(
                isinstance(v, int) and field.min <= v <= field.max for v in values
            )
            return covered < field.max - field.min + 1
        if isinstance(field, EnumField):
            return any(v not in values for v in field.values)
        if field is not None:
            return not {True, False}.issubset(values)
        # The contextual actor is constant for this witness; verdicts can change.
        return name == "game_result" and not {
            "undecided",
            "win",
            "loss",
            "draw",
        }.issubset(values)

    return {
        name: allowed
        for name, allowed in domains.items()
        if observed[name] in allowed and can_leave(name, allowed)
    }

"""Expose the execution parser's typed tree for local structured rule editing."""

from __future__ import annotations

from typing import Literal, cast

from fastapi import APIRouter
from pydantic import Field, model_validator

from rulebreak.api.models import DTO
from rulebreak.dsl.expressions import Expr, Scalar, TypeSpec, parse_expression
from rulebreak.dsl.schema import Expression, Name
from rulebreak.dsl.source import CompileError

router = APIRouter(prefix="/api/v1/expressions")
ScalarType = Literal["bool", "int", "enum"]
Operator = Literal[
    "name",
    "literal",
    "not",
    "neg",
    "and",
    "or",
    "add",
    "sub",
    "eq",
    "ne",
    "lt",
    "le",
    "gt",
    "ge",
]


class ExpressionDomain(DTO):
    type: ScalarType
    values: list[Name] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def finite_domain(self) -> ExpressionDomain:
        if (self.type == "enum") != bool(self.values) or len(self.values) != len(
            set(self.values)
        ):
            raise ValueError("Only an enum takes distinct, nonempty values.")
        return self

    def spec(self) -> TypeSpec:
        return TypeSpec(self.type, tuple(sorted(self.values)))


class ParseExpression(DTO):
    expression: Expression
    # Transition checks can expose each ledger or state field at three instants.
    symbols: dict[str, ExpressionDomain] = Field(max_length=320)
    expected: ExpressionDomain


class ExprNode(DTO):
    op: Operator
    type: ScalarType
    value: Scalar | None = Field(default=None, exclude_if=lambda value: value is None)
    children: list[ExprNode]

    @classmethod
    def from_expr(cls, expr: Expr) -> ExprNode:
        return cls(
            op=cast(Operator, expr.op),
            type=cast(ScalarType, expr.kind.kind),
            value=expr.value if expr.op in {"literal", "name"} else None,
            children=[cls.from_expr(child) for child in expr.children],
        )


@router.post("/parse")
def parse(data: ParseExpression) -> ExprNode:
    symbols = {name: domain.spec() for name, domain in data.symbols.items()}
    try:
        expr = parse_expression(data.expression, symbols, data.expected.spec())
    except ValueError as exc:
        raise CompileError("INVALID_RULE", str(exc), ("expression",)) from None
    return ExprNode.from_expr(expr)

"""Compile the finite scalar DSL to data and interpret it against a read-only snapshot."""

from __future__ import annotations

import ast
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeAlias, cast

Scalar: TypeAlias = bool | int | str
SemanticKey: TypeAlias = tuple["str | int | bool | SemanticKey", ...]
LOW, HIGH = -(2**31), 2**31 - 1


class ObservedValues(dict[str, Scalar]):
    """Record names actually evaluated, including expression short-circuiting."""

    def __init__(self, values: dict[str, Scalar]):
        super().__init__(values)
        self.reads: set[str] = set()

    def __getitem__(self, name: str) -> Scalar:
        self.reads.add(name)
        return super().__getitem__(name)


@dataclass(frozen=True, slots=True)
class TypeSpec:
    """Scalar domain. An enum carries the full set of legal named values."""

    kind: str
    values: tuple[str, ...] = ()


BOOL, INT = TypeSpec("bool"), TypeSpec("int")


def _integer(value: int) -> int:
    if not LOW <= value <= HIGH:
        raise ValueError("integer exceeds signed 32-bit range")
    return value


def _check(value: Scalar, kind: TypeSpec) -> Scalar:
    if kind == INT and type(value) is int:
        return _integer(value)
    if kind == BOOL and type(value) is bool:
        return value
    if kind.kind == "enum" and type(value) is str and value in kind.values:
        return value
    raise ValueError(f"expected a value in the {kind.kind} domain")


@dataclass(frozen=True, slots=True)
class Expr:
    """Immutable typed expression with deterministic, JSON-serializable identity."""

    op: str
    kind: TypeSpec
    value: Scalar = False
    children: tuple[Expr, ...] = ()

    @property
    def key(self) -> SemanticKey:
        """Identify the parsed operation, excluding formatting and source positions."""
        if self.op in {"literal", "name"}:
            return (self.op, self.kind.kind, self.kind.values, self.value)
        return (self.op, *(child.key for child in self.children))

    @property
    def refs(self) -> frozenset[str]:
        """Return all statically referenced names, including short-circuited operands."""
        if self.op == "name":
            return frozenset((cast(str, self.value),))
        return frozenset(name for child in self.children for name in child.refs)

    def evaluate(self, env: Mapping[str, Scalar]) -> Scalar:
        """Read from one snapshot. Missing names, invalid values and overflow reject."""
        if self.op == "literal":
            return self.value
        if self.op == "name":
            name = cast(str, self.value)
            if name not in env:
                raise ValueError(f"missing snapshot variable '{name}'")
            return _check(env[name], self.kind)
        if self.op == "and":
            return all(child.evaluate(env) for child in self.children)
        if self.op == "or":
            return any(child.evaluate(env) for child in self.children)
        left = self.children[0].evaluate(env)
        if self.op == "not":
            return not left
        if self.op == "neg":
            return _integer(-cast(int, left))
        right = self.children[1].evaluate(env)
        if self.op == "eq":
            return left == right
        if self.op == "ne":
            return left != right
        a, b = cast(int, left), cast(int, right)
        if self.op == "add":
            return _integer(a + b)
        if self.op == "sub":
            return _integer(a - b)
        if self.op == "lt":
            return a < b
        if self.op == "le":
            return a <= b
        if self.op == "gt":
            return a > b
        if self.op == "ge":
            return a >= b
        raise ValueError("unknown compiled operator")


# Tokens accepted by the DSL. Lexical screening bounds work before Python's parser
# and excludes comments, adjacent strings, numeric extensions and identifier folding.
_TOKEN = re.compile(
    r"""[ \t]+|[A-Za-z_][A-Za-z0-9_]*|[0-9]+|'[A-Za-z_][A-Za-z0-9_]*'|"[A-Za-z_][A-Za-z0-9_]*"|==|!=|<=|>=|[()+<>-]"""
)
_COMPARISONS = {
    ast.Eq: "eq",
    ast.NotEq: "ne",
    ast.Lt: "lt",
    ast.LtE: "le",
    ast.Gt: "gt",
    ast.GtE: "ge",
}


def _syntax(source: str) -> ast.expr:
    if not 1 <= len(source) <= 1024:
        raise ValueError("expression must contain 1 to 1024 characters")
    pos = depth = count = 0
    tokens: list[str] = []
    while pos < len(source):
        match = _TOKEN.match(source, pos)
        if match is None:
            raise ValueError(f"unsupported token at column {pos + 1}")
        token = match[0]
        pos = match.end()
        if token.isspace():
            continue
        count += 1
        depth += (token == "(") - (token == ")")
        if count > 128 or depth > 32:
            raise ValueError("expression exceeds token or nesting limit")
        if token[0] in "\"'" and tokens and tokens[-1][0] in "\"'":
            raise ValueError("use one quoted enum value")
        tokens.append(token)
    try:
        # Keep token boundaries so Python cannot combine 0 + xF or r + 'idle'.
        return ast.parse(" ".join(tokens), mode="eval").body
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("invalid expression syntax") from exc


class _Compiler:
    def __init__(self, symbols: Mapping[str, TypeSpec], actors: tuple[str, ...]):
        self.symbols = symbols
        self.actors = actors

    def build(self, node: ast.expr, expected: TypeSpec | None = None) -> Expr:
        result = self._node(node, expected)
        if expected is not None and result.kind != expected:
            raise ValueError(f"expected {expected.kind}, got {result.kind.kind}")
        return result

    def _literal(self, value: Scalar, expected: TypeSpec | None) -> Expr:
        if isinstance(value, str):
            kind = expected
            if kind is None:
                matching = {t for t in self.symbols.values() if value in t.values}
                if len(matching) != 1:
                    raise ValueError(
                        "enum literal requires an unambiguous declared domain"
                    )
                kind = matching.pop()
        else:
            kind = BOOL if type(value) is bool else INT
        return Expr("literal", kind, _check(value, kind))

    def _comparison(self, node: ast.Compare) -> Expr:
        chain = []
        left_node = node.left
        for op, right_node in zip(node.ops, node.comparators, strict=True):
            name = _COMPARISONS.get(type(op))
            if name is None:
                raise ValueError("use an equality or integer ordering comparison")
            # In a literal-on-left comparison, bind the named operand's enum domain.
            if isinstance(left_node, ast.Constant) and isinstance(left_node.value, str):
                right = self.build(right_node)
                left = self.build(left_node, right.kind)
            else:
                left = self.build(left_node)
                right = self.build(right_node, left.kind)
            if name not in {"eq", "ne"} and left.kind != INT:
                raise ValueError("ordering requires integers")
            chain.append(Expr(name, BOOL, children=(left, right)))
            left_node = right_node
        return chain[0] if len(chain) == 1 else Expr("and", BOOL, children=tuple(chain))

    def _node(self, node: ast.expr, expected: TypeSpec | None) -> Expr:
        if isinstance(node, ast.Constant) and type(node.value) in (bool, int, str):
            return self._literal(cast(Scalar, node.value), expected)
        if isinstance(node, ast.Name):
            if node.id in {"true", "false"}:
                return Expr("literal", BOOL, node.id == "true")
            if (
                node.id == "active_player"
                and node.id not in self.symbols
                and self.actors
            ):
                return Expr("name", TypeSpec("enum", self.actors), node.id)
            if node.id not in self.symbols:
                raise ValueError(f"unknown variable '{node.id}'")
            return Expr("name", self.symbols[node.id], node.id)
        if isinstance(node, ast.BoolOp):
            name = "and" if isinstance(node.op, ast.And) else "or"
            return Expr(
                name, BOOL, children=tuple(self.build(n, BOOL) for n in node.values)
            )
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.Not):
                return Expr("not", BOOL, children=(self.build(node.operand, BOOL),))
            if isinstance(node.op, (ast.USub, ast.UAdd)):
                # The negative int32 endpoint has no positive int32 counterpart.
                if (
                    isinstance(node.operand, ast.Constant)
                    and type(node.operand.value) is int
                ):
                    value = node.operand.value
                    return self._literal(
                        -value if isinstance(node.op, ast.USub) else value, INT
                    )
                operand = self.build(node.operand, INT)
                return (
                    Expr("neg", INT, children=(operand,))
                    if isinstance(node.op, ast.USub)
                    else operand
                )
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
            name = "add" if isinstance(node.op, ast.Add) else "sub"
            return Expr(
                name,
                INT,
                children=(self.build(node.left, INT), self.build(node.right, INT)),
            )
        if isinstance(node, ast.Compare):
            return self._comparison(node)
        raise ValueError(
            "unsupported expression; use a literal, variable or scalar operator"
        )


def parse_expression(
    value: Scalar,
    symbols: Mapping[str, TypeSpec],
    expected: TypeSpec,
    *,
    actors: tuple[str, ...] = (),
) -> Expr:
    """Type-check scalar input against declared names and a required result domain."""
    if type(value) is bool or type(value) is int:
        return Expr("literal", expected, _check(value, expected))
    if type(value) is not str:
        raise ValueError("expected an expression string, boolean or integer")
    return _Compiler(symbols, actors).build(_syntax(value), expected)

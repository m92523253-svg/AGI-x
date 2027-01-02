"""Restricted exact symbolic expressions; never evaluates Python source."""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Mapping

from .exact import as_fraction

_MAX_POWER = 64
_DECIMAL = re.compile(r"^(?:\d+(?:\.\d*)?|\.\d+)$")


@dataclass(frozen=True)
class Expr:
    op: str
    value: Fraction | str | None = None
    left: "Expr | None" = None
    right: "Expr | None" = None


def _number(node: ast.Constant, source: str) -> Fraction:
    if isinstance(node.value, bool):
        raise ValueError("boolean literals are not mathematical numbers")
    if isinstance(node.value, int):
        return Fraction(node.value)
    if isinstance(node.value, float):
        literal = ast.get_source_segment(source, node)
        if literal is None or not _DECIMAL.fullmatch(literal):
            raise ValueError("only finite decimal numeric literals are supported")
        return as_fraction(Decimal(literal))
    raise ValueError("unsupported constant")


def parse_expression(source: str, *, allowed_symbols: set[str] | None = None) -> Expr:
    """Parse arithmetic expressions with names, + - * / and bounded integer powers."""
    if not isinstance(source, str) or not source.strip():
        raise ValueError("expression must be a non-empty string")
    try:
        root = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError) as exc:
        raise ValueError("invalid mathematical expression") from exc
    allowed = allowed_symbols
    def build(node: ast.AST) -> Expr:
        if isinstance(node, ast.Constant):
            return Expr("const", _number(node, source))
        if isinstance(node, ast.Name):
            if allowed is not None and node.id not in allowed:
                raise ValueError(f"symbol {node.id!r} is not allowed")
            return Expr("symbol", node.id)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            child = build(node.operand)
            return simplify(child if isinstance(node.op, ast.UAdd) else Expr("neg", left=child))
        if isinstance(node, ast.BinOp):
            operations = {
                ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul",
                ast.Div: "div", ast.Pow: "pow",
            }
            op = operations.get(type(node.op))
            if op is None:
                raise ValueError("operator is outside the supported grammar")
            left, right = build(node.left), build(node.right)
            if op == "pow":
                if right.op != "const" or right.value.denominator != 1:
                    raise ValueError("power must be an integer literal")
                exponent = int(right.value)
                if exponent < 0 or exponent > _MAX_POWER:
                    raise ValueError(f"power must be between 0 and {_MAX_POWER}")
            return simplify(Expr(op, left=left, right=right))
        raise ValueError(f"syntax node {type(node).__name__} is not permitted")
    return build(root)


def simplify(expr: Expr) -> Expr:
    if expr.op in {"const", "symbol"}:
        return expr
    if expr.op == "neg":
        child = simplify(expr.left)
        if child.op == "const":
            return Expr("const", -child.value)
        if child.op == "neg":
            return child.left
        return Expr("neg", left=child)
    left, right = simplify(expr.left), simplify(expr.right)
    if left.op == right.op == "const":
        a, b = left.value, right.value
        if expr.op == "add": return Expr("const", a + b)
        if expr.op == "sub": return Expr("const", a - b)
        if expr.op == "mul": return Expr("const", a * b)
        if expr.op == "div":
            if b == 0: raise ZeroDivisionError("symbolic division by zero")
            return Expr("const", a / b)
        if expr.op == "pow": return Expr("const", a ** int(b))
    if expr.op == "add":
        if left.op == "const" and left.value == 0: return right
        if right.op == "const" and right.value == 0: return left
    if expr.op == "sub" and right.op == "const" and right.value == 0: return left
    if expr.op == "mul":
        if (left.op == "const" and left.value == 0) or (right.op == "const" and right.value == 0):
            return Expr("const", Fraction(0))
        if left.op == "const" and left.value == 1: return right
        if right.op == "const" and right.value == 1: return left
    if expr.op == "div" and right.op == "const" and right.value == 0:
        raise ZeroDivisionError("symbolic division by zero")
    if expr.op == "div" and right.op == "const" and right.value == 1: return left
    if expr.op == "pow":
        if right.value == 0: return Expr("const", Fraction(1))
        if right.value == 1: return left
    return Expr(expr.op, left=left, right=right)


def evaluate(expr: Expr, environment: Mapping[str, int | str | Decimal | Fraction]) -> Fraction:
    if expr.op == "const": return expr.value
    if expr.op == "symbol":
        if expr.value not in environment:
            raise KeyError(f"missing value for symbol {expr.value!r}")
        return as_fraction(environment[expr.value])
    if expr.op == "neg": return -evaluate(expr.left, environment)
    a, b = evaluate(expr.left, environment), evaluate(expr.right, environment)
    if expr.op == "add": return a + b
    if expr.op == "sub": return a - b
    if expr.op == "mul": return a * b
    if expr.op == "div":
        if b == 0: raise ZeroDivisionError("expression evaluates to division by zero")
        return a / b
    if expr.op == "pow": return a ** int(expr.right.value)
    raise ValueError(f"unknown expression operation {expr.op!r}")


def differentiate(expr: Expr, symbol: str) -> Expr:
    """Differentiate supported polynomial/rational-expression syntax formally."""
    if expr.op == "const": return Expr("const", Fraction(0))
    if expr.op == "symbol": return Expr("const", Fraction(1 if expr.value == symbol else 0))
    if expr.op == "neg": return simplify(Expr("neg", left=differentiate(expr.left, symbol)))
    u, v = expr.left, expr.right
    du, dv = differentiate(u, symbol), differentiate(v, symbol)
    if expr.op == "add": return simplify(Expr("add", left=du, right=dv))
    if expr.op == "sub": return simplify(Expr("sub", left=du, right=dv))
    if expr.op == "mul":
        return simplify(Expr("add", left=Expr("mul", left=du, right=v), right=Expr("mul", left=u, right=dv)))
    if expr.op == "div":
        numerator = Expr("sub", left=Expr("mul", left=du, right=v), right=Expr("mul", left=u, right=dv))
        denominator = Expr("pow", left=v, right=Expr("const", Fraction(2)))
        return simplify(Expr("div", left=numerator, right=denominator))
    if expr.op == "pow":
        exponent = int(v.value)
        if exponent == 0: return Expr("const", Fraction(0))
        return simplify(Expr("mul", left=Expr("mul", left=Expr("const", Fraction(exponent)), right=Expr("pow", left=u, right=Expr("const", Fraction(exponent - 1)))), right=du))
    raise ValueError(f"cannot differentiate operation {expr.op!r}")


def substitute(expr: Expr, replacements: Mapping[str, Expr]) -> Expr:
    if expr.op == "symbol": return replacements.get(expr.value, expr)
    if expr.op == "const": return expr
    if expr.op == "neg": return simplify(Expr("neg", left=substitute(expr.left, replacements)))
    return simplify(Expr(expr.op, left=substitute(expr.left, replacements), right=substitute(expr.right, replacements)))


def structurally_equivalent(left: Expr, right: Expr) -> bool:
    """Compare normalized syntax only; this is not a complete algebraic decision procedure."""
    return simplify(left) == simplify(right)

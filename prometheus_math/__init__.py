"""Deterministic mathematical primitives for PROMETHEUS."""

from .exact import (
    Polynomial,
    as_fraction,
    modular_inverse,
    modular_pow,
    rational_add,
    rational_div,
    rational_mul,
    rational_sub,
)

__all__ = [
    "Polynomial", "as_fraction", "modular_inverse", "modular_pow",
    "rational_add", "rational_div", "rational_mul", "rational_sub",
]

from .symbolic import (
    Expr,
    differentiate,
    evaluate,
    parse_expression,
    structurally_equivalent,
    substitute,
)

__all__ += [
    "Expr", "differentiate", "evaluate", "parse_expression",
    "structurally_equivalent", "substitute",
]

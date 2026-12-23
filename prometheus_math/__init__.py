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

"""Deterministic math task registry exposed by the PROMETHEUS API."""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Mapping

from prometheus_math.exact import (
    Polynomial, as_fraction, modular_inverse, modular_pow,
    rational_add, rational_div, rational_mul, rational_sub,
)
from prometheus_math.linear_algebra import determinant, solve_linear_system

from .router import Computation, DeterministicRouter, EvidenceLevel


def fraction_record(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


def _validate_value(value: Any, *, depth: int = 0, counter: list[int] | None = None) -> None:
    counter = counter if counter is not None else [0]
    counter[0] += 1
    if counter[0] > 4096 or depth > 16:
        raise ValueError("math payload exceeds structural resource limits")
    if isinstance(value, bool) or value is None or isinstance(value, float):
        raise TypeError("math payload accepts exact integers and strings, not booleans, nulls or floats")
    if isinstance(value, int):
        if value.bit_length() > 4096:
            raise ValueError("integer exceeds the 4096-bit input limit")
        return
    if isinstance(value, str):
        if len(value) > 256:
            raise ValueError("string input exceeds the 256-character limit")
        return
    if isinstance(value, list):
        if len(value) > 4096:
            raise ValueError("array exceeds the 4096-element limit")
        for item in value:
            _validate_value(item, depth=depth + 1, counter=counter)
        return
    if isinstance(value, dict):
        if len(value) > 64:
            raise ValueError("object exceeds the 64-field limit")
        for key, item in value.items():
            if not isinstance(key, str) or len(key) > 100:
                raise ValueError("object keys must be short strings")
            _validate_value(item, depth=depth + 1, counter=counter)
        return
    raise TypeError(f"unsupported math payload type: {type(value).__name__}")


def _bounded_matrix(matrix: Any) -> None:
    if not isinstance(matrix, list) or len(matrix) > 64:
        raise ValueError("matrix must be a JSON array with at most 64 rows")
    if any(not isinstance(row, list) or len(row) > 64 for row in matrix):
        raise ValueError("matrix rows must be JSON arrays with at most 64 columns")


def _keys(payload: Mapping[str, Any], required: set[str]) -> None:
    _validate_value(dict(payload))
    missing = required - payload.keys()
    extra = payload.keys() - required
    if missing or extra:
        raise ValueError(f"invalid payload keys; missing={sorted(missing)}, extra={sorted(extra)}")


def build_math_router() -> DeterministicRouter:
    router = DeterministicRouter()

    operations = {
        "rational.add": rational_add,
        "rational.subtract": rational_sub,
        "rational.multiply": rational_mul,
        "rational.divide": rational_div,
    }
    for name, operation in operations.items():
        def handler(payload: Mapping[str, Any], fn=operation) -> Computation:
            _keys(payload, {"a", "b"})
            return Computation(fraction_record(fn(payload["a"], payload["b"])))
        router.register(name, handler)

    def modular_power(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"base", "exponent", "modulus"})
        return Computation(modular_pow(payload["base"], payload["exponent"], payload["modulus"]))

    def modular_inv(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"value", "modulus"})
        return Computation(modular_inverse(payload["value"], payload["modulus"]))

    def polynomial_eval(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"coefficients", "x"})
        if not isinstance(payload["coefficients"], list) or len(payload["coefficients"]) > 256:
            raise ValueError("polynomial coefficients must be a list of at most 256 values")
        return Computation(fraction_record(Polynomial(payload["coefficients"]).evaluate(payload["x"])))

    def matrix_det(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"matrix"})
        _bounded_matrix(payload["matrix"])
        return Computation(fraction_record(determinant(payload["matrix"])))

    def matrix_solve(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"matrix", "rhs"})
        _bounded_matrix(payload["matrix"])
        if not isinstance(payload["rhs"], list) or len(payload["rhs"]) > 64:
            raise ValueError("right-hand side must be a list of at most 64 values")
        solution = solve_linear_system(payload["matrix"], payload["rhs"])
        return Computation([fraction_record(value) for value in solution])

    router.register("modular.power", modular_power)
    router.register("modular.inverse", modular_inv)
    router.register("polynomial.evaluate", polynomial_eval)
    router.register("linear.determinant", matrix_det)
    router.register("linear.solve", matrix_solve)
    return router


MATH_ROUTER = build_math_router()
MATH_CAPABILITIES = (
    "rational.add", "rational.subtract", "rational.multiply", "rational.divide",
    "modular.power", "modular.inverse", "polynomial.evaluate",
    "linear.determinant", "linear.solve",
)

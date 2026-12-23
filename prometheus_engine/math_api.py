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


def _keys(payload: Mapping[str, Any], required: set[str]) -> None:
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
        return Computation(fraction_record(Polynomial(payload["coefficients"]).evaluate(payload["x"])))

    def matrix_det(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"matrix"})
        return Computation(fraction_record(determinant(payload["matrix"])))

    def matrix_solve(payload: Mapping[str, Any]) -> Computation:
        _keys(payload, {"matrix", "rhs"})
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

"""Deterministic exact arithmetic primitives for PROMETHEUS.

All rational and polynomial operations in this module use exact fractions.
Binary floating-point inputs are rejected rather than silently approximated.
Polynomial coefficients are stored in ascending degree order.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import gcd
from typing import Iterable

_RATIONAL_TEXT = re.compile(r"^[+-]?(?:\d+/\d+|(?:\d+(?:\.\d*)?|\.\d+))$")


def as_fraction(value: int | str | Decimal | Fraction) -> Fraction:
    """Convert an integer, decimal string, Decimal, or Fraction exactly."""
    if isinstance(value, bool):
        raise TypeError("boolean is not an exact rational input")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("rational input must be finite")
        return Fraction(value)
    if isinstance(value, str):
        text = value.strip()
        if not _RATIONAL_TEXT.fullmatch(text):
            raise ValueError("invalid rational literal")
        try:
            return Fraction(text)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError("invalid rational literal") from exc
    if isinstance(value, float):
        raise TypeError("binary floats are rejected; provide a decimal string or Decimal")
    raise TypeError(f"unsupported rational input type: {type(value).__name__}")


def rational_add(a: int | str | Decimal | Fraction, b: int | str | Decimal | Fraction) -> Fraction:
    return as_fraction(a) + as_fraction(b)


def rational_sub(a: int | str | Decimal | Fraction, b: int | str | Decimal | Fraction) -> Fraction:
    return as_fraction(a) - as_fraction(b)


def rational_mul(a: int | str | Decimal | Fraction, b: int | str | Decimal | Fraction) -> Fraction:
    return as_fraction(a) * as_fraction(b)


def rational_div(a: int | str | Decimal | Fraction, b: int | str | Decimal | Fraction) -> Fraction:
    denominator = as_fraction(b)
    if denominator == 0:
        raise ZeroDivisionError("rational division by zero")
    return as_fraction(a) / denominator


def modular_inverse(value: int, modulus: int) -> int:
    """Return the multiplicative inverse modulo m, if it exists."""
    _validate_modulus(modulus)
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("modular value must be an integer")
    value %= modulus
    if gcd(value, modulus) != 1:
        raise ValueError("modular inverse does not exist for non-coprime inputs")
    return pow(value, -1, modulus)


def modular_pow(base: int, exponent: int, modulus: int) -> int:
    """Compute base**exponent mod modulus for a non-negative exponent."""
    _validate_modulus(modulus)
    if any(isinstance(x, bool) or not isinstance(x, int) for x in (base, exponent)):
        raise TypeError("base and exponent must be integers")
    if exponent < 0:
        raise ValueError("negative exponents are not supported")
    return pow(base, exponent, modulus)


def _validate_modulus(modulus: int) -> None:
    if isinstance(modulus, bool) or not isinstance(modulus, int):
        raise TypeError("modulus must be an integer")
    if modulus < 2:
        raise ValueError("modulus must be at least 2")


@dataclass(frozen=True)
class Polynomial:
    """Exact polynomial with coefficients ordered from degree 0 upward."""

    coefficients: tuple[Fraction, ...]

    def __init__(self, coefficients: Iterable[int | str | Decimal | Fraction]):
        normalized = [as_fraction(value) for value in coefficients]
        while len(normalized) > 1 and normalized[-1] == 0:
            normalized.pop()
        if not normalized:
            normalized = [Fraction(0)]
        object.__setattr__(self, "coefficients", tuple(normalized))

    @property
    def degree(self) -> int:
        return -1 if self.is_zero else len(self.coefficients) - 1

    @property
    def is_zero(self) -> bool:
        return len(self.coefficients) == 1 and self.coefficients[0] == 0

    def __add__(self, other: Polynomial) -> Polynomial:
        if not isinstance(other, Polynomial):
            return NotImplemented
        size = max(len(self.coefficients), len(other.coefficients))
        values = []
        for index in range(size):
            left = self.coefficients[index] if index < len(self.coefficients) else Fraction(0)
            right = other.coefficients[index] if index < len(other.coefficients) else Fraction(0)
            values.append(left + right)
        return Polynomial(values)

    def __mul__(self, other: Polynomial) -> Polynomial:
        if not isinstance(other, Polynomial):
            return NotImplemented
        if self.is_zero or other.is_zero:
            return Polynomial((0,))
        result = [Fraction(0)] * (len(self.coefficients) + len(other.coefficients) - 1)
        for i, left in enumerate(self.coefficients):
            for j, right in enumerate(other.coefficients):
                result[i + j] += left * right
        return Polynomial(result)

    def evaluate(self, x: int | str | Decimal | Fraction) -> Fraction:
        point = as_fraction(x)
        result = Fraction(0)
        for coefficient in reversed(self.coefficients):
            result = result * point + coefficient
        return result

    def derivative(self) -> Polynomial:
        if len(self.coefficients) <= 1:
            return Polynomial((0,))
        return Polynomial(
            coefficient * power
            for power, coefficient in enumerate(self.coefficients)
            if power > 0
        )

    def divmod(self, divisor: Polynomial) -> tuple[Polynomial, Polynomial]:
        """Return exact quotient and remainder over the rational field."""
        if not isinstance(divisor, Polynomial):
            raise TypeError("divisor must be a Polynomial")
        if divisor.is_zero:
            raise ZeroDivisionError("polynomial division by zero")
        remainder = list(self.coefficients)
        quotient = [Fraction(0)] * max(1, self.degree - divisor.degree + 1)
        while remainder and not (len(remainder) == 1 and remainder[0] == 0):
            while len(remainder) > 1 and remainder[-1] == 0:
                remainder.pop()
            if len(remainder) - 1 < divisor.degree:
                break
            shift = len(remainder) - 1 - divisor.degree
            factor = remainder[-1] / divisor.coefficients[-1]
            quotient[shift] += factor
            for index, coefficient in enumerate(divisor.coefficients):
                remainder[index + shift] -= factor * coefficient
        return Polynomial(quotient), Polynomial(remainder)

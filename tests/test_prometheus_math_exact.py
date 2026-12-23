from decimal import Decimal
from fractions import Fraction

import pytest

from prometheus_math.exact import (
    Polynomial,
    as_fraction,
    modular_inverse,
    modular_pow,
    rational_add,
    rational_div,
    rational_mul,
    rational_sub,
)


def test_rational_parsing_is_exact():
    assert as_fraction("0.125") == Fraction(1, 8)
    assert as_fraction("7/21") == Fraction(1, 3)
    assert as_fraction(Decimal("0.1")) == Fraction(1, 10)


def test_rational_operations_are_exact():
    assert rational_add("1/3", "1/6") == Fraction(1, 2)
    assert rational_sub("5/6", "1/3") == Fraction(1, 2)
    assert rational_mul("2/3", "9/4") == Fraction(3, 2)
    assert rational_div("7/9", "14/3") == Fraction(1, 6)


def test_rational_rejects_ambiguous_or_unsafe_inputs():
    with pytest.raises(TypeError):
        as_fraction(0.1)
    with pytest.raises(TypeError):
        as_fraction(True)
    with pytest.raises(ValueError):
        as_fraction("1/0")
    with pytest.raises(ValueError):
        as_fraction("__import__('os').system('id')")


def test_rational_division_by_zero_is_explicit():
    with pytest.raises(ZeroDivisionError):
        rational_div("3/7", 0)


def test_modular_arithmetic_and_inverse():
    assert modular_pow(7, 128, 13) == pow(7, 128, 13)
    assert modular_inverse(3, 11) == 4
    with pytest.raises(ValueError, match="does not exist"):
        modular_inverse(6, 15)
    with pytest.raises(ValueError, match="negative"):
        modular_pow(2, -1, 7)


def test_modular_input_validation():
    with pytest.raises(ValueError):
        modular_pow(2, 3, 1)
    with pytest.raises(TypeError):
        modular_pow(True, 3, 7)


def test_polynomial_canonical_form_and_degree():
    p = Polynomial((1, "2/3", 0, 0))
    assert p.coefficients == (Fraction(1), Fraction(2, 3))
    assert p.degree == 1
    assert Polynomial(()).is_zero
    assert Polynomial((0, 0)).degree == -1


def test_polynomial_addition_and_multiplication():
    x_plus_one = Polynomial((1, 1))
    x_minus_one = Polynomial((-1, 1))
    assert x_plus_one + x_minus_one == Polynomial((0, 2))
    assert x_plus_one * x_minus_one == Polynomial((-1, 0, 1))


def test_polynomial_evaluation_uses_horner_exactly():
    p = Polynomial(("1/3", "2/3", 1))
    assert p.evaluate("1/2") == Fraction(11, 12)


def test_polynomial_derivative_is_exact():
    p = Polynomial((1, "2/3", 3))
    assert p.derivative() == Polynomial(("2/3", 6))
    assert Polynomial((5,)).derivative().is_zero


def test_polynomial_division_returns_exact_remainder():
    dividend = Polynomial((-1, 0, 1))
    divisor = Polynomial((-1, 1))
    quotient, remainder = dividend.divmod(divisor)
    assert quotient == Polynomial((1, 1))
    assert remainder.is_zero


def test_polynomial_division_rejects_zero_divisor():
    with pytest.raises(ZeroDivisionError):
        Polynomial((1, 2)).divmod(Polynomial((0,)))


def test_polynomial_operators_do_not_coerce_unrelated_types():
    with pytest.raises(TypeError):
        _ = Polynomial((1,)) * 3


def test_deterministic_replay_produces_identical_canonical_coefficients():
    source = ("1/7", "-2/9", "3/11", 0)
    first = Polynomial(source)
    second = Polynomial(source)
    assert first == second
    assert first.coefficients == second.coefficients

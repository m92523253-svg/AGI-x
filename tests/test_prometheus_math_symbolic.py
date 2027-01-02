from fractions import Fraction

import pytest

from prometheus_math.symbolic import (
    differentiate, evaluate, parse_expression, structurally_equivalent, substitute,
)


def test_restricted_parser_exact_decimal_and_arithmetic():
    expr = parse_expression("0.1 + x * 2", allowed_symbols={"x"})
    assert evaluate(expr, {"x": "1/4"}) == Fraction(3, 5)


def test_parser_rejects_code_execution_and_unsupported_syntax():
    for source in ("__import__('os').system('id')", "x[0]", "lambda: 1", "x // 2", "x ** -1"):
        with pytest.raises(ValueError):
            parse_expression(source)


def test_symbol_allowlist_and_boolean_rejection():
    with pytest.raises(ValueError, match="not allowed"):
        parse_expression("x+y", allowed_symbols={"x"})
    with pytest.raises(ValueError):
        parse_expression("True")


def test_simplification_constant_folding_and_identities():
    assert structurally_equivalent(parse_expression("x + 0"), parse_expression("x"))
    assert evaluate(parse_expression("(2 + 3) * 4"), {}) == 20
    assert evaluate(parse_expression("x ** 0"), {"x": 99}) == 1


def test_division_by_zero_detected_when_constant_or_evaluated():
    with pytest.raises(ZeroDivisionError):
        parse_expression("1 / 0")
    with pytest.raises(ZeroDivisionError):
        evaluate(parse_expression("1 / x"), {"x": 0})


def test_differentiation_polynomial_and_product_rule():
    expr = parse_expression("x**3 + 2*x")
    derivative = differentiate(expr, "x")
    assert evaluate(derivative, {"x": 2}) == 14


def test_differentiation_quotient_rule():
    expr = parse_expression("x / (x + 1)")
    derivative = differentiate(expr, "x")
    assert evaluate(derivative, {"x": 2}) == Fraction(1, 9)


def test_substitution_is_capture_free_for_symbol_replacement():
    expr = parse_expression("x + y")
    replaced = substitute(expr, {"x": parse_expression("2*z")})
    assert evaluate(replaced, {"z": 3, "y": 1}) == 7


def test_normalized_ast_equality_is_not_claimed_as_complete_equivalence():
    assert not structurally_equivalent(parse_expression("x*(x+1)"), parse_expression("x**2+x"))

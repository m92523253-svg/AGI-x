# PROMETHEUS mathematical kernel — initial specification

**Status:** Implemented initial exact-arithmetic vertical slice; not a complete mathematics engine.  
**Package:** `prometheus_math`  
**Runtime:** Python 3.11+  
**Dependencies:** Python standard library only

## Supported operations

### Rational conversion

`as_fraction(value)` accepts:
- Python integers (excluding booleans)
- `fractions.Fraction`
- finite `decimal.Decimal`
- restricted integer, decimal and fraction strings

Binary floats are rejected to avoid silently importing their binary approximation. String input is matched against a restricted numeric grammar; it is never passed to `eval` or `exec`. Fractions are normalized by the standard-library `Fraction` type.

### Rational arithmetic

- `rational_add(a, b)`
- `rational_sub(a, b)`
- `rational_mul(a, b)`
- `rational_div(a, b)`

All return exact `Fraction` values. Division by zero raises `ZeroDivisionError`. Arithmetic complexity depends on operand bit length and the cost of integer gcd/multiplication; no fixed constant-time guarantee is made.

### Modular arithmetic

- `modular_pow(base, exponent, modulus)`: modular exponentiation for integer base, non-negative integer exponent and modulus >= 2. Uses Python's three-argument `pow`.
- `modular_inverse(value, modulus)`: returns the inverse when and only when gcd(value, modulus) = 1; otherwise raises `ValueError`.

Booleans are rejected as integers. Negative exponents are not accepted by `modular_pow`.

### Rational-coefficient polynomials

`Polynomial(coefficients)` stores coefficients in ascending degree order. Coefficients are exact rational values and trailing zero coefficients are removed. The zero polynomial has degree -1.

Implemented methods/operators:
- addition: `p + q`
- multiplication: `p * q`
- evaluation: `p.evaluate(x)` using Horner's method
- derivative: `p.derivative()`
- exact quotient/remainder: `p.divmod(q)` over the rational field

For coefficient lengths m and n, addition is O(max(m,n)); multiplication is O(mn); evaluation and differentiation are O(n); long division is O((m-n+1)n) for ordinary dense polynomial representations. These are operation-count bounds, not wall-clock guarantees.

## Error and input policy

- Reject booleans where integer/rational values are expected.
- Reject binary floating-point values at the exact-arithmetic boundary.
- Reject malformed numeric strings and non-finite Decimal values.
- Raise explicit errors for division by zero, invalid modulus, missing modular inverse and unsupported operand types.
- Do not parse general mathematical expressions in this package.
- Do not execute source code, generated Python, imports or arbitrary expression strings.

## Evidence boundary

A successful exact operation produces a computed value. It does not by itself establish that a user's formalization, assumptions, selected algorithm or interpretation is correct. The current package does not yet issue `NUMERICALLY_CHECKED`, `SYMBOLICALLY_CHECKED`, `PROPERTY_TESTED` or `FORMALLY_VERIFIED` evidence records. Those classifications must be implemented only alongside independent checkers and auditable artifacts.

## Verified CI scope

GitHub Actions run [51275003245](https://github.com/m92523253-svg/AGI-x/actions/runs/51275003245) tested commit `8dbb6ed38b1235621065554f76179a9c1adf2f63` on `research/prometheus-math-first`:
- Existing runtime regression: 14 passed, 3 warnings.
- Exact mathematics tests: 14 passed.
- Workflow conclusion: success.

This is focused test evidence. It is not a full-repository test run, symbolic solver validation, formal proof, security certification or release qualification.

## Not yet implemented

- General symbolic expression parser and simplifier.
- Equation solving, calculus and symbolic equivalence.
- Numerical root finding, integration, linear algebra and optimization.
- SAT/SMT or theorem proving.
- General algorithm registry and capability router.
- Unified evidence records and independent proof-artifact validation.
- Model-off end-to-end routing.

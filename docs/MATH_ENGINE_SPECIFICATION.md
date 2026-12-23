# PROMETHEUS mathematical kernel — implemented specification

**Status:** Initial deterministic CPU-only mathematical vertical slice.  
**Runtime:** Python 3.11+  
**External dependencies:** None for the `prometheus_math` package.

## Exact arithmetic

`prometheus_math.exact` supports:
- Rational conversion from integers, `Fraction`, finite `Decimal`, and restricted decimal/fraction strings.
- Exact rational addition, subtraction, multiplication and division.
- Modular exponentiation for non-negative integer exponents.
- Modular inverse when the value and modulus are coprime.
- Immutable dense polynomials over the rational field, with coefficients in ascending degree order.
- Polynomial addition, multiplication, Horner evaluation, differentiation, and exact quotient/remainder division.

Binary floats and booleans are rejected at exact input boundaries. The zero polynomial has degree -1. Polynomial multiplication is O(mn) for coefficient lengths m,n; Horner evaluation is O(n). Dense exact arithmetic can experience large integer growth; no arbitrary-precision resource ceiling is currently enforced.

## Restricted symbolic arithmetic

`prometheus_math.symbolic` parses only:
- Integer and decimal literals.
- Names, optionally restricted by an allowlist.
- Unary plus/minus.
- Addition, subtraction, multiplication, division.
- Non-negative integer powers up to 64.

It uses Python's AST parser but never evaluates or executes parsed source. Input is limited to 4096 characters and 512 AST nodes. Decimal source spellings are converted exactly through `Decimal`.

Supported operations include exact evaluation, constant folding, a small set of safe identities, formal differentiation for the supported grammar, symbol substitution, and normalized structural comparison.

Structural comparison is intentionally incomplete and is not a symbolic theorem prover. Simplification does not establish global equivalence, domain equivalence or cancellation conditions. Rational expressions may have singularities not captured by a simplified result.

## Exact rational linear algebra

`prometheus_math.linear_algebra` supports:
- Rectangular matrix validation and normalization to exact rational tuples.
- Identity matrices and transpose.
- Dense matrix multiplication.
- Exact determinant by pivoted Gaussian elimination.
- Exact Gaussian elimination for systems with a unique solution, including consistent overdetermined systems.

Inconsistent and non-unique systems are rejected explicitly. Determinant requires square input. Dense matrix multiplication is O(r·k·c); Gaussian elimination is O(n^3) for square systems. Exact numerator/denominator growth can dominate runtime and memory.

## Deterministic routing

`prometheus_engine.router.DeterministicRouter` registers task handlers and tries a registered deterministic capability before any model provider. Handlers must return `Computation`. Deterministic failures are propagated, not hidden by model fallback.

With `PROMETHEUS_MODEL_MODE=disabled`, unsupported tasks return `UNSUPPORTED` and the provider callback is never invoked. Model fallback, when explicitly allowed, is labelled `UNVERIFIED`. The router currently is not wired into the existing FastAPI research endpoint; this is not yet end-to-end model-off service behavior.

## Evidence levels

The router defines `COMPUTED`, `NUMERICALLY_CHECKED`, `SYMBOLICALLY_CHECKED`, `PROPERTY_TESTED`, `FORMALLY_VERIFIED` and `UNVERIFIED`. Implementations must not promote results without the corresponding independent check or proof artifact. The present arithmetic and symbolic functions return computed values; they do not generate formal proof certificates.

## Verification

The focused GitHub Actions workflow executes:
- Existing runtime and SQLite worker-fencing regression tests.
- Exact rational/polynomial tests.
- Restricted symbolic parser/evaluation/differentiation tests.
- Deterministic router/model-off tests.
- Exact linear algebra tests.

A successful run is evidence only for its exact commit SHA and configured commands. It is not a full repository test run or a release qualification.

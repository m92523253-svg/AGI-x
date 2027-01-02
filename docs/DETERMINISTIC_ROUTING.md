# PROMETHEUS architecture and deterministic routing

## Current implemented vertical slices

### Exact arithmetic package

`prometheus_math.exact` implements exact rational arithmetic, modular arithmetic and dense rational-coefficient polynomials using only the Python standard library. Binary floats are rejected at exact boundaries.

### Restricted symbolic arithmetic

`prometheus_math.symbolic` parses a deliberately small arithmetic grammar using Python's AST as a parser only. It does not call `eval`, `exec`, import user-selected modules, or compile arbitrary source.

Supported syntax:
- Integer and decimal numeric literals (decimal literals converted from their original source spelling).
- Names, optionally constrained by an allowlist.
- Unary plus/minus.
- Addition, subtraction, multiplication and division.
- Non-negative integer powers from 0 through 64.
- Exact evaluation with rational environments.
- Constant folding and a small set of algebraic identities.
- Formal differentiation for supported expressions.
- Capture-free symbol substitution.
- Structural comparison after the implemented normalization.

Parser input is limited to 4096 characters and 512 AST nodes. This is a resource bound, not a proof against all denial-of-service attacks. General algebraic equivalence is not solved: structurally different but mathematically equivalent expressions may compare unequal. Rational-function simplification does not perform domain analysis beyond explicit division-by-zero checks.

### Deterministic-first router

`prometheus_engine.router.DeterministicRouter` accepts uniquely registered deterministic handlers. Registered handlers always take precedence over a model provider. A handler must return a typed `Computation` record. The router reports engine, reason, elapsed time, evidence level and whether a provider was used.

`PROMETHEUS_MODEL_MODE=disabled` is a hard no-provider fallback boundary for this router. Unsupported tasks return `UNSUPPORTED`; the provider callback is never called. A deterministic handler failure is propagated and is not hidden by model fallback. When model fallback is explicitly enabled and used, its result is marked `UNVERIFIED`.

The router is currently a library primitive. The FastAPI research endpoint has not yet been migrated to use it; therefore this increment does not claim end-to-end model-off operation of the existing service.

## Trust and evidence semantics

- `COMPUTED`: a deterministic handler produced a value.
- `NUMERICALLY_CHECKED`, `SYMBOLICALLY_CHECKED`, `PROPERTY_TESTED`, `FORMALLY_VERIFIED`: reserved for methods that actually execute and preserve the corresponding independent evidence.
- `UNVERIFIED`: no independent check is represented.

The current exact and symbolic primitives return values; they do not manufacture verification certificates. Structural expression equality is not a theorem prover. No operation in this slice emits `FORMALLY_VERIFIED`.

## Explicit non-goals of this increment

No general equation solver, integral, SAT/SMT solver, theorem prover, numerical optimizer, arbitrary Python sandbox, autonomous planner, or cross-session learning claim is implemented here.

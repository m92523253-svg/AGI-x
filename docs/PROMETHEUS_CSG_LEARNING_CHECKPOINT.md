# PROMETHEUS CSG and persistent mathematical learning checkpoint

**Prepared:** 2026-12-23  
**Branch:** `research/prometheus-math-first`  
**Source head before this documentation addendum:** `86af26fa99e504675e81e82e8a69d9616b8c5b35`

## Delivered in this increment

### 1. CSG compatibility boundary

- Added `prometheus_learning.compat.import_legacy_integer_program`.
- Imports the prior typed integer CSG AST without importing or executing Python source.
- Preserves the legacy program ID, context, declared input/output types and migration provenance.
- Converts integer constants and add/subtract/multiply nodes into the new exact-rational AST.
- Rejects unsupported legacy operations such as modulo. Modulo is not silently reinterpreted as rational arithmetic.
- The original CSG branch remains separate; no historical branch or AGI-XAT baseline was rewritten.

### 2. Exact-rational mechanism compiler

- Typed AST operations: rational constants, declared inputs, add, subtract, multiply, divide and unary negation.
- Exact `Fraction` arithmetic; floats and booleans are rejected.
- Explicit input bounds, assumptions, invariants, counterexamples, failure boundaries and provenance.
- Compiler limits for AST node count, depth, integer bit length, input/output cardinality and metadata size.
- Arithmetic preflights rational numerator/denominator growth before multiplication/division to constrain intermediate allocation.
- No `eval`, Python source execution, imports, filesystem access or network access in the mechanism interpreter.

### 3. Deterministic mechanism induction

Added a first narrow model-free discovery algorithm:
- `synthesize_affine_mechanism` infers `y = a*x + b` from at least three distinct exact-rational observations.
- Derives slope and intercept exactly.
- Rejects inconsistent/non-affine observations.
- Binds the discovery method, sample count and SHA-256 sample digest into provenance.
- Always creates a `CANDIDATE`; discovery observations are not mislabelled as held-out verification.

This is a bounded affine induction primitive, not general mathematical discovery.

### 4. Persistent append-only genome registry

- SQLite persistence using WAL, FULL synchronous mode and a busy timeout.
- Immutable versions enforced by database UPDATE/DELETE triggers.
- Canonical mechanism-payload digest and record digest chained to the previous version.
- Reads verify version continuity, payload identity, payload digest and record-chain digest.
- Lifecycle: `CANDIDATE → VALIDATED` or `CANDIDATE → QUARANTINED`; `VALIDATED/QUARANTINED → RETIRED`.
- A failed validation is retained as a quarantined version, not erased.
- Only `VALIDATED` mechanisms are reusable by default.
- A validated parent is required for a mechanism to declare an evolutionary parent.

The hash chain is tamper-evident within the database; it is not an externally anchored signature or third-party attestation.

### 5. Authenticated API

Mounted under the existing application bearer-token middleware:
- `POST /learning/synthesize/affine`
- `POST /learning/mechanisms`
- `GET /learning/mechanisms`
- `GET /learning/mechanisms/{id}`
- `POST /learning/mechanisms/{id}/validate`
- `POST /learning/mechanisms/{id}/execute`
- `POST /learning/mechanisms/{id}/retire`

The registry uses the SQLite file configured by `PROMETHEUS_DB`.

### 6. Regression coverage added

Added:
- `tests/test_prometheus_learning.py`
- `prometheus_learning/test_api.py`
- `.github/workflows/prometheus-runtime.yml` (extended to include the learning suites)

Coverage includes exact rational execution, malformed/unsafe AST rejection, input bounds, rational growth limits, legacy CSG conversion and modulo rejection, affine induction, append-only persistence, hash-chain checks, failed-case quarantine, retirement, bearer auth, API lifecycle and reuse from a fresh registry instance.

## Evidence status — important

The existing PROMETHEUS runtime GitHub Actions workflow was extended; it already targets pushes to `research/prometheus-math-first`. The GitHub Actions run lookup returned no run for the latest source commit during this session. Therefore:

- New CSG/learning tests: **added, execution not yet confirmed**.
- New API tests: **added, execution not yet confirmed**.
- Existing math/runtime test results from the earlier checkpoint do not establish that these new tests pass.
- Full repository test suite: **not run**.

Do not mark this increment green until the workflow executes and its logs are inspected.

## Remaining work

1. Execute and repair the new CI suite; then run the full repository suite.
2. Add hidden held-out case generation in a separately controlled verifier, with evidence bound to the exact genome digest.
3. Add broader mechanism induction: multivariate affine systems, polynomial/rational forms and domain constraints.
4. Add counterexample minimization and automatic quarantine/revision proposals.
5. Add recombination and cross-model transfer experiments with sham/no-genome/re-discovery controls.
6. Anchor registry checkpoints externally if stronger tamper evidence is required.
7. Add independent recovery/backup tests for persistent storage.

No PR was opened or merged, no deployment was made, and no public website was changed.


## 2026-12-24 follow-up — CI failure analysis and correction

The exact learning workflow result was inspected after the prior checkpoint:

- Run [51308671392](https://github.com/m92523253-svg/AGI-x/actions/runs/51308671392): **FAILED**, 18 passed / 2 failed.
- The runtime workflow run [51308671232](https://github.com/m92523253-svg/AGI-x/actions/runs/51308671232) passed, including the deterministic mathematics regression step.
- Failure 1 was a test-fixture contradiction: the division-by-zero test used a lower input bound of 1 while passing x=0. The fixture now permits zero so the interpreter's division-by-zero guard is actually exercised.
- Failure 2 expected affine synthesis to reject x=11 despite the synthesized mechanism declaring no domain bound. Synthesis intentionally does not infer a domain from samples. The falsification fixture now checks rejection of an undeclared extra input instead of assuming an unsupported domain boundary.

Corrective commits:
- `0b4b908a17f960226f179b58904c92144e0586f2` — correct division-by-zero test bound.
- `16889f204f9624408e984502669334e9b9456551` — use malformed-interface falsification case.

A dedicated workflow was added at `.github/workflows/prometheus-math-first.yml` (commit `52d774a866abf0ee2d659e882ed0b6074d3b11ba`) to compile and test exact math, routing, persistent learning/API, runtime and worker fencing.

**Verification status:** the corrective commits and new workflow do not yet have a confirmed Actions run. The GitHub integration returned no run/status for the latest commits. Do not mark the learning suite green until CI executes against the corrective head and the resulting logs are inspected.

A draft integration PR was opened for review and CI visibility: [PR #28](https://github.com/m92523253-svg/AGI-x/pull/28). It remains unmerged and must not be treated as a release. No deployment, publication, public-site update, or immutable baseline modification was made.

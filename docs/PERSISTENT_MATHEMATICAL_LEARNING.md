# Persistent Mathematical Mechanism Learning

This package connects exact rational computation to a CSG-style mechanism lifecycle.

## Data model

A mechanism is inert typed AST data, not Python source. Its canonical payload includes:
- exact rational expression tree and declared input interface;
- rational input bounds;
- assumptions, invariants, failure boundaries and counterexamples;
- provenance and version lineage.

The interpreter supports exact rational add, subtract, multiply, divide and unary negation. A fail-closed compatibility adapter imports the existing integer CSG AST for add/subtract/multiply while preserving source provenance; legacy modulo programs are rejected because modulo is not a field operation over arbitrary rationals. It rejects floats, booleans, unknown operations, undeclared inputs, out-of-range values, division by zero, excessive AST depth/nodes and oversized rational values. It never calls `eval`.

## Persistence and lifecycle

SQLite stores immutable versions. UPDATE and DELETE are blocked by triggers. Each version has a payload digest and a record digest chained to the preceding version. Reads verify the entire version chain before returning data.

Lifecycle:
- `CANDIDATE`: compiled and persisted, but not eligible for reuse.
- `VALIDATED`: all supplied held-out expected-output cases and all supplied falsification/rejection cases passed.
- `QUARANTINED`: at least one validation case failed.
- `RETIRED`: reserved for a future explicit retirement operation.

Only `VALIDATED` mechanisms can be reused through the registry's normal execute method.

**Important evidence boundary:** the current validation API executes a supplied deterministic test corpus. It does not prove mathematical universality, establish independence of the test author, provide third-party attestation, or demonstrate cross-model transfer. The API labels this scope explicitly. A future independent-verifier stage must use separately generated hidden cases, verifier identity/authorization and evidence bound to the exact mechanism digest before stronger VERIFIED/TRUSTED labels are introduced.

## API

The FastAPI router is mounted under `/learning`:
- `POST /learning/mechanisms` — register candidate.
- `GET /learning/mechanisms` and `GET /learning/mechanisms/{id}` — inspect persistent records.
- `POST /learning/mechanisms/{id}/validate` — append a validation outcome/version.
- `POST /learning/mechanisms/{id}/execute` — reuse only a validated mechanism.

The registry uses the same SQLite file selected by `PROMETHEUS_DB`. The application's existing bearer-token middleware protects these routes.

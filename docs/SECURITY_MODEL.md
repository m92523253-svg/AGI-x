# PROMETHEUS security model — current math-first slice

## Assets and trust boundaries

Assets:
- Repository credentials and provider API keys.
- PROMETHEUS SQLite research state and CSG evidence.
- Deterministic math API availability and correctness.
- Integrity and provenance of stored experimental records.

Trust boundaries:
1. HTTP clients are untrusted. All non-health service routes require the API bearer token.
2. JSON request bodies are untrusted. Pydantic rejects unknown top-level request fields; deterministic math payloads are type-checked and resource-bounded.
3. Mathematical expressions are untrusted data. The symbolic parser accepts a limited arithmetic AST grammar and never calls Python `eval` or `exec`.
4. Deterministic handlers are trusted application code. They must return a typed `Computation`; handler exceptions are not hidden by model fallback.
5. Model responses are untrusted and remain labelled unverified.
6. CSG verifier credentials and the verifier allowlist are server-side controls. Their presence does not prove that evidence generation was scientifically independent.

## Current controls

- API bearer-token middleware protects non-health routes.
- Exact arithmetic rejects booleans and binary floating-point inputs.
- Symbolic parsing is limited to 4096 source characters and 512 AST nodes; powers are limited to 0–64.
- Math API payloads are bounded by nesting depth, aggregate node count, string length and integer bit length. Matrices are limited to 64 rows and 64 columns; polynomial inputs are limited to 256 coefficients.
- The math API defaults to `PROMETHEUS_MODEL_MODE=disabled`, supplies no model callback, and returns an explicit unsupported response for unregistered tasks.
- Deterministic handler errors propagate; they are not silently replaced with model-generated outputs.
- Existing CSG records use immutable versioning and digest-bound verification gates on the runtime branch.
- Existing SQLite worker fencing rejects stale worker commits.

## Explicit limitations

- The math API is authenticated but not a separately isolated execution sandbox.
- Exact arithmetic can still consume significant CPU for large values near configured limits; limits are conservative input bounds, not a hard real-time guarantee.
- No general untrusted Python execution is offered. Do not add arbitrary code execution to the API without a separately reviewed OS/container isolation boundary.
- Current model-off enforcement applies to the deterministic math router and `/compute`; it does not disable the provider-backed natural-language research endpoint.
- API bearer tokens are a shared-secret control, not user identity, role-based authorization or rate limiting.
- This document is not a security certification or penetration-test report.

## Required next controls

- Request rate limits and per-client quotas.
- Strict request-body byte limits at the ASGI/proxy boundary.
- Structured audit logging with secret redaction.
- Database backup/restore verification and integrity monitoring.
- Separate sandbox design and adversarial resource-exhaustion tests before accepting generated code.
- Independent review of verifier identity, artifact signatures and provenance before any genome is trusted.

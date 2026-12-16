# Task 002 — Acceptance Test Matrix

| Area | Scenario | Expected result |
|---|---|---|
| Adapter | Valid insert/read/update | Correct row round-trip |
| Adapter | Invalid URL or missing key | Fail closed without leaking credentials |
| Adapter | HTTP 401/403 | Permanent configuration/auth error; no endless retry |
| Adapter | HTTP 408/429/5xx | Bounded retry with backoff |
| Adapter | Timeout / reset | Retryable outcome, no duplicate insert |
| Adapter | Malformed JSON / wrong shape | Explicit validation failure |
| Queue | Concurrent submissions at capacity | Never exceed configured limit |
| Claim | Two workers claim simultaneously | A job has one active lease owner |
| Recovery | Crash after claim | Expired lease is reclaimable |
| Recovery | Stale worker finishes late | Fencing prevents overwriting newer attempt |
| Recovery | Crash after compute before result write | Retry is safe; duplicate result not created |
| Completion | Persist completed result | Result and terminal status commit atomically |
| Integrity | Completed without result | Rejected by invariant/constraint |
| Integrity | Failed without error | Rejected by invariant/constraint |
| Restart | New manager reads completed job | Same job/result remains available |
| Security | anon/authenticated database access | Denied |
| Security | service-role access | Permitted only server-side |
| Migration | Apply twice | Idempotent migration behavior |
| SQLite | Restart local manager | Completed result remains available |
| SQLite | Running job on startup | Requeued according to recovery policy |

## Test execution layers

1. Offline unit/contract tests with mocked HTTP.
2. Local SQLite persistence and crash simulation.
3. Real Supabase integration tests against a dedicated isolated test project/schema.
4. Concurrency/fault-injection tests.

Do not run integration tests against production data. Do not put service-role keys in source, artifacts, command output or test fixtures.

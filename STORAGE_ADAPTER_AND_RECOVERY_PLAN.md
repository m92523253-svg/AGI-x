# Task 002 — Supabase Storage Adapter & Recovery Hardening Plan

## Goal

Prove that jobs and results remain correct and inspectable across transient Supabase failures, worker crashes, process restarts, retries and concurrent workers — independently of Render.

## Existing implementation surfaces

- `supabase_jobs.py`: Supabase Data REST adapter, job submission, lookup, claim RPC, finish/update and worker loop.
- `async_jobs.py`: SQLite fallback manager and local persistence/recovery behavior.
- `supabase/migrations/20261211000000_agix_experiment_jobs.sql`: table, RLS/grants, atomic claim RPC and atomic queue-submit RPC.
- `app.py`: backend selection and async API routes.
- `test_supabase_jobs.py`: initial adapter unit tests.
- `test_async_jobs.py`: SQLite persistence, restart, queue and API tests.

## Important current risks to investigate

1. **Recovery ownership / multi-instance safety:** startup currently requeues all `running` rows. With multiple live processes, one process could requeue another process's active job. Introduce worker identity, lease expiry and conditional reclaim.
2. **Lease model:** add `lease_owner`, `lease_expires_at`, heartbeat/last-progress fields and a monotonic attempt counter. Claims must be atomic and only expired leases may be reclaimed.
3. **At-least-once semantics:** recovery can repeat execution. Keep result writes idempotent and document at-least-once behavior. Use job ID plus attempt/version fencing so a stale worker cannot overwrite a newer attempt.
4. **Terminal-state invariants:** completed jobs must have a result and completion timestamp; failed jobs must have an error; queued/running jobs must not expose a completed result.
5. **Atomic completion:** write status, result, error and timestamps in one database update; ensure result serialization rejects NaN/Infinity and malformed payloads.
6. **HTTP retry policy:** classify retryable network errors and HTTP 408/429/5xx separately from permanent 4xx/schema/auth failures. Use bounded exponential backoff with jitter and a total time budget.
7. **Response validation:** validate Supabase response shape, expected row count, UUID and status fields; fail closed on malformed/missing `Content-Range` or RPC payloads.
8. **Credential handling:** verify URL is an HTTPS project URL, key is present only server-side, never log key/header values, and redact secrets from exception messages.
9. **Concurrency:** test concurrent submission capacity enforcement and concurrent worker claims. The SQL advisory lock and `SKIP LOCKED` should be verified against a real isolated test database.
10. **Schema compatibility:** migration should be repeatable; test constraints, RLS, grants and RPC execute permissions with anonymous, authenticated and service-role contexts.

## Proposed implementation sequence

### A. Adapter contract tests (offline)
- GET/POST/PATCH request construction and headers.
- Correct URL joining and query escaping.
- JSON serialization with NaN rejection.
- HTTP 401/403 permanent failure; 408/429/5xx retry classification.
- Timeout, connection reset and malformed JSON.
- Empty result, malformed result and unexpected response types.
- Secret redaction in all exceptions/logs.

### B. Real Supabase integration tests (isolated project/schema)
- Apply migration to disposable test project/schema.
- Submit job and read it back.
- Verify exact queue capacity enforcement under concurrent submissions.
- Claim from two independent workers; ensure no duplicate simultaneous claim.
- Complete job and verify durable result after client/process restart.
- Verify RLS and grants: anon/authenticated denied, service role permitted.
- Verify migration can be reapplied safely.

### C. Recovery and fault injection
- Crash after claim, before execute.
- Crash during execute.
- Crash after execute, before completion write.
- Timeout during completion write; reconnect and inspect whether commit occurred.
- Expire a lease and recover it.
- Stale worker attempts to finish after a newer attempt has claimed the job.
- Repeated recovery must not duplicate terminal results.
- Permanently failing job reaches inspectable failed/dead-letter state after bounded attempts.

### D. Persistence invariants
- Completed => result present, completed_at present, no error.
- Failed => error present, completed_at present.
- Queued => no active lease, no result.
- Running => valid lease owner and expiry.
- attempt_count is monotonic and increments exactly once per successful claim.
- Results remain byte/JSON-equivalent after reload.

## Acceptance criteria

- Offline adapter suite passes deterministically.
- Real Supabase integration suite passes against a dedicated test project/schema.
- Concurrent tests prove atomic queue limits and unique claims.
- Crash matrix proves safe reclaim and stale-worker fencing.
- Persisted completed results survive process restart and independent client retrieval.
- No secrets in repository, test artifacts or logs.
- SQLite tests continue to pass independently.
- No Render deployment work is required to establish any of these results.

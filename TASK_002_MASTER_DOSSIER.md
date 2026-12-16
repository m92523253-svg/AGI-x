# Task 002 — Master Engineering Dossier

## 1. Objective

Build a reproducible AGI-X research experiment investigating U.S. equity-market structure using public datasets. The system must collect source data, preserve provenance, calculate descriptive measures, classify evidence honestly, and expose results through an asynchronous job interface that can be inspected independently of a long-running HTTP request.

The task is not an automated trading system. It must remain read-only: no trades, transactions, account access, market manipulation, or unauthorized access.

## 2. Research question

How do FINRA-reported daily short-sale volume ratios vary across securities and dates, and how do observations align with broad market volatility regimes?

The experiment combines:
- FINRA Reg SHO daily Consolidated NMS (CNMS) short-sale volume files.
- Cboe VIX historical daily prices as broad volatility context.
- SEC MIDAS individual-security quarterly metrics as an experimental historical cross-check.

## 3. Implemented research pipeline

### FINRA
- Daily source URL pattern: `https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt`
- Pipe-delimited format.
- Validates mandatory columns, dates, finite/non-negative volume values, logical volume bounds, and numeric record-count trailer.
- Aggregates facility rows by symbol and trade date before computing ratios.
- Records source URL and SHA-256 for retrieved files.
- Date range limited to 14 calendar days; future dates rejected.
- Bounded concurrent collection was added in a later PR candidate, capped at four workers and preserving input order.

### Cboe VIX
- Official CSV: `https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`
- Parses OHLC values, validates bounds, filters to the requested dates and records SHA-256.
- VIX is expected 30-day S&P 500 volatility context, not a direct measure of security-level liquidity.

### SEC MIDAS (experimental)
- Quarterly archive adapter for selected tickers.
- Validates ZIP/CSV structure and requested symbols; records SHA-256.
- GitHub Actions live smoke access returned HTTP 403. The adapter passed mocked archive/parser tests, but live SEC retrieval remained unverified.
- This source is not required for the active FINRA + Cboe experiment.

## 4. Evidence policy and limitations

Evidence level: `DESCRIPTIVE_PUBLIC_DATA`.

The system must not infer that:
- FINRA short-sale volume equals short interest or net short positioning.
- A high short-volume ratio proves manipulation or abusive trading.
- VIX is a direct measure of liquidity or a sufficient security-level control.
- Correlation or coincident movements establish causation.

Unavailable or unpublished source files must be represented as unavailable, never silently replaced with zero.

## 5. Asynchronous execution

The synchronous route remains for compatibility, but the durable workflow is:

1. Client submits a bounded request.
2. API validates dates and queue capacity.
3. API returns HTTP 202 and a UUID job ID immediately.
4. Bounded workers claim queued work.
5. Client polls status.
6. Completed result is retrieved by a separate endpoint.
7. Job request, status, timestamps, result and error remain stored.

The async API avoids relying on a browser Swagger request remaining open for the entire experiment.

## 6. Storage backends

### SQLite
- Local development/test fallback.
- `AGIX_JOB_DB_PATH` selects the database file.
- WAL mode and a busy timeout are enabled.
- Startup requeues rows left in `running`.
- SQLite fallback on ephemeral hosting storage is not durable across instance replacement.

### Supabase PostgreSQL
- Server-side Data REST adapter uses `SUPABASE_URL` and `SUPABASE_SECRET_KEY`.
- Secret key is never included in source control or client-side code.
- Table: `public.agix_experiment_jobs`.
- RLS enabled; privileges revoked from `anon` and `authenticated`; service role granted access.
- SQL functions provide atomic job submission and atomic worker claiming with `FOR UPDATE SKIP LOCKED`.
- Advisory transaction lock protects queue capacity check plus insertion.
- `attempt_count` increments when a worker claims a job.

The adapter and schema exist, but the next milestone must independently test real Supabase persistence, failure behavior, and recovery without depending on Render.

## 7. Historical validation record

Repository/PR descriptions and prior project notes report:
- Initial Experiment 002 implementation: 17 focused tests passed; Python compilation passed.
- FINRA and Cboe live-source smoke checks passed.
- SEC MIDAS live access returned HTTP 403 from GitHub-hosted runner; marked experimental.
- Async job API, bounded workers, persistent job/result records and startup recovery were added.
- Supabase adapter unit-test step and Python compilation were reported passing in the relevant CI run.
- Deterministic research-review agents were added and tested.
- A later live async job was reported completed for 2026-12-08 through 2026-12-10 using the SQLite fallback: 37,027 FINRA rows, 12,740 securities, three of three days, and VIX closes reported as 21.83, 20.73 and 26.23. This run is evidence that the API workflow completed with fallback storage; it is **not** proof of Supabase persistence.

These are historical reported results, not a fresh test execution performed while creating this archive.

## 8. Current next stage

Focus exclusively on:
1. Supabase storage adapter correctness and resilience.
2. Job recovery after process/worker interruption.
3. Persistence invariants and result integrity.
4. Deterministic fault-injection tests.
5. Independent local Supabase integration tests.

No Render deployment troubleshooting, credential rotation, or hosting configuration work is part of this stage.

# Task 002 — Implementation History and Decisions

## Pull request / commit trail

Repository: `https://github.com/m92523253-svg/AGI-x`

### PR #2 — Initial Experiment 002 research pipeline
- Title: Deploy verified AGI-X Research Experiment 002 to RSI backend.
- Branch: `feature/AGIX-RE-002-wallstreet-research`
- Head commit: `851b3a563183a97dbf229978c89078194beec252`
- Merged into `deployment/rsi-backend`.
- Reported validation: 17 focused tests passed, Python compilation passed, FINRA and Cboe smoke checks passed.
- SEC MIDAS remained experimental due HTTP 403.

### PR #3 — Durable asynchronous jobs
- Title: Add durable asynchronous Experiment 002 jobs.
- Branch: `feature/experiment-002-async-jobs`
- Head commit: `7c52c99fa3e8ef34615681a92c3b2e473284c6da`
- Merged into `deployment/rsi-backend`.
- Added HTTP 202 job submission, bounded workers, persistent job/result records, startup recovery, status/result endpoints, Supabase PostgreSQL adapter and migration, SQLite local fallback.
- Supabase SQL uses atomic queue submission and `FOR UPDATE SKIP LOCKED` claim.
- Initial validation reported adapter unit tests and Python compilation passed; full live Supabase durability still needed independent proof.

### PR #4 — Manual GitHub Actions runner
- Title: Add manual GitHub Actions runner for live Experiment 002.
- Branch: `feature/experiment-002-github-runner-main`
- Head commit: `bafef6016fbef71954842c8fd49f2b173f4c3c91`
- Merged into `main`.
- Workflow submits one job, polls status, retrieves result, and preserves JSON artifacts for 30 days.
- Workflow uses public API; no Supabase secret is embedded.

### PR #5 — Deterministic specialist review agents
- Title: Add parallel specialist agents for Experiment 002 verification.
- Branch: `feature/task-002-multi-agent-review`
- Head commit: `b6b9288771868c234df7b916f27b1d8b11ebed62`
- Merged into `deployment/rsi-backend`.
- Added four bounded deterministic reviewers: provenance, statistical audit, market-context validation, adversarial critique.
- These are software checks, not independent LLM opinions.

### PR #6 — Resilient startup and parallel FINRA collection
- Title: Harden Experiment 002 storage startup and parallelize FINRA collection.
- Branch: `feature/experiment-002-resilient-parallel-collection`
- Head commit: `6ac93e888592b4cba291fe8c3dd91e02473d3229`
- PR closed without a recorded merge commit at archive time; treat its changes as a candidate, not confirmed deployed/mainline code.
- Proposed bounded four-worker FINRA fetch and SQLite startup fallback when Supabase initialization fails.
- Added a storage fallback test.
- Its operational note concerned malformed Supabase URL configuration, but deployment troubleshooting is explicitly excluded from the next stage.

### PR #7 — Live async acceptance test
- Title: Add live asynchronous Experiment 002 acceptance test.
- Branch: `test/task-002-live-async-acceptance`
- Head commit: `f840cc8823f66876a57f15fbde7cad5488f9dcd5`
- Merged into `deployment/rsi-backend`.
- Added a standard-library end-to-end acceptance test for health, async config, job submission, polling, persisted result retrieval and populated FINRA output.

## Important run observations from project history

- Initial synchronous endpoint: `POST /api/research/experiment-002`.
- Swagger browser request timed out; that did not prove the backend computation failed. It motivated the separate asynchronous interface.
- Asynchronous endpoint: `POST /api/research/experiment-002/jobs`.
- A live job was reported completed for 2026-12-08 through 2026-12-10 with:
  - 37,027 FINRA rows
  - 12,740 securities
  - 3 of 3 requested days retrieved
  - VIX closes reported as 21.83, 20.73 and 26.23
- That run used the SQLite fallback. It is not evidence that Supabase was the active persistent store.

## Decision now

Keep deployment troubleshooting out of scope. Validate the adapter, SQL, job lifecycle, crash recovery and persistence independently, first offline and then against a dedicated Supabase test project.

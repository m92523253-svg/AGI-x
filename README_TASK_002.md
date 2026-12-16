# AGI-X — Task 002 Engineering Dossier

**Prepared:** 2026-12-11  
**Project:** `m92523253-svg/AGI-x`  
**Task:** Task 002 / AGIX-RE-002 — reproducible public-data market-structure research, asynchronous execution, durable job storage, and recovery.

## What this archive contains

- Research scope, data-source details, API contract, implementation history and validation record.
- Supabase schema migration and current adapter/test snapshots.
- SQLite job manager snapshot for local persistence and recovery tests.
- Acceptance matrix and next-stage work plan for storage adapter hardening.
- Exact GitHub commit/PR references so the source state can be reconstructed.

This is an engineering dossier assembled from the Task 002 work recorded in the repository and prior project conversations. It is **not** a new deployment and it does not claim that Supabase production persistence is active.

## Current status at archive time

- Experiment 002 public-data pipeline: implemented.
- Async job submission/status/result API: implemented.
- Local SQLite job persistence and startup requeue logic: implemented.
- Supabase PostgreSQL schema and adapter: implemented; further independent integration, fault-injection and recovery testing remains the next focus.
- Deterministic specialist review agents: implemented.
- Live async experiment: reported completed using SQLite fallback; Supabase durability was not established by that run.
- Render deployment troubleshooting: explicitly out of scope for the next stage.

## Start here

1. `docs/TASK_002_MASTER_DOSSIER.md`
2. `docs/RESEARCH_EXPERIMENT_002.md`
3. `docs/ASYNC_EXPERIMENT_JOBS.md`
4. `docs/STORAGE_ADAPTER_AND_RECOVERY_PLAN.md`
5. `docs/ACCEPTANCE_TEST_MATRIX.md`
6. `SOURCE_MANIFEST.md`

## Security

No real Supabase secret key, database password, access token, or other credential is included. Use a dedicated test project/schema and inject secrets through local environment variables or a secret manager. Never commit them.

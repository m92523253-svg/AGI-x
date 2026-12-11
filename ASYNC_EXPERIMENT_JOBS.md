# AGI-X asynchronous Experiment 002 jobs

## API

Submit without holding the HTTP connection open:

```http
POST /api/research/experiment-002/jobs
Content-Type: application/json

{"start_date":"2026-12-08","end_date":"2026-12-10"}
```

The API returns HTTP **202 Accepted** with `job_id`, `status_url` and
`result_url`. Poll `GET /api/research/experiment-002/jobs/{job_id}` for
`queued`, `running`, `completed` or `failed`. A completed status document
includes the persisted result. Retrieve only the result with
`GET /api/research/experiment-002/jobs/{job_id}/result`. The result includes
the FINRA daily manifest and SHA-256 values, FINRA record counts, and Cboe VIX
observations produced by the existing experiment runner.

The existing synchronous `POST /api/research/experiment-002` route remains
available for compatibility.

## Worker and queue limits

- Two worker threads by default; `AGIX_JOB_WORKERS` can be set from 1 to 4.
- At most 20 queued + running jobs by default;
  `AGIX_JOB_MAX_OUTSTANDING` can be set from 1 to 100.
- A full queue returns HTTP 429 rather than silently dropping work.
- Jobs are claimed in a SQLite `BEGIN IMMEDIATE` transaction.
- A process restart requeues jobs left in `running`; execution is therefore
  at-least-once, not exactly-once. Completed result rows are retained.

## Persistent storage requirement

Set `AGIX_JOB_DB_PATH` to a SQLite file on a persistent mounted volume.
For the Render service, attach a persistent disk and set the path to a location
on that mount, such as `/var/data/agix_jobs.sqlite3`. The repository's
current Render service is configured on the free plan and this change does not
silently upgrade the plan or create billable infrastructure. Without a
persistent mounted volume, SQLite data can be lost when the hosting platform
replaces the instance filesystem; local SQLite persistence alone is not a
claim of cross-deploy durability.

For multi-instance production deployment, move the job ledger to a managed
PostgreSQL database and use a shared worker/queue design. SQLite on a single
mounted disk is intended for the current single-instance backend.

## Operational notes

The queue is user-triggered; `autonomous_execution` remains false. The job
API does not bypass source protections or change the FINRA/Cboe adapters.

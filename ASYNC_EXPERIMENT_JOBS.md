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
- When `SUPABASE_URL` and `SUPABASE_SECRET_KEY` are configured, job records and results use Supabase PostgreSQL. Workers claim jobs through a Postgres `FOR UPDATE SKIP LOCKED` function. A transaction-scoped advisory lock makes queue-capacity checking and job insertion atomic.
- A process restart requeues jobs left in `running`; execution is therefore
  at-least-once, not exactly-once. Completed result rows are retained.

## Persistent storage configuration

The configured free alternative is Supabase PostgreSQL. Set these variables
on the backend service:

- `SUPABASE_URL`: `https://gotgzglkrezxydcoadan.supabase.co`
- `SUPABASE_SECRET_KEY`: a server-only `sb_secret_...` key created in the
  Supabase Dashboard under Project Settings → API Keys.

Never put the secret key in Git, browser code, public docs, or chat. Set it
only as a protected Render environment variable. The Supabase table has RLS
enabled, and `anon`/`authenticated` privileges are revoked; only the server
secret key's service role can access it. The SQL schema, atomic queue-submit function, and atomic claim
function are in `supabase/migrations/20261211000000_agix_experiment_jobs.sql`.

If the two Supabase variables are absent, the backend falls back to local
SQLite for development only. On Render's free ephemeral filesystem, that
fallback is not durable across instance replacement or spin-down. Do not
consider the production job store configured until `/api/status` reports
`supabase_postgres`.

## Operational notes

The queue is user-triggered; `autonomous_execution` remains false. The job
API does not bypass source protections or change the FINRA/Cboe adapters.

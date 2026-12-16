# AGI-X asynchronous Experiment 002 jobs

## API

Submit without holding the HTTP connection open:

```http
POST /api/research/experiment-002/jobs
Content-Type: application/json

{"start_date":"2026-12-08","end_date":"2026-12-10"}
```

The API returns HTTP **202 Accepted** with `job_id`, `status_url` and `result_url`.

- `GET /api/research/experiment-002/jobs/{job_id}` returns job status and, when completed, the persisted result.
- `GET /api/research/experiment-002/jobs/{job_id}/result` retrieves the result document.
- Statuses: `queued`, `running`, `completed`, `failed`.
- The legacy synchronous `POST /api/research/experiment-002` route remains for compatibility.

## Worker and queue limits
- Two worker threads by default; configured maximum is four.
- At most 20 queued + running jobs by default; configured maximum is 100.
- Full queue returns HTTP 429.
- Supabase worker claim uses PostgreSQL `FOR UPDATE SKIP LOCKED`.
- SQLite uses transactional row claiming.
- Process restart requeues jobs left in `running`; execution is **at-least-once**, not exactly-once. This means an execution that was interrupted after an external side effect could be repeated. Current Experiment 002 is read-only, but result writes and future side effects still need idempotency safeguards.

## Persistent storage configuration

Supabase PostgreSQL is the intended durable backend. Required environment variables:
- `SUPABASE_URL`: project HTTPS URL.
- `SUPABASE_SECRET_KEY`: server-only key.

Never put the secret key in Git, browser code, public docs, or chat. No secret is included in this archive.

If the Supabase variables are absent, the backend falls back to local SQLite for development. SQLite on ephemeral hosting storage is not durable across instance replacement.

## Operational note
The queue is user-triggered. `autonomous_execution` remains false.

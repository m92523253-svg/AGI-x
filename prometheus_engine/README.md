# PROMETHEUS Independent Research Engine

This package is the independent API runtime for the experimental AGI-XAT research assistant. It is not a claim of autonomous general intelligence.

## Run

Python 3.11 or newer is required.

```bash
python -m pip install "fastapi>=0.115,<1" "uvicorn[standard]>=0.30,<1" "pydantic>=2.8,<3"
export PROMETHEUS_MODEL_ENDPOINT="http://127.0.0.1:11434/v1/chat/completions"
export PROMETHEUS_MODEL="qwen2.5-coder:7b"
export PROMETHEUS_DB="./data/prometheus.sqlite3"
export PROMETHEUS_ACCESS_TOKEN="<long-random-api-token>"
uvicorn prometheus_engine.app:app --host 127.0.0.1 --port 8000
```

Keep provider API keys on the backend host. Set `PROMETHEUS_API_KEY`; `OPENROUTER_API_KEY` is accepted as a fallback. Individual research requests cannot override the model endpoint or credentials.

## API

- Public operational routes: `GET /health`, `GET /ready`, `GET /`, and API documentation routes.
- Protected routes require `Authorization: Bearer $PROMETHEUS_ACCESS_TOKEN`.
- `POST /sessions` and `GET /sessions/{id}/messages`
- `POST /api/v1/research` or `POST /ask`
- `POST /sessions/{id}/evidence`
- `POST /csg`, `GET /csg`, and `GET /csg/{id}/{version}`
- `POST /csg/{id}/{version}/verification`
- `POST /csg/{id}/{version}/transition?target=...`

If `PROMETHEUS_ACCESS_TOKEN` is unset, protected routes fail closed with HTTP 401.


- `GET /compute/capabilities` returns the deterministic math task registry.
- `POST /compute` accepts `task_type` and a typed JSON payload for rational arithmetic, modular operations, polynomial evaluation, determinants and exact linear systems.
- `/learning` provides authenticated exact-rational mechanism synthesis, CSG metadata, append-only persistence, validation, reuse and retirement. See `docs/PERSISTENT_MATHEMATICAL_LEARNING.md` and `docs/PROMETHEUS_CSG_LEARNING_CHECKPOINT.md`.
- `PROMETHEUS_MODEL_MODE=disabled` is the default for `/compute`; unsupported tasks return HTTP 422 and never fall back to inference.
- The existing `/ask` and `/api/v1/research` endpoints remain model-provider-backed.

## CSG verification trust boundary

Configure a separate high-entropy verifier secret and explicit server-side allowlist:

```bash
export PROMETHEUS_VERIFIER_TOKEN="<different-long-random-secret>"
export PROMETHEUS_TRUSTED_VERIFIERS="independent-verifier-service"
```

The verification endpoint requires:
- The API access bearer token in `Authorization`.
- The verifier bearer token in `X-PROMETHEUS-VERIFIER-TOKEN`.
- A verifier ID in the server-side allowlist.
- The exact `genome_digest` returned when the immutable CSG version was created.
- A 64-character `evidence_digest` supplied by the verifier.

The stored genome digest is compared before a verification can be recorded. Promotion to `VERIFIED` requires a passing verification bound to the exact stored genome digest. Legacy verification records without a genome digest are not eligible for promotion.

This is an access-control and payload-binding gate, not proof of scientific independence or proof that the referenced evidence artifact is genuine. A separately operated verifier, signed artifacts, reproducible test execution and audit review are still required.

## Evidence semantics

Model-generated responses are labelled `MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED`. Submitted claims are stored as `UNVERIFIED`. No model-generated answer can verify itself.

## Background job fencing

The AGI-X experiment queue uses SQLite transactions and monotonically increasing lease/fencing tokens. A worker can commit only while its token matches the active job token. Recovery increments the token before requeueing; late results from the prior worker are rejected and recorded in `experiment_job_events`.

This protects persisted job state from stale workers. It does not provide exactly-once execution of external side effects. Recovery can cause re-execution, so any executor that performs side effects must supply its own idempotency controls. Lease expiry/renewal and long-running worker heartbeats remain future work.

## Explicit limitations

This increment does not yet implement the complete autonomous planner, research/search adapters, sandboxed execution, experiment scheduler, independently operated verifier service, cross-model transfer programme, replicated learning evaluation or complete Android release. Do not describe this package as a complete PROMETHEUS system.

- `prometheus_loop` provides a durable SQLite research-loop supervisor and bounded parallel specialist-lane scheduler. See `docs/PROMETHEUS_DURABLE_LOOP.md`.
- The unattended loop requires a reviewed `PROMETHEUS_LOOP_EXECUTOR` adapter and a persistent host/service supervisor; it is not automatically enabled by the API deployment.

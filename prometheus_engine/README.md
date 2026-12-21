# PROMETHEUS Independent Research Engine

This package is the independent API runtime for the experimental AGI-XAT research assistant. It is not a claim of autonomous general intelligence.

## Run

Python 3.11 or newer is required.

```bash
python -m pip install "fastapi>=0.115,<1" "uvicorn[standard]>=0.30,<1" "pydantic>=2.8,<3"
export PROMETHEUS_MODEL_ENDPOINT="http://127.0.0.1:11434/v1/chat/completions"
export PROMETHEUS_MODEL="qwen2.5-coder:7b"
export PROMETHEUS_DB="./data/prometheus.sqlite3"
uvicorn prometheus_engine.app:app --host 127.0.0.1 --port 8000
```

Keep provider API keys on the backend host. Individual research requests cannot override the model endpoint or credentials.

## API

- `GET /health` and `GET /ready`
- `POST /sessions` and `GET /sessions/{id}/messages`
- `POST /api/v1/research` or `POST /ask`
- `POST /sessions/{id}/evidence`
- `POST /csg`, `GET /csg`, and `GET /csg/{id}/{version}`
- `POST /csg/{id}/{version}/verification`
- `POST /csg/{id}/{version}/transition?target=...`

## Verification trust boundary

Configure a high-entropy backend secret and an explicit server-side verifier allowlist:

```bash
export PROMETHEUS_VERIFIER_TOKEN="<long-random-secret>"
export PROMETHEUS_TRUSTED_VERIFIERS="independent-verifier-service"
```

The endpoint requires the bearer token and an allowlisted verifier ID. This is an access-control gate, not proof of scientific independence. A separately operated verifier, signed evidence, reproducible test artifacts and audit review are still required.

## Evidence semantics

Model-generated responses are labelled `MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED`. Submitted claims are stored as `UNVERIFIED`. No model-generated answer can verify itself.

## Explicit limitations

This increment does not yet implement the complete autonomous planner, research/search adapters, sandboxed execution, experiment scheduler, independent verifier service, cross-model transfer programme, learning evaluation or Android APK. Those remain open work. Do not describe this package as a complete PROMETHEUS system.

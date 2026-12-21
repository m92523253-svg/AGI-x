---
title: AGI-XAT PROMETHEUS
emoji: 🧪
colorFrom: gray
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# AGI-XAT PROMETHEUS API

Independent FastAPI backend for the AGI-XAT Android client.

## Health

- `GET /`
- `GET /health`
- `GET /ready`

## Configure Space secrets

Set these in the Hugging Face Space settings before using research requests:

- `PROMETHEUS_API_TOKEN`: long random bearer token required by all data and research endpoints; enter the same token in the Android app Settings. Keep it secret.
- `PROMETHEUS_MODEL_ENDPOINT`: full OpenAI-compatible chat-completions endpoint URL.
- `PROMETHEUS_MODEL`: model identifier accepted by that endpoint.
- `PROMETHEUS_API_KEY`: provider API key, if required by the provider.
- `PROMETHEUS_VERIFIER_TOKEN`: separate high-entropy token for the trusted verifier endpoint.
- `PROMETHEUS_TRUSTED_VERIFIERS`: comma-separated trusted verifier IDs.

The model endpoint and model name are required for `/ready` to report ready. Never commit secrets to GitHub.

## Persistence

The container defaults SQLite to `/data/prometheus.sqlite3`. Enable persistent storage for this Space and mount it at `/data` before relying on research-session durability. Without persistent storage, data may be lost when the Space is rebuilt or restarted.

## Security and scientific status

The service requires `PROMETHEUS_API_TOKEN` for every data and research endpoint. The `/`, `/health`, and `/ready` probes are public. Keep the Space source free of secrets, set the token only as a Space secret, and enter it in the Android client Settings. Do not use a short or reused token. Model-generated answers are labelled `MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED`. A configured verifier credential is not itself proof of scientific independence. This is an experimental research service, not a validated AGI system.

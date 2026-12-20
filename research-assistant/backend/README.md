# AGI-XAT independent research assistant — backend

FastAPI + SQLite service. No Base44 dependency.

## Run locally
```bash
cd research-assistant/backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export AGIXAT_PROVIDER=ollama
export AGIXAT_BASE_URL=http://127.0.0.1:11434
export AGIXAT_MODEL=qwen2.5:7b
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
For an OpenAI-compatible provider set `AGIXAT_PROVIDER=openai-compatible`, `AGIXAT_BASE_URL` to the provider's API root, `AGIXAT_MODEL`, and `AGIXAT_API_KEY` in the environment. Never commit credentials.
Set `AGIXAT_DB_PATH` to a persistent volume in deployment. Production deployments must terminate TLS at a trusted reverse proxy and restrict network access; do not expose Ollama directly to the public internet.

## API
- `GET /health`, `GET /modes`
- `POST /chat` with conversation_id (optional), message and one of seven modes
- `GET /conversations`, `GET /conversations/{id}`
- `GET/POST/PUT/DELETE /memories`
- `GET/POST /evidence` — evidence records include SHA-256 of the stored excerpt
- `GET/POST /experiments` — creation records a design; it does not execute code
- `GET /github/{owner}/{repo}` — public GitHub repository metadata; optional token improves rate limits

Memory retrieval in this initial slice is deterministic lexical overlap, not embeddings. The audit log is append-only. No arbitrary shell execution endpoint exists.

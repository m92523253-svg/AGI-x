# Backend deployment

## Docker deployment

1. Install Docker Engine and the Compose plugin.
2. Copy `.env.example` to `.env`.
3. Generate a long random `AGIXAT_API_ACCESS_TOKEN`; keep it private.
4. Choose an Ollama model tag and set `AGIXAT_MODEL`.
5. Run `docker compose up -d --build` from this directory.
6. Pull the model: `docker compose exec ollama ollama pull qwen2.5:7b` (replace with the configured model).
7. Configure the Android app with the backend URL and bearer token.

The backend port is bound to loopback only. Do not expose port 8000 directly to the public internet. For remote Android access, place a TLS reverse proxy or trusted private VPN gateway in front of it. Restrict access, enable rate limiting, and protect logs and backups.

## OpenAI-compatible provider

Set `AGIXAT_PROVIDER=openai-compatible`, `AGIXAT_BASE_URL`, `AGIXAT_MODEL`, and `AGIXAT_API_KEY` in the backend's private `.env`. Remove the Ollama dependency from Compose if it is not needed. Provider credentials remain on the backend and are never embedded in the APK.

## Persistence and recovery

SQLite is stored in the named `agixat_data` volume. Back up that volume consistently while the service is stopped or use a SQLite-aware backup procedure. Ollama model data is stored separately in `ollama_models`.

## Security limitations

Bearer authentication is a single shared application token, not per-user identity or role-based access control. Configure a strong token and TLS. Production use still requires a hardened deployment review, rate limiting, monitoring, backup/restore drills and a managed secret store.

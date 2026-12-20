# AGI-XAT 2.0 — Independent Research Assistant

This is a separate, provider-configurable Android + Python application. It is not a Base44 wrapper. The current implementation branch is an engineering work-in-progress; do not treat the APK or all release criteria as complete until the CI and device acceptance gates pass.

## Architecture
- Android: Kotlin, Jetpack Compose, Java HttpURLConnection networking, AndroidX lifecycle.
- Backend: Python 3.11+, FastAPI, SQLite.
- Providers: Ollama `/api/chat` and OpenAI-compatible `/v1/chat/completions`.
- Modes: research, quick answer, planning, critic, comparison, experiment design, formal verification. Each invokes the configured real model; there is no canned answer fallback.
- Persistence: conversations, messages, episodic/semantic/procedural/project memories, evidence, experiment designs, append-only audit events.
- GitHub: read-only repository metadata, commit and workflow-run inspection through the GitHub API.
- PROMETHEUS: interfaces and execution lifecycle are future work; not claimed operational here.

See `backend/README.md`, `android/README.md`, and `DEPLOYMENT.md`. Production requires a configured bearer token and HTTPS reverse proxy.

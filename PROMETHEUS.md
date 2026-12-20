# PROMETHEUS — Independent AGI-X Research Assistant

PROMETHEUS is a separate product. It does not embed or depend on Base44 authentication, services, databases, or website assets.

The Android APK bundles its own local UI and Kotlin model bridge. Projects, chat history and evidence are stored on-device. AI requests go directly to the user-configured OpenAI-compatible endpoint; Ollama on a trusted LAN is supported. No PROMETHEUS account is needed.

The Python FastAPI + SQLite engine is separately runnable:
- Install dependencies from prometheus_engine/requirements.txt
- Run: uvicorn prometheus_engine.app:app --host 127.0.0.1 --port 8765
- Configure PROMETHEUS_MODEL_ENDPOINT, PROMETHEUS_MODEL and optionally PROMETHEUS_API_KEY.
- Keep the API bound to localhost unless an authentication layer is added and reviewed.

Initial capabilities: research chat, local projects, evidence ledger, session persistence API, provenance/status fields, model adapter and JSON export. Autonomous web research, sandboxed code execution, multi-agent orchestration, Causal Skill Genome evolution and cross-model transfer are not complete in this initial release and must not be claimed as verified. The model-generated response status is explicitly not independently verified.

Security limits: Android local workspace data is not encrypted in this initial build. Do not commit API keys. Avoid untrusted model endpoints. CI APK is debug-key signed for sideload testing, not Play Store release.

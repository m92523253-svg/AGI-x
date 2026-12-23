# PROMETHEUS — Independent AGI-X Research Assistant

PROMETHEUS is an experimental research-assistant track within AGI-X. It is not a claim of autonomous general intelligence.

The Android APK bundles its own local UI and Kotlin model bridge. Projects, chat history and evidence are stored on-device. AI requests go directly to the user-configured OpenAI-compatible endpoint; Ollama on a trusted LAN is supported. No PROMETHEUS account is needed.

The Python FastAPI + SQLite engine is separately runnable. See [prometheus_engine/README.md](prometheus_engine/README.md) for setup and API details.

## Current implemented boundaries

- Research chat through a configured OpenAI-compatible provider.
- SQLite-backed sessions, messages and evidence records.
- Model-generated answers are explicitly labelled as not independently verified.
- CSG records are immutable by genome ID/version; promotion requires an authenticated, allowlisted verifier and a verification record bound to the exact stored genome digest.
- The background experiment queue uses transactional claims and monotonically increasing fencing tokens. Recovery invalidates previous worker tokens; stale workers cannot commit over a replacement worker's result.
- Protected API routes require a server-side `PROMETHEUS_ACCESS_TOKEN`. Health/readiness and API documentation routes remain public.
- The CSG verifier uses a separate `X-PROMETHEUS-VERIFIER-TOKEN` header so API-client and verifier credentials do not collide.

## Research capabilities not yet established

Autonomous web research, sandboxed code execution, complete multi-agent orchestration, typed CSG compilation, independent verifier infrastructure, controlled learning, cross-model transfer and autonomous self-improvement are not complete or independently validated. Do not claim these capabilities as achieved.

## Operational and security limits

- Keep the API bound to localhost or a trusted private network until a full deployment threat-model review is complete, even though bearer-token authentication is present.
- Configure provider keys only on the backend host. `PROMETHEUS_API_KEY` is supported; `OPENROUTER_API_KEY` is accepted as a provider-key fallback.
- Configure `PROMETHEUS_ACCESS_TOKEN`, `PROMETHEUS_VERIFIER_TOKEN` and `PROMETHEUS_TRUSTED_VERIFIERS` separately.
- A verifier allowlist and token are access controls, not proof of independent scientific verification. The verifier must be separately operated and its test artifacts must be independently reviewable.
- CSG verification now checks the exact CSG payload digest. The supplied evidence digest is retained, but this API does not itself fetch or cryptographically validate the verifier's external artifact.
- Job fencing prevents stale result commits, but recovery can re-execute a task. Exactly-once external side effects are not guaranteed; side-effecting executors still need idempotency controls.
- Android local workspace data is not encrypted in this initial build. Do not commit API keys.
- CI APKs are debug-key signed for sideload testing, not Play Store release. CI builds do not establish physical-device acceptance.

## Validation policy

A passing test suite establishes only the behaviors exercised by that suite. It does not establish AGI, general learning, transfer, secure deployment, production readiness or physical-device acceptance. Preserve failed runs and report evidence boundaries explicitly.

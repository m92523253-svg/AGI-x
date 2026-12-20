# Build status checkpoint

Updated: 2026-12-20

## Implemented source

- Independent application source is on branch `app/independent-research-assistant-v1`.
- Python FastAPI backend and SQLite schema: conversations, messages, four memory classes, evidence, research records, experiments and append-only audit events.
- Ollama and OpenAI-compatible chat adapters; seven mode-specific prompts invoke the configured model. Provider failure returns an error rather than a fabricated answer.
- Live provider probe endpoint; Android connection test calls the model rather than merely checking backend health.
- Android Kotlin + Jetpack Compose client: backend URL configuration, mode selection, chat, conversation history, memory/evidence viewing.
- GitHub repository metadata, recent commit and Actions run inspection endpoints.
- PROMETHEUS extension Protocol contracts exist; no mechanism lifecycle implementation is claimed.
- Experiment design and externally supplied result provenance are supported; arbitrary experiment code execution is not implemented.

## Verification

- First CI run: backend test collection failed because pytest imported the monorepo root package. CI now copies the backend to a temporary isolated directory before testing; this correction has not yet been verified by a subsequent CI run.
- First Android build: Gradle dependency resolution failed after Maven Central returned HTTP 429. A Google-hosted Maven Central mirror was added; the updated build has not yet been verified.
- Android emulator instrumentation stage has been added to CI.
- No APK artifact is currently verified or available for installation.
- No physical Android device test has occurred.

## Release blockers

- Live Ollama/OpenAI provider integration tests against a configured provider.
- Production API authentication and rate limiting; do not expose the current unauthenticated API publicly.
- Complete memory create/edit/delete UI in Android.
- Evidence URL fetching/collection and source validation beyond manually submitted evidence excerpts.
- Sandboxed experiment execution and independent reproducibility verification.
- Operational PROMETHEUS discovery, compilation, falsification, verification, transfer and recombination.
- CI rerun and successful APK build.
- Owner-managed signing secrets for a production-signed release APK.
- Physical-device install, launch, network, restart and persistence acceptance tests.
- HTTPS backend deployment and security validation.

No PASS is assigned merely because source code exists.

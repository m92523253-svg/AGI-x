# Build status checkpoint

Updated: 2026-12-20

## Implemented source

- Independent application branch: `app/independent-research-assistant-v1`.
- FastAPI backend and SQLite schema: conversations, messages, episodic/semantic/procedural/project memories, evidence, research records, experiments and append-only audit events.
- Ollama and OpenAI-compatible provider adapters; all seven modes route to the configured model. Provider failures return errors rather than canned answers.
- Bearer API token support; production mode fails closed when no access token is configured.
- Android Kotlin + Jetpack Compose: backend URL/token configuration, seven mode selection, chat, history, memory create/edit/delete, evidence capture/review, research record creation/listing and experiment design/run UI.
- GitHub read-only metadata, recent commit and Actions workflow-run inspection endpoints.
- Dockerfile, Compose deployment template, environment example and deployment/security documentation.
- Bounded numeric experiment evaluator accepts only numeric literals, named variables, basic arithmetic and unary signs. It does not run shell commands or arbitrary Python. Results are marked unverified.
- PROMETHEUS extension Protocol contracts exist; CSG mechanisms remain interfaces only.

## Verification

- Backend CI run #44: 13 tests passed. Run #45 backend job also passed.
- Android CI run #43 failed at manifest merge because debug HTTP permission conflicted with the release manifest. Added an explicit debug-only manifest override; Android run #45 is building the corrected revision.
- Earlier CI attempts found pytest collection and Maven Central rate-limit problems. Isolation and repository mirror fixes were made.
- Android test dependency and instrumentation import newline corruption was found and corrected.
- Android build, emulator instrumentation, APK signature/package checks and artifact upload remain pending in CI run #45.
- No APK artifact is currently verified or available for installation.
- No real configured-provider integration test has been run.
- No physical Android device test has occurred.

## Release blockers

- Obtain a green backend test run and Android Gradle/emulator build.
- Verify provider adapters against a real Ollama or OpenAI-compatible model.
- Add source URL retrieval/validation and evidence source provenance beyond manually captured excerpts.
- Complete research record editing/deletion UI and experiment result review.
- Add rate limiting, hardened deployment, backup/restore tests and TLS reverse proxy configuration.
- Implement and independently test operational PROMETHEUS mechanisms; interfaces do not count.
- Obtain verified debug APK, owner-signed release APK and SHA-256 checksums.
- Perform physical Android installation, launch, network, restart and persistence acceptance tests.

No PASS is assigned merely because source code exists.

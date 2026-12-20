# Build status checkpoint

Updated: 2026-12-20

- Independent application source is on branch `app/independent-research-assistant-v1`.
- Backend and Compose client have been committed.
- First CI run: backend test collection failed because pytest imported the monorepo root package; CI now copies the backend into a temporary isolated directory before testing.
- First Android build: dependency resolution was rate-limited by Maven Central (HTTP 429); a Google-hosted Maven Central mirror was added.
- No APK artifact is yet verified.
- Physical Android device testing has not occurred.
- Production authentication, complete memory management UI, source fetching, sandboxed experiment execution, and operational PROMETHEUS mechanisms remain incomplete.
- Production-signed release APK remains blocked until owner-managed signing secrets are configured.

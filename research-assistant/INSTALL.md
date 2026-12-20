# Installation and operation

## Android
Download the CI artifact named `agixat-android-debug-<commit>`, extract it and install `app-debug.apk`. Android may ask to permit installation from the app used to open the APK. Debug APKs are for testing and are not Play Store releases.

## Backend
Run the FastAPI service on a machine reachable from the phone. Configure the provider and model through environment variables. Keep SQLite on persistent storage. Configure a reverse proxy with TLS before exposing the API beyond a trusted development network.

## Provider setup
- Ollama: set `AGIXAT_PROVIDER=ollama`, `AGIXAT_BASE_URL` to the Ollama host and `AGIXAT_MODEL` to an installed model tag.
- OpenAI-compatible: set `AGIXAT_PROVIDER=openai-compatible`, `AGIXAT_BASE_URL` to the provider API root, `AGIXAT_MODEL` and `AGIXAT_API_KEY`.

API credentials belong on the backend host, never in the APK or Git repository. A physical-device test must use a reachable HTTPS backend before production use.

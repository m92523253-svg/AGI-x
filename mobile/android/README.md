# AGI-XAT Standalone Android Client

Native Android client for the independent PROMETHEUS API. It has no Base44 login, Base44 SDK or Base44 service dependency.

## Build

Requires JDK 17, Android SDK platform 35 and Gradle 8.9.

```bash
cd mobile/android
gradle --no-daemon assembleDebug
```

APK output: `app/build/outputs/apk/debug/app-debug.apk`.

A GitHub Actions workflow builds and uploads the debug APK artifact on changes to this project.

## Connect your phone

1. Install and open AGI-XAT.
2. Open **Settings**.
3. Enter the base URL of a running PROMETHEUS API reachable from your phone, for example `https://research-api.example.com`.
4. Save. The app checks `/health` and `/ready`.
5. Submit a research question. The app creates or resumes a persistent session and sends requests to `POST /api/v1/research`.

Do not use `localhost` or the Android emulator's `10.0.2.2` on a physical phone. Use the server's LAN address on a trusted local network or, preferably, an HTTPS deployment. Do not expose a development server directly to the public internet.

## Backend requirements

Run the API in `prometheus_engine/` with a reachable OpenAI-compatible chat-completions provider configured server-side:

- `PROMETHEUS_MODEL_ENDPOINT`
- `PROMETHEUS_MODEL`
- Optional `PROMETHEUS_API_KEY`
- Optional `PROMETHEUS_DB`

Provider secrets belong on the backend, never in the APK. The app does not bundle a model or provide a cloud backend. A backend and model provider must be deployed/configured before research answers can be returned.

## Scope and limitations

The client currently supports text research questions, persistent session IDs, message history restoration, backend health/readiness checks and visible request errors. It is a first installable client build, not the complete AGI-XAT 2.0 feature set: no in-app model hosting, source-search connector UI, streaming responses, file uploads, CSG explorer, experiment dashboard, or background job controls yet.

The debug APK is signed with the standard debug key for testing. It is not a Play Store production release. Production distribution requires a protected release signing key, HTTPS-only backend configuration, device testing and a security review.

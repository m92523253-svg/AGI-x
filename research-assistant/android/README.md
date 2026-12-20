# Android client

Native Kotlin + Jetpack Compose application. It connects to the independent FastAPI backend; it contains no Base44 URL, SDK or login flow.

## Local development
1. Start the backend (see ../backend/README.md).
2. For Android Emulator, backend URL defaults to `http://10.0.2.2:8000`.
3. Open this directory in Android Studio and build the `app` debug variant.
4. On a physical phone, set Backend URL to a reachable LAN address for local testing, or to an HTTPS deployment URL for production.
5. Configure the AI provider on the backend host; the Android app never stores provider API keys.

The debug manifest permits cleartext HTTP for local development only. The release manifest rejects cleartext traffic. Production backend deployments must use HTTPS.

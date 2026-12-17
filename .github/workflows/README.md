# GitHub Actions workflows — Android APK build

This branch uses the following automation:

- `docs-quality.yml`
- `run-experiment-002.yml`
- `xat-android-apk.yml`

Use the Actions run, APK metadata, signing-mode file, and checksum sidecar together when validating a build. A successful compile/package/signature check is not physical-device installation or launch acceptance. Keep debug and release signing states explicit and never treat an ephemeral debug APK as a production release.
# GitHub Actions workflows — XAT autonomous control bridge

This branch uses the following automation:

- `docs-quality.yml`
- `run-experiment-002.yml`
- `xat-android-apk.yml`

The bridge's deterministic protocol tests, APK compilation/signing, and end-to-end Android share/approval/persistence tests are distinct acceptance layers. Do not infer physical-device success from a build-only workflow. Shared text is untrusted input and must remain reviewable; it must not be executed automatically or treated as authorization for external actions.
# GitHub Actions workflows — browser crash hardening

This branch uses the following automated checks:

- `docs-quality.yml`
- `run-experiment-002.yml`
- `xat-android-apk.yml`
- `xat-browser-source-audit.yml`

Compilation, source audits, instrumentation, and physical-device acceptance are separate evidence classes. A green build does not establish successful installation or long-duration browser recovery on a physical device. Preserve test logs and APK checksums; do not suppress failed recovery cases.
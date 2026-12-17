# GitHub Actions workflows — xat/browser-conversational-platform

This directory contains the automated checks and build workflows used by this XAT branch.

- `docs-quality.yml`
- `run-experiment-002.yml`
- `xat-android-apk.yml`
- `xat-browser-source-audit.yml`

## Interpretation

- Documentation/static checks, source audits, Android compilation, APK packaging, and instrumentation are separate validation layers.
- A successful CI build does not prove successful installation, launch, or long-running operation on a physical Android device.
- Live external services and model-backed behavior must be reported separately from deterministic tests.
- Preserve build artifacts, checksums, and run links. Do not replace failed test evidence with a successful compilation result.
- This README documents the workflows only; it does not dispatch or modify any workflow.

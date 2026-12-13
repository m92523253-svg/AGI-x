# XAT Android APK build

This branch contains the reproducible GitHub Actions build definition for XAT 0.2.

## Source archive required

The build expects the reviewed source archive at:

`mobile/XAT-0.2-Android-Source.zip`

The archive must contain the `XAT-Android/` project root and the bundled AGI-XAT vault assets. The workflow unpacks it, runs the three offline validation scripts, builds the Android debug APK with JDK 21 / Android API 35 / Gradle 8.9, checks the package ID and APK signature, and uploads the APK plus SHA-256 and package metadata as a 30-day workflow artifact.

## Why the APK is not yet available

The source ZIP currently exists in the ChatGPT working session, but the connected GitHub write interface supports UTF-8 source files and does not expose a binary-file upload operation. The archive must be added once to this branch through GitHub's web interface. This is a source-transfer limitation, not an Android build failure.

After adding `mobile/XAT-0.2-Android-Source.zip`, the workflow starts automatically. Open **Actions → XAT Android APK** and inspect the run. Download the `XAT-0.2.0-Android-debug-APK` artifact only after the workflow passes.

## Security and scope

- This is a debug-signed, installable APK; it is not a Play Store release.
- No production signing key is stored in the repository or workflow.
- The app is intended to remain local-first and has no network permission.
- The source branch is public; anything uploaded here is publicly readable.

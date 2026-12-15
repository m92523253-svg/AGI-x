# XAT Android APK build

This branch contains the reproducible GitHub Actions build definition for XAT 0.2 and the reviewed Android source archive.

## Build trigger

A push changing anything under `mobile/` on branch `xat/android-apk-build` automatically starts the APK workflow. This deliberately avoids requiring the GitHub Actions **Run workflow** button, which was not exposed in the mobile UI.

The build expects the reviewed source archive at:

`mobile/XAT-0.2-Android-Source(1).zip`

The workflow uses a quoted shell variable for the archive path (the filename contains parentheses), unpacks it, and runs the three offline validation scripts, builds the Android debug APK with JDK 21 / Android API 35 / Gradle 8.9, checks the package ID and APK signature, and uploads the APK plus SHA-256 and package metadata as a 30-day workflow artifact.

## Download

Open **Actions → XAT Android APK**, select the newest run, and download the `XAT-0.2.0-Android-debug-APK` artifact only after the workflow passes.

## Security and scope

- This is a debug-signed, installable APK; it is not a Play Store release.
- No production signing key is stored in the repository or workflow.
- The app is intended to remain local-first and has no network permission.
- The source branch is public; anything uploaded here is publicly readable.


### Android JVM target configuration

The CI build applies `mobile/configure_android_jvm_target.py` after unpacking the reviewed source archive. It aligns Kotlin bytecode with the Android Java 1.8 target (`JVM_1_8`) before compilation. The original source archive remains unchanged; the compatibility override is reproducible and applied only to the extracted CI build tree.


The CI compatibility script now applies a guarded, exact source correction from `singleLine = true` to Android's `setSingleLine(true)` API after extraction. It refuses ambiguous or unexpected source states and verifies the result before Gradle compilation. The reviewed source ZIP remains byte-for-byte unchanged.

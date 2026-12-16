# XAT 0.2.0 — Validation report

Date: 2026-12-13

## Completed and verified in this environment

- Native Android Kotlin application source written for `com.xat.mobile`.
- SQLite data model for memories, research notes, evidence documents, benchmark runs, task attempts and source archive provenance.
- First-launch seed import from the bundled AGI-XAT vault index.
- Original AGI-XAT ZIP evidence retained in a separate bundled archive package.
- Offline keyword search over notes, memories, runs and attempts.
- Benchmark run inspection with task ID, domain, score, status, seed, evaluator, model output, failure detail and raw JSON.
- Local JSON backup/restore with SHA-256 verification.
- Import of individual AGI-XAT ZIP evidence archives with file-size, per-entry-size and entry-count bounds.
- Re-import conflict policy ignores already-indexed run and attempt IDs so historical baseline rows are not silently replaced.
- Offline research notes and persistent memory stored in the private app SQLite database.
- Four initial AGI-XAT project-memory guardrails seeded locally.
- No Android network permission, analytics, telemetry, cloud sync, API key or hosted build service.

## Imported evidence integrity checks

- 10 source ZIP archives; each bundled ZIP's byte size, entry count and SHA-256 were checked against the import manifest.
- 30 unique run IDs and 210 task attempts indexed after deduplication by run ID.
- Frozen AGI-XAT 0.2.1 archive: 6 runs / 60 attempts; source ZIP SHA-256 `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`.
- Affected-domain retest #7: 24 attempts; source ZIP SHA-256 `36a559c585de3f6bcd42ded6d9451248f14d41b2600aad1604b943f7769aab32`.
- Affected-domain retest #8: 24 attempts; source ZIP SHA-256 `8dc665bba652567f8749dee95d967cb4582873ad919bd9fc1fffd73859726091`.
- All normalized task attempts retain task ID, domain and evaluator metadata.

## Tests executed

- `python tools/validate_vault.py` — PASS.
- `python tools/test_vault_database.py` — PASS. This exercises the equivalent SQLite schema/import/search/reopen behavior using host SQLite; it is not a physical Android-device test.
- `python tools/validate_project.py` — PASS.
- Kotlin compiler parser pass — no Kotlin syntax diagnostics. Full type-checking was not possible because Android framework and `org.json` Android classes are not installed in this environment.

## Not completed — explicit build limitation

An installable APK has **not** been produced or tested on the user's phone in this environment. This container has JDK 21 but no Android SDK (`android.jar`, `adb`, `sdkmanager`, or `ANDROID_HOME`), no installed Gradle, and outbound DNS resolution for `services.gradle.org` fails. Consequently `./gradlew assembleDebug` stopped before Gradle could start. No APK is claimed to exist.

A final APK build requires a local Android SDK Platform 35 + Build Tools 35 and Gradle 8.9 (JDK 17). Physical installation, launch, data persistence after force-stop/restart, import/export, and Android 14 UI checks remain to be performed on the phone.

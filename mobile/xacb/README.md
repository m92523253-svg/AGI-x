# XACB-001 — XAT Autonomous Control Bridge

**Status:** implementation candidate; Android build and device acceptance are pending.  
**Target:** XAT Android 0.3.0, derived from the reviewed XAT 0.2.0 source archive.  
**Base branch:** `xat/android-apk-build`.  
**Isolation:** all work is on `feature/xacb-001-stable-bridge`; the source archive and historical AGI-XAT 0.2.1 benchmark are not modified.

## What this milestone implements

XACB-001 is a local, user-mediated command bridge between ChatGPT conversations and the XAT Android research vault.

- XAT can prepare a structured task prompt and open the Android Sharesheet for the user to choose ChatGPT.
- Text shared from another app can be received by XAT. Received content is displayed for review and is never executed on receipt.
- The user can paste a JSON response and explicitly request processing.
- A strict `xacb.v1` envelope, UUID request ID, bounded input, command allowlist and argument limits are enforced.
- Read-only commands expose local status, memories, evidence and benchmark run metadata.
- Memory and research-note writes require an explicit Android confirmation dialog.
- Command request hashes, outcomes and results are stored in a separate append-only-style SQLite audit table with a unique request ID to reject replays.
- The Android app remains local-first. This overlay adds no INTERNET permission, API key, telemetry, analytics, shell execution or arbitrary code execution.

## Important integration boundary

This is **not** a direct GPT-6.3 model connection, ChatGPT API, background agent or private ChatGPT conversation reader. Android intents and the Sharesheet provide user-mediated handoff only. Whether the installed ChatGPT app accepts a particular share target or exposes a share-back action depends on that app's supported Android integration. Copy/paste remains the fallback.

The bridge cannot make ChatGPT run XAT commands in the background. It only processes a well-formed response after the user deliberately returns it to XAT and confirms any write.

## Protocol

Example read-only request:

```json
{
  "protocol": "xacb.v1",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "command": "system.status",
  "arguments": {}
}
```

Allowed commands:

| Command | Effect | Approval |
|---|---|---|
| `system.status` | Counts local records and reports local-only status | No |
| `memory.search` | Searches up to 10 local memory records | No |
| `evidence.search` | Searches up to 10 imported evidence records | No |
| `benchmark.list` | Lists up to 20 benchmark runs | No |
| `memory.add` | Adds one unverified local memory record | Yes |
| `research.note.add` | Adds one local research note | Yes |

All saved model-proposed content is marked `verified=false` and tagged with source `xacb-user-approved`. XACB does not alter benchmark runs, task attempts, evaluator data or baseline files.

## Build and verification

GitHub Actions workflow: `.github/workflows/xacb-android.yml`.

The workflow:
1. Checks out this isolated branch.
2. Unpacks the reviewed Android source archive without modifying the archive.
3. Applies the guarded source overlay.
4. Runs XACB structural/security checks and all three existing XAT vault validation scripts.
5. Compiles the Android debug APK with JDK 21, Gradle 8.9 and Android API 35.
6. Verifies package ID, version, APK signature and SHA-256.
7. Uploads the APK and build metadata as a 30-day workflow artifact.

A green build proves compilation and the automated checks only. Physical installation, Android Sharesheet behavior, persistence after process death, duplicate-request handling and user-approval behavior still require device acceptance.

## Security model and limits

- Incoming share text is untrusted data.
- Intent filters are not authentication. The exported activity accepts text but applies protocol validation and a command allowlist.
- Writes are approval-gated; reads are limited to fixed SQL statements with bound query parameters.
- Input is capped at 16,000 characters; search queries at 200; titles at 120; bodies at 4,000; tags at 200.
- Request IDs are unique in the audit table to prevent a processed request from being applied again.
- Audit records include a SHA-256 of the original request. They are append-only by application behavior, not tamper-proof against a rooted device or a modified APK.
- No arbitrary shell, dynamic code loading, network calls, cross-app private data access or permission escalation is implemented.
- This debug APK is not a production-signed release.

## Next acceptance work

1. Obtain a successful GitHub Actions APK build.
2. Install on a physical Android 8.0+ device.
3. Verify app launch and existing vault counts are unchanged.
4. Exercise each read-only command and verify exact result bounds.
5. Verify write approval, rejection and persistence after force-stop/restart.
6. Verify duplicate request IDs are rejected without duplicate writes.
7. Verify shared text is displayed but not executed automatically.
8. Verify no network permission is present in the built APK.
9. Package source, APK hash, workflow logs and device acceptance report.

No milestone is called complete until its evidence is available.

# XACB-001 — XAT Autonomous Control Bridge

**Status:** implementation candidate; emulator end-to-end acceptance is being added and must pass before release.  
**Target:** XAT Android 0.3.0 with the existing public-research upgrade retained.  
**Base branch:** `xat/research-web-access`.  
**Development branch:** `feature/xacb-001-stable-bridge-0.3`.  
**Preservation:** the reviewed XAT 0.2.0 source archive and frozen AGI-XAT 0.2.1 benchmark remain unchanged. The reproducible overlays produce the XAT 0.3.0 working tree.

## What this milestone implements

XACB-001 is a local, user-mediated command bridge between ChatGPT conversations and the XAT Android research vault.

- XAT prepares a structured task prompt and opens the Android Sharesheet so the user can choose ChatGPT.
- Text shared from another app can be received by XAT. Received content is displayed for review and is never executed on receipt.
- The user can paste a JSON response and explicitly request processing. Shared text is routed through MainActivity first so the existing database schema and research vault are initialized before bridge commands run.
- XAT can copy or share the structured execution result back to ChatGPT through the Android Sharesheet.
- A strict `xacb.v1` envelope, UUID request ID, bounded input, command allowlist and argument limits are enforced.
- Read-only commands expose local status, memories, evidence and benchmark run metadata.
- Memory and research-note writes require an explicit Android confirmation dialog.
- Command request hashes, outcomes and results are stored in a separate SQLite audit table with a unique request ID to reject replays.
- Command effects and audit insertion are performed in a SQLite transaction.
- XACB itself makes no network requests and adds no Android permission, API key, telemetry, analytics, shell execution or arbitrary code execution.

## Inherited XAT 0.3.0 public research capability

This branch retains the public-research feature from `xat/research-web-access`: user-initiated DuckDuckGo public-web retrieval and OpenAlex paper discovery, with source URLs, retrieval timestamps and local source saving. That existing feature declares the single `android.permission.INTERNET` permission. XACB does not use that permission or send network requests.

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
| --- | --- | --- |
| `system.status` | Counts local records and reports local storage status | No |
| `memory.search` | Searches up to 10 local memory records | No |
| `evidence.search` | Searches up to 10 imported evidence records | No |
| `benchmark.list` | Lists up to 20 benchmark runs | No |
| `memory.add` | Adds one unverified local memory record | Yes |
| `research.note.add` | Adds one local research note | Yes |

All saved model-proposed content is marked `verified=false` and tagged with source `xacb-user-approved`. XACB does not alter benchmark runs, task attempts, evaluator data or baseline files.

## Build and verification

GitHub Actions workflow: `.github/workflows/xat-android-apk.yml`.

The branch workflow:

1. Unpacks the reviewed Android source archive without modifying it.
2. Applies the existing guarded XAT 0.3.0 public-research overlay.
3. Applies the XACB overlay to the extracted working tree.
4. Runs XACB structural/security checks and all three existing XAT vault validation scripts.
5. Compiles the Android debug APK with JDK 21, Gradle 8.9 and Android API 35.
6. Verifies package ID, version, APK signature and SHA-256.
7. Runs UIAutomator acceptance tests for incoming share routing, approval, rejection, duplicate replay and Android Sharesheet response handoff.
8. Force-stops and relaunches XAT, then verifies the approved record and audit outcomes survive process restart.
9. Uploads the APK, extracted source and build metadata as workflow artifacts only after the runtime gates pass.

The emulator suite is designed to exercise the complete app-level flow, including process restart. The Android Sharesheet test verifies that XAT launches the system chooser with the expected return-handoff title; it cannot prove that the separately installed ChatGPT app accepts the share on every Android build. A physical-device check is still required before claiming device-wide compatibility.

## Security model and limits

- Incoming share text is untrusted data.
- Intent filters are not authentication. The exported MainActivity is the only share receiver; it initializes/seeds the existing vault and forwards untrusted text to the non-exported XacbActivity. The bridge screen then applies protocol validation and a command allowlist.
- Writes are approval-gated; reads are limited to fixed SQL statements with bound query parameters.
- Input is capped at 16,000 characters; search queries at 200; titles at 120; bodies at 4,000; tags at 200.
- Request IDs are unique in the audit table to prevent a processed request from being applied again.
- Audit records include a SHA-256 of the original request. They are append-only by application behavior, not tamper-proof against a rooted device or a modified APK.
- No arbitrary shell, dynamic code loading, XACB network calls, cross-app private data access or permission escalation is implemented.
- The inherited public-research screen uses the Internet permission only for user-initiated public search.
- This debug APK is not a production-signed release.

## Acceptance evidence

The CI suite now tests incoming shared text without automatic execution, a read-only command, approved and rejected writes, duplicate request replay, Android Sharesheet response handoff, and persistence across a force-stop/relaunch boundary. The APK is uploaded only after both emulator test invocations succeed.

Physical-device acceptance remains a separate compatibility check. The emulator cannot prove ChatGPT-specific share-target behavior on every vendor ROM.

No milestone is called complete until its evidence is available.

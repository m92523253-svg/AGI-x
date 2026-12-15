# AGI-X Stage 8.14.4.7 — Validation Report

**Baseline:** Stage 8.14.4.6 (`AGI-X-Stage8.14.4.6-Under-25MB.zip`)  
**Release:** Stage 8.14.4.7, package version 2.5.6  
**Classification:** locally validated source and loopback integration candidate; real two-host acceptance remains pending.

## Implemented

- Independently provisioned Ed25519 node identities and per-node TLS CAs.
- Signed peer cards, mTLS-protected peer-card retrieval endpoint, and out-of-band SHA-256 fingerprint pinning.
- Peer-specific CA trust and mutual TLS.
- Persistent SQLite document outbox with idempotency, atomic delivery leases, retry/backoff, dead-letter handling, grant replacement, and explicit replay.
- `agix-peer` operator CLI and locally signed evidence manifest.
- Remote authority remains document-only; no remote task execution or arbitrary tool invocation.

## Validation results

- Full suite run from the extracted release archive: **262 passed, 20 warnings**.
- Python `compileall`: **PASS**.
- Wheel build: **PASS**, `agi_x-2.5.6-py3-none-any.whl`.
- Archive CRC/integrity: **PASS**, 322 files.
- Embedded SHA-256 manifest: **PASS**, 321 entries verified against the archive.
- Git patch: **PASS** — `git apply --check` succeeded against a fresh Stage 8.14.4.6 extraction; after applying, the resulting manifest matched the Stage 8.14.4.7 source tree.

The 20 test warnings are 18 multiprocessing `fork()` deprecations and 2 Uvicorn/websockets deprecations. They did not cause failures.

## Evidence boundary

The new integration test provisions two distinct identities and two distinct TLS CAs and exercises mTLS document exchange after a simulated network partition and retry. Both services run on one machine in the test harness. This is loopback interoperability evidence, not proof of separately administered hosts.

Not yet completed:

- deployment to two separately administered hosts;
- real cross-host partition/restart recovery;
- external trusted timestamping;
- independent third-party attestation;
- production security audit.

The package must not be described as a verified two-host deployment or as evidence that AGI has been achieved.

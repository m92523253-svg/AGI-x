# Stage 8.14.4.7 — Implementation and Validation Report

**Package:** AGI-X 2.5.6  
**Baseline:** Stage 8.14.4.6 source archive, package 2.5.5  
**Result:** local implementation candidate; external deployment gate remains open.

## Source provenance and baseline handling

The supplied `AGI-X-Stage8.14.4.6-Under-25MB.zip` was fully read and extracted successfully. The separately supplied README-enhanced copy had CRC failures in two nested historical release ZIP entries; it was not used as the source baseline. The original Under-25MB archive was preserved unchanged.

The intact source archive already contained preliminary Stage 8.14.4.7 files (`independent.py`, `peer_cli.py`, and `test_stage81447_independent_hosts.py`) that were not included in its Stage 8.14.4.6 SHA-256 manifest. This work inspected and integrated those existing files rather than creating a parallel second implementation. The new release manifest includes them.

## Implemented and hardened

- Independent per-node Ed25519 identities and separate self-issued TLS CAs.
- Signed peer cards carrying the identity public key, fingerprint, endpoint, and public TLS CA material.
- Fail-closed peer import requiring independently confirmed fingerprint; key changes are not silently accepted.
- Signed peer-card discovery endpoint on the mTLS node service.
- Persistent document-only SQLite outbox with idempotency keys.
- Atomic delivery claims with expiring leases; interrupted `sending` rows become retryable after lease expiry.
- Bounded exponential retry, dead-letter state, grant refresh, and explicit replay with persistent replay counter.
- Operator CLI registered as `agix-peer`.
- Existing remote protocol remains document-only and rejects remote task execution/tool routes.

## Tests and checks

- Full test suite: **262 passed, 20 warnings**.
- AGIR modules and scripts compile: PASS.
- Wheel build (`agi_x-2.5.6-py3-none-any.whl`): PASS using installed build tools without network/build isolation.
- Wheel metadata contains the `agix-peer` console entry point and the wheel includes `agix/agir/peer_cli.py`: PASS.
- Stage 8.14.4.7 independent-host module: 9 tests passed.
- Existing Stage 8.14.4.6 remote interoperability and node provisioning tests: PASS.
- Independent-CA loopback mTLS exchange with simulated partition and later successful delivery: PASS.
- Signed peer-card validation, explicit fingerprint pinning, outbox idempotency, lease recovery, retry/dead-letter/replay and discovery route: PASS.

Warnings: 18 multiprocessing `fork()` deprecation warnings and 2 Uvicorn/websockets deprecation warnings in local network tests.

## Evidence boundaries

The independent-CA test provisions two distinct node identities and PKIs but runs both nodes on one machine under one test process/operator. It establishes local loopback interoperability only. It does not establish independent administration, separate-host connectivity, production deployment, or externally witnessed recovery.

Not executed or not implemented:

- Two separately administered remote hosts: NOT RUN.
- Real cross-host network partition and restart recovery: NOT RUN.
- External trusted timestamping: NOT IMPLEMENTED.
- Independent third-party attestation: NOT IMPLEMENTED.

Stage 8.14.4.7 must remain `NOT_YET_VERIFIED` for the external deployment acceptance gate until those operations are performed and their evidence independently reviewed.

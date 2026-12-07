# AGI-X Stage 8.14.4.7 — Independent Host Deployment, Peer Discovery and Remote Recovery

**Package version:** 2.5.6  
**Baseline:** Stage 8.14.4.6 (package 2.5.5)  
**Release classification:** local implementation and integration-test candidate; external deployment not verified.

## Delivered in this source candidate

- Independent node provisioning in `agix.agir.independent`: each node creates and retains its own Ed25519 identity, self-issued TLS CA, TLS leaf key/certificate, local trust database and durable outbox.
- Signed 90-day peer cards carry the peer identity key, identity fingerprint, endpoint and TLS CA certificate. Import validates the card and requires an explicit out-of-band fingerprint match before installing trust.
- The mTLS node service exposes the signed peer card at `/agir/discovery/peer-card` when provisioned peer-card metadata exists.
- `agix-peer` operator CLI supports provisioning, peer trust, capability grants, document enqueue, delivery, grant replacement, dead-letter replay and locally signed evidence manifests.
- Durable outbox improvements: idempotency keys, SQLite schema migration for existing outboxes, atomic delivery leases, recovery of expired leases after interruption, capped exponential retry, dead-letter state, replacement of expired grants and audited explicit replay counter.
- Remote API remains document-only. It does not execute tasks or invoke remote tools.

## Validation performed

- Python compilation: AGIR modules and scripts passed.
- Full test suite: **262 passed, 20 warnings**.
- Wheel build: passed; built `agi_x-2.5.6-py3-none-any.whl` and verified the `agix-peer` console entry point.
- Stage 8.14.4.7 independent-host tests: **10 passed** (including a loopback mTLS exchange using separate node CAs, simulated partition, durable retry, explicit peer pinning and lease recovery).
- Existing AGIR interoperability and Stage 8.14.4.6 node-provisioning regression tests: passed as part of the full suite.
- The 20 warnings are 18 multiprocessing `fork()` deprecation warnings and 2 Uvicorn/websockets deprecation warnings in existing local network tests.

## Evidence classification

The loopback mTLS test uses independent node identities and independent CA material, but both nodes run on one machine under one test operator. This is **local interoperability evidence only**. It is not evidence of separate-host operation or independent administration.

## Not delivered / outstanding acceptance gates

- Actual two-host deployment on separately administered machines.
- Real cross-host network partition and restart recovery witnessed across those hosts.
- External trusted timestamping.
- Independent third-party attestation.
- Production security audit or production cloud deployment.

Do not mark Stage 8.14.4.7 as deployment-verified until the outstanding gates have been executed and their evidence independently reviewed.

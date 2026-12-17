# AGI-X — Stage 8.14.4.7

**Package version:** 2.5.6  
**Current milestone:** Independent Host Deployment, Peer Discovery and Remote Recovery  
**Project classification:** Experimental autonomous general-intelligence research platform  
**Scientific status:** Research platform; not a claim of proven AGI.

AGI-X aims to demonstrate capabilities through measurable, reproducible results rather than architectural claims. Its evidence policy distinguishes simulated, numerical, symbolic, formal, experimentally reproduced, and independently attested results.

## Start here

1. [`docs/stage_8_14_4_7/README.md`](docs/stage_8_14_4_7/README.md) — Stage 8.14.4.7 independent-node operations, peer trust, mTLS, durable delivery and recovery.
2. [`RELEASE_NOTES_STAGE_8_14_4_7.md`](RELEASE_NOTES_STAGE_8_14_4_7.md) — implementation changes, validation results and limitations.
3. [`docs/STAGE_8_14_4_AUTHENTICATED_AGIR_REMOTE_INTEROPERABILITY.md`](docs/STAGE_8_14_4_AUTHENTICATED_AGIR_REMOTE_INTEROPERABILITY.md) — AGIR document-only protocol and security model.
4. [`docs/SECURITY.md`](docs/SECURITY.md) — broader platform security boundaries.
5. [`README_MASTER.md`](README_MASTER.md) — historical continuity reference.

## Stage 8.14.4.7 capabilities

- Each operator provisions one node independently with its own Ed25519 identity and TLS CA.
- Signed, expiring peer cards can be retrieved from the node discovery endpoint at `/agir/discovery/peer-card` (protected by the node deployment’s mTLS boundary).
- Peer import requires explicit out-of-band SHA-256 fingerprint confirmation.
- Peer CA certificates are imported separately; private keys are never exchanged.
- The persistent SQLite outbox supports idempotency, atomic delivery leases, bounded exponential retry, dead-letter handling, grant renewal and explicit replay.
- Remote operations remain limited to signed AGIR document exchange. Remote task execution and arbitrary tool invocation are not exposed.
- Node-signed local evidence manifests are supported, but they are not external timestamping or independent third-party attestation.

## Install and operate

Install from the source directory:

```bash
python -m pip install -e '.[dev]'
```

Provision a separate node on each independently administered host:

```bash
agix-peer provision --node-id research-node-a \
  --data-dir /var/lib/agir/node-a \
  --advertise-url https://node-a.example.org
```

Exchange signed peer cards over an authenticated channel and independently compare identity fingerprints. Then run `agix-peer trust-peer` on both hosts. See `docs/stage_8_14_4_7/README.md` for the mTLS startup, capability-grant, enqueue, delivery, grant-renewal and replay commands.

## Validation recorded for this package

- Full automated suite: **262 passed, 20 warnings**.
- Python compilation of AGIR modules and scripts: passed.
- Python wheel build: passed; `agix-peer` entry point is included.
- Independent CA loopback mTLS exchange with simulated partition and successful retry: passed.
- ZIP CRC and per-file SHA-256 manifest: checked for the packaged archive.

The independent CA pilot uses two separately provisioned node identities and PKIs but runs both services on one machine. It is local loopback interoperability evidence, not a real two-host deployment.

## Explicit limitations

- Actual deployment on two independently administered hosts: **not run**.
- Real cross-host network partition/recovery: **not run**.
- External trusted timestamp provider: **not implemented**.
- Independent third-party attestation: **not implemented**.
- No claim of achieved AGI is made.

Stage 8.14.4.6 remains the historical local-pair baseline. This release adds independent-node implementation and local integration tests without changing the historical 8.14.4.6 archive.


---

## AGI-XAT — Task 003: AGI-X Awakening Test

AGI-XAT is the experimental, evidence-led evaluation and research programme for measuring bounded AGI-X capabilities. It is **not** an AGI certification or a claim that artificial general intelligence has been achieved.

Start with the [AGI-XAT repository hub](docs/AGI-XAT/README.md), which indexes the research code, Android/XAT product tracks, benchmark protocols, test suites, research branches, current evidence, and retained GitHub Actions artifacts.

- [Current research status (2026-12-17)](docs/AGI-XAT/RESEARCH_STATUS_2026-12-17.md)
- [Repository and branch inventory](docs/AGI-XAT/REPOSITORY_INVENTORY.md)
- [Experiment and build artifact index](docs/AGI-XAT/ACTIONS_ARTIFACT_INDEX.md)
- [Task 003 research documentation](docs/task_003_agix_xat/README.md)

The frozen AGI-XAT 0.2.1 baseline remains a separate protected reference. Research work remains on its dedicated branch and draft pull request; it is not merged into `main`.

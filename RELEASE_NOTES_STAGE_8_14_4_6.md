# AGI-X Stage 8.14.4.6 — Self-Contained AGIR Node Provisioning and Deployment

Package version: **2.5.5**

## Delivered

- Distinct persistent Ed25519 node identities and 0600 private-key files.
- Local development CA and TLS server/client certificates with SAN, EKU, SKI, AKI and CA key-usage extensions.
- Reciprocal peer fingerprint pinning and signed least-privilege `agir:read` / `agir:write` grants.
- Separate node SQLite databases for trust, replay protection and documents.
- `agix-node` mTLS service entrypoint.
- One-command local pair provisioner and live TCP/TLS document-exchange pilot.
- Fault injection for missing client certificate, modified envelope signature and replay.
- Two-key signed evidence manifest, Dockerfile, Compose template and two-host operator guidance.


## Validation

- Focused: 15 passed.
- Full suite: 252 passed, 20 warnings (18 existing multiprocessing fork warnings; 2 Uvicorn/websockets deprecations).
- Local mTLS network pilot: PASS_LOCAL_ONLY.


## Explicit non-claims

This release does not establish independent administration, independent cloud hosts, external timestamping, external attestation, production CA issuance, or remote execution. The local provisioning tool creates both node identities under one root for reproducible development validation. Production deployment requires separate operators to generate and retain their own private keys and independently pin peer fingerprints.

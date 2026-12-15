# AGI-X Stage 8.14.4.7 — Local Two-Node Acceptance Report

**Run date:** 2026-12-05  
**Baseline:** Stage 8.14.4.6 archive with the Stage 8.14.4.7 final patch applied  
**Environment:** One machine; two separately provisioned AGIR node data directories and independent certificate authorities  
**Overall result:** LOCAL LOOPBACK ACCEPTANCE PASSED; EXTERNAL TWO-HOST ACCEPTANCE NOT RUN

## Executed validation

| Check | Result | Evidence / boundary |
| --- | --- | --- |
| Independent node provisioning | PASS | Distinct Ed25519 identities, independent TLS CAs and private-key file permissions asserted |
| Signed peer-card verification | PASS | Tampered endpoint rejected; fingerprint mismatch rejected; explicit fingerprint pin required |
| Mutual TLS document exchange | PASS | Two independent node PKIs; live loopback HTTPS listener; client certificate authentication; document digest verified at receiver |
| Simulated network partition and recovery | PASS | Initial delivery attempted with receiver unavailable; outbox persisted pending item; listener then started and retry delivered document |
| Outbox restart persistence | PASS | SQLite outbox reopened and pending state / retry metadata retained |
| Delivery lease recovery | PASS | Expired sending lease becomes claimable again in deterministic test |
| Duplicate logical enqueue | PASS | Repeated enqueue returns same item; conflicting content under same idempotency key rejected |
| Dead-letter replay audit | PASS | Explicit replay counter persists; duplicate replay rejected |
| Signed evidence manifest | PASS | Local node signature and manifest digest verified; this is not independent attestation |
| Full regression suite | PASS | `PYTHONPATH=src python -m pytest -q`: 262 passed, 20 warnings, 0 failures |
| Stage 8.14.4.7 focused suite | PASS | `PYTHONPATH=src python -m pytest -q tests/test_stage81447_independent_hosts.py`: 10 passed, 2 warnings, 0 failures |

## Acceptance boundary

This run validates two independent AGIR node configurations and a real TCP/mTLS exchange over loopback on one machine. The simulated partition is created by attempting delivery before the receiver is listening; retry is then performed after the receiver starts.

The tests do **not** establish behavior across separately administered computers, real network infrastructure, NAT/firewall boundaries, DNS, production certificates, or external operators. The test suite exercises SQLite restart persistence and delivery-lease expiry, but this report does not claim a witnessed operating-system process-kill/reboot drill. Those remain future acceptance checks.

## Final status

- **Local two-node loopback acceptance:** PASS.
- **Cross-computer / external two-host acceptance:** NOT RUN — no second computer available.
- **External timestamping / third-party attestation:** NOT IMPLEMENTED.
- **Remote task execution or remote tool control:** Not part of this stage; only signed AGIR document exchange is exposed.

Stage 8.14.4.7 may be described as locally loopback-tested, but must not be described as externally deployment-verified.

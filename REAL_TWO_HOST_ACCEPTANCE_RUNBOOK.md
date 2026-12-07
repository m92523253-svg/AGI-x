# Stage 8.14.4.7 — Real Two-Host Acceptance Pilot Runbook

**Purpose:** execute the deployment gate on two separately administered computers.  
**Status before this run:** NOT RUN. A successful same-machine loopback test does not satisfy this runbook.

## Acceptance boundary

This pilot validates authenticated, document-only AGIR exchange between two independently provisioned hosts. It does **not** validate remote task execution, remote tool invocation, autonomous control of another host, production security certification, or AGI.

## Preconditions

- Two Linux hosts administered independently, called Host A and Host B.
- A stable DNS name for each host. The name must resolve from the other host.
- TCP port `8761` reachable in both directions, or another consistently configured port.
- Python version supported by this package and the package dependencies installed on both hosts.
- An authenticated out-of-band channel for exchanging peer cards, fingerprints, and capability-grant files.
- Host clocks synchronized (for certificate and grant validity checks).

Do not copy `identity.pem`, `tls.key`, or `tls-ca.key` between hosts. Do not send these private keys in the evidence bundle.

## 1. Install and provision independently

Install the same AGI-X 2.5.6 wheel or source release on both hosts. Use a different node ID and data directory on each host.

Host A:

```bash
agix-peer provision \
  --node-id research-node-a \
  --data-dir /var/lib/agir/research-node-a \
  --advertise-url https://node-a.example.org:8761
```

Host B:

```bash
agix-peer provision \
  --node-id research-node-b \
  --data-dir /var/lib/agir/research-node-b \
  --advertise-url https://node-b.example.org:8761
```

Replace the example DNS names with the actual names. The advertised hostname must match the TLS certificate SAN generated during provisioning. Provisioning must be run once per empty data directory. Record each node's `identity_fingerprint_sha256` from the command output.

## 2. Exchange and pin peer identities

Transfer only each host's `peer-card.json` to the other host through the authenticated out-of-band channel. Separately compare the 64-character identity fingerprints over that channel.

On Host A:

```bash
agix-peer trust-peer \
  --data-dir /var/lib/agir/research-node-a \
  --peer-card /secure-transfer/research-node-b-peer-card.json \
  --expected-fingerprint <HOST_B_CONFIRMED_IDENTITY_FINGERPRINT>
```

On Host B:

```bash
agix-peer trust-peer \
  --data-dir /var/lib/agir/research-node-b \
  --peer-card /secure-transfer/research-node-a-peer-card.json \
  --expected-fingerprint <HOST_A_CONFIRMED_IDENTITY_FINGERPRINT>
```

Both commands must succeed. A mismatch must fail closed. Record the fingerprints and the independent channel used for comparison; do not publish secrets or private keys.

## 3. Start both mutually authenticated node services

Allow inbound TCP `8761` only from the peer host (or through an appropriately restricted network boundary). Start on Host A:

```bash
agix-node \
  --node-id research-node-a \
  --data-dir /var/lib/agir/research-node-a \
  --host 0.0.0.0 --port 8761 \
  --ca /var/lib/agir/research-node-a/trusted-peers/ca-bundle.pem \
  --tls-cert /var/lib/agir/research-node-a/tls.crt \
  --tls-key /var/lib/agir/research-node-a/tls.key
```

Start on Host B with its own paths and node ID:

```bash
agix-node \
  --node-id research-node-b \
  --data-dir /var/lib/agir/research-node-b \
  --host 0.0.0.0 --port 8761 \
  --ca /var/lib/agir/research-node-b/trusted-peers/ca-bundle.pem \
  --tls-cert /var/lib/agir/research-node-b/tls.crt \
  --tls-key /var/lib/agir/research-node-b/tls.key
```

Keep both processes running. From each host, verify the peer's health endpoint using a TLS client certificate and the peer CA. An unauthenticated request must not be treated as an acceptance pass. The service exposes `/health` and the document-only routes under `/agir/remote`.

## 4. Issue reciprocal least-privilege grants

The receiving node issues the grant that authorizes the sending node.

On Host B, issue a grant for Host A and securely transfer the output file to Host A:

```bash
agix-peer issue-grant \
  --data-dir /var/lib/agir/research-node-b \
  --subject-node-id research-node-a \
  --output /secure-transfer/grant-b-to-a.json
```

On Host A, issue a grant for Host B and securely transfer it to Host B:

```bash
agix-peer issue-grant \
  --data-dir /var/lib/agir/research-node-a \
  --subject-node-id research-node-b \
  --output /secure-transfer/grant-a-to-b.json
```

## 5. Create and exchange test documents

On each host, create a unique test frame using the installed package:

```bash
python - <<'PY'
from pathlib import Path
from agix.agir.schema import AGIRFrame

frame = AGIRFrame(
    task_id="stage-8-14-4-7-host-a-to-b",
    task_status="COMPLETED",
    objective="Acceptance test: Host A to Host B document-only transfer",
)
Path("frame-a-to-b.json").write_text(frame.model_dump_json(indent=2) + "\n")
PY
```

On Host B, create a second frame with task ID `stage-8-14-4-7-host-b-to-a` and objective `Acceptance test: Host B to Host A document-only transfer`, saving it as `frame-b-to-a.json`.

On Host A, enqueue the A-to-B frame using the grant issued by B:

```bash
agix-peer enqueue \
  --data-dir /var/lib/agir/research-node-a \
  --peer-node-id research-node-b \
  --document frame-a-to-b.json \
  --grant /secure-transfer/grant-b-to-a.json
agix-peer deliver --data-dir /var/lib/agir/research-node-a
```

On Host B, enqueue the B-to-A frame using the grant issued by A:

```bash
agix-peer enqueue \
  --data-dir /var/lib/agir/research-node-b \
  --peer-node-id research-node-a \
  --document frame-b-to-a.json \
  --grant /secure-transfer/grant-a-to-b.json
agix-peer deliver --data-dir /var/lib/agir/research-node-b
```

Both delivery results must report `delivered`. Verify on each receiver that the exact expected frame is present in its AGIR document store. Record frame IDs and SHA-256 digests, not just CLI success text.

## 6. Restart durability test

On Host A, enqueue another uniquely identified document while Host B is temporarily unreachable. Confirm the sender reports a queued/pending result and the outbox contains the pending item. Restart Host A (or stop and restart its node/worker environment) without deleting `/var/lib/agir/research-node-a`.

After Host A restarts and Host B is reachable, run:

```bash
agix-peer deliver --data-dir /var/lib/agir/research-node-a
```

The previously queued document must be delivered once. Confirm the outbox status is `delivered` and the receiver stores the expected digest. Record the restart time, item ID, attempts, and final status.

## 7. Network partition and recovery test

With a fresh test document queued on Host A, temporarily block Host A's outbound TCP connection to Host B (or isolate the link using the operators' approved network controls). Run delivery once. It must fail safely and remain retryable; it must not be marked delivered.

Restore the network path. Wait until `next_attempt_at`, then run `agix-peer deliver` again. The item must become `delivered` and the receiver must store the expected document digest. Record the firewall/network change window and timestamps. Do not leave the test firewall rule in place.

## 8. Negative and duplicate-delivery checks

- Attempt to trust a peer card with an incorrect expected fingerprint: it must fail and must not create a trust record.
- Re-enqueue the exact same frame to the same peer: it must resolve to the same logical outbox item (idempotent enqueue).
- Reuse that idempotency key with different frame content: it must be rejected.
- Attempt delivery with an invalid, expired, or wrong-subject grant: it must not be accepted by the receiver.
- Confirm that no remote task-execution or tool-invocation endpoint is exposed by the pilot.

## 9. Evidence to retain

Create one evidence directory per host containing:

- Node ID, package version, OS/Python version, UTC timestamps, and command outputs.
- Public identity fingerprints and the peer fingerprints each side pinned.
- Peer-card SHA-256 hashes (peer cards contain public identity metadata; still exchange them securely).
- Delivery result JSON, frame IDs and frame digests, and receiver-side retrieval/verification output.
- Outbox status snapshots before and after restart/partition recovery.
- Redacted service logs showing mTLS startup and delivery outcomes.
- A record of the firewall/network partition and restoration window.
- SHA-256 manifest of the collected evidence files.

Never include `identity.pem`, `tls.key`, `tls-ca.key`, private grant-signing keys, credentials, or unredacted secrets.

## 10. Acceptance decision

Mark the external deployment gate `PASS` only if both directions deliver, restart durability passes, a real cross-host partition and recovery passes, negative trust/grant checks fail closed, and the evidence is reviewed by someone other than the operator who generated it.

Otherwise mark it `BLOCKED` or `FAIL` with the failed check and evidence. A same-machine loopback test remains local interoperability evidence and cannot be substituted for this two-host pilot.

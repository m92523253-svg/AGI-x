import hashlib
import json
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from agix.agir.independent import (
    OutboxStore, create_signed_evidence_manifest, deliver_pending,
    import_peer_card, provision_independent_node, verify_peer_card,
)
from agix.agir.node import create_node_app
from agix.agir.remote import AGIRRemoteError, AGIRRemoteProtocol, NodeIdentity, NodeTrustStore, create_mtls_client_context
from agix.agir.schema import AGIRFrame


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_independent_provisioning_creates_distinct_keys_and_private_ca(tmp_path):
    a = provision_independent_node(tmp_path / "a", "node-a", "https://localhost:18761")
    b = provision_independent_node(tmp_path / "b", "node-b", "https://localhost:18762")
    assert a["identity_fingerprint_sha256"] != b["identity_fingerprint_sha256"]
    assert (tmp_path / "a" / "tls-ca.pem").read_bytes() != (tmp_path / "b" / "tls-ca.pem").read_bytes()
    assert (tmp_path / "a" / "identity.pem").stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "a" / "tls.key").stat().st_mode & 0o777 == 0o600
    assert verify_peer_card(json.loads(Path(a["peer_card"]).read_text()))["node_id"] == "node-a"


def test_peer_card_signature_and_out_of_band_pin_fail_closed(tmp_path):
    a = provision_independent_node(tmp_path / "a", "node-a", "https://localhost:18761")
    b = provision_independent_node(tmp_path / "b", "node-b", "https://localhost:18762")
    card = json.loads(Path(b["peer_card"]).read_text())
    bad = dict(card); bad["endpoint"] = "https://attacker.invalid"
    with pytest.raises(AGIRRemoteError, match="verification failed"):
        verify_peer_card(bad)
    with pytest.raises(AGIRRemoteError, match="does not match"):
        import_peer_card(tmp_path / "a", b["peer_card"], expected_fingerprint="0" * 64)
    assert NodeTrustStore(tmp_path / "a" / "node.db").get("node-b") is None
    imported = import_peer_card(tmp_path / "a", b["peer_card"], expected_fingerprint=b["identity_fingerprint_sha256"])
    assert imported["fingerprint"] == b["identity_fingerprint_sha256"]
    assert (tmp_path / "a" / "trusted-peers" / "ca-bundle.pem").exists()


def test_outbox_survives_restart_and_uses_bounded_exponential_retry(tmp_path):
    db = tmp_path / "outbox.db"
    store = OutboxStore(db)
    frame = AGIRFrame(task_id="retry", task_status="COMPLETED", objective="durable delivery")
    grant = {"issuer_node_id": "node-b", "subject_node_id": "node-a", "signature": "signed-by-peer"}
    item = store.enqueue("node-b", frame, grant)
    store.mark_failed(item, "simulated network partition", base_delay=0.01, max_delay=0.04)
    restarted = OutboxStore(db)
    row = restarted.get(item)
    assert row["status"] == "pending" and row["attempts"] == 1
    assert row["last_error"] == "simulated network partition"
    assert restarted.due(now=row["next_attempt_at"] + 0.001)[0]["item_id"] == item
    for _ in range(2):
        restarted.mark_failed(item, "still offline", base_delay=0.01, max_delay=0.04)
    assert restarted.get(item)["attempts"] == 3
    for _ in range(9):
        restarted.mark_failed(item, "partition persists", base_delay=0.01, max_delay=0.04)
    assert restarted.get(item)["status"] == "dead_letter"
    assert restarted.due(now=time.time() + 99999) == []
    assert restarted.replace_capability_grant(item, {"signature": "renewed-grant"}) is True
    assert json.loads(restarted.get(item)["capability_grant_json"])["signature"] == "renewed-grant"
    assert restarted.requeue_dead_letter(item) is True
    assert restarted.get(item)["status"] == "pending"
    assert restarted.get(item)["attempts"] == 0


def test_node_signed_evidence_manifest_is_verifiable_but_not_external_attestation(tmp_path):
    provision_independent_node(tmp_path / "node", "node-a", "https://localhost:18761")
    manifest = create_signed_evidence_manifest(tmp_path / "node", [{"name": "unit-test", "status": "PASS"}])
    unsigned_hash = hashlib.sha256(json.dumps({k: manifest[k] for k in ("schema", "node_id", "created_at_utc", "checks")},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    assert unsigned_hash == manifest["manifest_sha256"]
    ident = NodeIdentity.load_or_create("node-a", tmp_path / "node" / "identity.pem")
    ident.private_key.public_key().verify(bytes.fromhex(manifest["signature"]),
        json.dumps({"manifest_sha256": unsigned_hash}, sort_keys=True, separators=(",", ":")).encode())


def test_independent_ca_two_node_loopback_mtls_exchange_and_outbox_delivery(tmp_path):
    port_a, port_b = _free_port(), _free_port()
    while port_b == port_a:
        port_b = _free_port()
    a = provision_independent_node(tmp_path / "a", "node-a", f"https://localhost:{port_a}")
    b = provision_independent_node(tmp_path / "b", "node-b", f"https://localhost:{port_b}")
    import_peer_card(tmp_path / "a", b["peer_card"], expected_fingerprint=b["identity_fingerprint_sha256"])
    import_peer_card(tmp_path / "b", a["peer_card"], expected_fingerprint=a["identity_fingerprint_sha256"])

    b_identity = NodeIdentity.load_or_create("node-b", tmp_path / "b" / "identity.pem")
    b_protocol = AGIRRemoteProtocol(b_identity, NodeTrustStore(tmp_path / "b" / "node.db"))
    grant_b_to_a = b_protocol.issue_capability_grant("node-a", scopes={"agir:read", "agir:write"}, ttl_seconds=600)

    frame = AGIRFrame(task_id="cross-ca", task_status="COMPLETED", objective="independent CA mTLS exchange")
    outbox = OutboxStore(tmp_path / "a" / "outbox.db")
    item = outbox.enqueue("node-b", frame, grant_b_to_a)
    # Simulate a network partition: delivery fails, is persisted, and remains retryable.
    failed = deliver_pending(tmp_path / "a")
    assert failed["results"][0]["status"] == "pending"
    assert outbox.get(item)["attempts"] == 1

    app = create_node_app("node-b", tmp_path / "b")
    config = uvicorn.Config(app, host="127.0.0.1", port=port_b, log_level="error",
        ssl_certfile=str(tmp_path / "b" / "tls.crt"), ssl_keyfile=str(tmp_path / "b" / "tls.key"),
        ssl_ca_certs=str(tmp_path / "b" / "trusted-peers" / "ca-bundle.pem"), ssl_cert_reqs=2)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True); thread.start()
    deadline = time.time() + 10
    import httpx
    ready = False
    readiness_context = create_mtls_client_context(tmp_path / "b" / "tls-ca.pem",
        tmp_path / "a" / "tls.crt", tmp_path / "a" / "tls.key")
    while time.time() < deadline:
        try:
            with httpx.Client(verify=readiness_context, timeout=0.5) as client:
                ready = client.get(f"https://localhost:{port_b}/health").status_code == 200
        except Exception:
            time.sleep(0.1)
        if ready:
            break
    assert ready, "mTLS node listener did not become ready"
    # The durable retry schedule is honored; this also exercises restart-safe state.
    time.sleep(max(0, outbox.get(item)["next_attempt_at"] - time.time()) + 0.05)
    outbox = OutboxStore(tmp_path / "a" / "outbox.db")
    result = deliver_pending(tmp_path / "a")
    server.should_exit = True; thread.join(timeout=5)
    assert result["attempted"] == 1
    assert result["results"][0]["status"] == "delivered", result
    stored = NodeTrustStore(tmp_path / "b" / "node.db").get("node-a")
    assert stored is not None
    assert OutboxStore(tmp_path / "a" / "outbox.db").get(item)["status"] == "delivered"
    assert NodeTrustStore(tmp_path / "b" / "node.db").get_document("node-a", frame.frame_id).digest() == frame.digest()


def test_outbox_idempotency_prevents_duplicate_logical_document(tmp_path):
    store = OutboxStore(tmp_path / "idempotent.db")
    frame = AGIRFrame(task_id="same-task", task_status="COMPLETED", objective="one logical exchange")
    grant = {"grant": "signed"}
    first = store.enqueue("peer-b", frame, grant)
    second = store.enqueue("peer-b", frame, grant)
    assert first == second
    assert len(store.due()) == 1
    other = AGIRFrame(task_id="different", task_status="COMPLETED", objective="different content")
    with pytest.raises(AGIRRemoteError, match="idempotency key"):
        store.enqueue("peer-b", other, grant, idempotency_key=f"peer-b:{frame.frame_id}")


def test_outbox_lease_expiry_recovers_interrupted_delivery(tmp_path):
    store = OutboxStore(tmp_path / "lease.db")
    frame = AGIRFrame(task_id="lease", task_status="PAUSED", objective="restart recovery")
    item_id = store.enqueue("peer-b", frame, {"grant": "signed"})
    stamp = time.time() + 1
    claimed = store.claim_due(limit=1, now=stamp, lease_seconds=10)
    assert len(claimed) == 1 and claimed[0]["item_id"] == item_id
    assert store.due(now=stamp + 1) == []
    assert store.claim_due(now=stamp + 9) == []
    recovered = store.claim_due(now=stamp + 11)
    assert len(recovered) == 1 and recovered[0]["item_id"] == item_id
    assert recovered[0]["status"] == "sending"


def test_outbox_dead_letter_replay_counter_is_persistent(tmp_path):
    store = OutboxStore(tmp_path / "replay-audit.db")
    frame = AGIRFrame(task_id="replay-audit", task_status="FAILED", objective="operator replay")
    item_id = store.enqueue("peer-b", frame, {"grant": "signed"})
    store.mark_failed(item_id, "offline", max_attempts=1)
    assert store.requeue_dead_letter(item_id)
    assert store.get(item_id)["replay_count"] == 1
    assert not store.requeue_dead_letter(item_id)


def test_signed_peer_card_is_available_from_mtls_node_discovery_route(tmp_path):
    import asyncio
    import httpx
    node = provision_independent_node(tmp_path / "node", "node-discovery", "https://localhost:18761")
    app = create_node_app("node-discovery", tmp_path / "node")

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
            response = await client.get("/agir/discovery/peer-card")
            assert response.status_code == 200
            assert response.json()["node_id"] == "node-discovery"
            assert verify_peer_card(response.json())["fingerprint"] == node["identity_fingerprint_sha256"]
    asyncio.run(run())


def test_outbox_idempotency_and_expired_delivery_lease_recovery(tmp_path):
    store = OutboxStore(tmp_path / "leased.db")
    frame = AGIRFrame(task_id="same-frame", task_status="COMPLETED", objective="idempotent enqueue")
    first = store.enqueue("node-b", frame, {"signature": "grant-v1"})
    duplicate = store.enqueue("node-b", frame, {"signature": "grant-v2"})
    assert duplicate == first
    assert json.loads(store.get(first)["capability_grant_json"])["signature"] == "grant-v2"
    claimed = store.claim_due(now=time.time(), lease_seconds=1)
    assert len(claimed) == 1 and claimed[0]["status"] == "sending"
    assert store.claim_due(now=time.time(), lease_seconds=1) == []
    recovered = store.claim_due(now=time.time() + 2, lease_seconds=1)
    assert len(recovered) == 1 and recovered[0]["item_id"] == first

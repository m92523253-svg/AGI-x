"""Independent-host AGIR provisioning, peer pinning and durable document delivery.

Each operator provisions one node on their own host. Peer cards are signed by
that node's Ed25519 identity and contain its TLS CA certificate. Import is
fail-closed: an operator must compare the displayed SHA-256 fingerprint via an
out-of-band channel before the peer is trusted. The protocol remains
 document-only; no remote execution interface is introduced.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sqlite3
import ssl
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from agix.agir.remote import AGIRRemoteError, AGIRRemoteProtocol, NodeIdentity, NodeTrustStore, create_mtls_client_context
from agix.agir.schema import AGIRFrame

PEER_CARD_SCHEMA = "agir-peer-card/v1"
_NODE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def _valid_node_id(value: str) -> bool:
    return bool(_NODE_ID_RE.fullmatch(value))


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(dict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def _write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


def _pem_private(key: Ed25519PrivateKey) -> bytes:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())


def _issue_tls_material(node_id: str, endpoint: str, directory: Path) -> tuple[bytes, bytes]:
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("advertise_url must be an https:// URL with a hostname and no embedded credentials")
    ca_key = Ed25519PrivateKey.generate()
    now = datetime.now(timezone.utc)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"AGIR node CA: {node_id}")])
    ca_cert = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name)
        .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False,
            data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
            encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, algorithm=None))
    tls_key = Ed25519PrivateKey.generate()
    san = x509.IPAddress(__import__("ipaddress").ip_address(parsed.hostname)) if _is_ip(parsed.hostname) else x509.DNSName(parsed.hostname)
    tls_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, parsed.hostname)])
    tls_cert = (x509.CertificateBuilder().subject_name(tls_name).issuer_name(ca_cert.subject)
        .public_key(tls_key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName([san]), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH, ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(tls_key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, algorithm=None))
    ca_pem = ca_cert.public_bytes(serialization.Encoding.PEM)
    _write_private(directory / "tls-ca.key", _pem_private(ca_key))
    (directory / "tls-ca.pem").write_bytes(ca_pem)
    _write_private(directory / "tls.key", _pem_private(tls_key))
    (directory / "tls.crt").write_bytes(tls_cert.public_bytes(serialization.Encoding.PEM))
    return ca_pem, tls_cert.fingerprint(__import__("cryptography.hazmat.primitives.hashes", fromlist=["SHA256"]).SHA256()).hex()


def _is_ip(host: str) -> bool:
    import ipaddress
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def provision_independent_node(data_dir: str | Path, node_id: str, advertise_url: str) -> dict[str, Any]:
    """Provision one operator-owned node; creates no peer keys or shared CA."""
    parsed_endpoint = urlparse(advertise_url)
    if not _valid_node_id(node_id):
        raise ValueError("node_id must match [A-Za-z0-9][A-Za-z0-9._-]{0,127}")
    if parsed_endpoint.scheme != "https" or not parsed_endpoint.hostname or parsed_endpoint.username or parsed_endpoint.password:
        raise ValueError("advertise_url must be an https:// URL with a hostname and no embedded credentials")
    root = Path(data_dir).resolve()
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty node directory: {root}")
    root.mkdir(parents=True, exist_ok=True)
    identity = NodeIdentity.load_or_create(node_id, root / "identity.pem")
    ca_pem, tls_fingerprint = _issue_tls_material(node_id, advertise_url, root)
    public_key = identity.public_key_bytes()
    unsigned = {
        "schema": PEER_CARD_SCHEMA,
        "node_id": node_id,
        "endpoint": advertise_url.rstrip("/"),
        "identity_public_key_b64": base64.b64encode(public_key).decode("ascii"),
        "identity_fingerprint_sha256": hashlib.sha256(public_key).hexdigest(),
        "tls_ca_pem": ca_pem.decode("ascii"),
        "tls_certificate_fingerprint_sha256": tls_fingerprint,
        "issued_at": int(time.time()),
        "expires_at": int(time.time()) + 90 * 86400,
    }
    card = {**unsigned, "signature": identity.sign(unsigned)}
    (root / "peer-card.json").write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")
    (root / "node-config.json").write_text(json.dumps({
        "schema": "agir-independent-node/v1", "node_id": node_id,
        "advertise_url": advertise_url.rstrip("/"), "identity_file": "identity.pem",
        "trust_database": "node.db", "tls_certificate": "tls.crt", "tls_private_key": "tls.key",
        "tls_ca_certificate": "tls-ca.pem", "trusted_peer_ca_directory": "trusted-peers",
        "outbox_database": "outbox.db", "remote_api_scope": "AGIR document exchange only",
    }, indent=2) + "\n", encoding="utf-8")
    NodeTrustStore(root / "node.db")
    OutboxStore(root / "outbox.db")
    (root / "trusted-peers").mkdir(exist_ok=True)
    return {"node_id": node_id, "data_dir": str(root), "peer_card": str(root / "peer-card.json"),
            "identity_fingerprint_sha256": unsigned["identity_fingerprint_sha256"],
            "tls_certificate_fingerprint_sha256": tls_fingerprint, "endpoint": unsigned["endpoint"]}


def verify_peer_card(card: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the peer card's signature, lifetime, identity key and TLS CA."""
    required = {"schema", "node_id", "endpoint", "identity_public_key_b64", "identity_fingerprint_sha256",
                "tls_ca_pem", "tls_certificate_fingerprint_sha256", "issued_at", "expires_at", "signature"}
    if set(card) != required or card.get("schema") != PEER_CARD_SCHEMA:
        raise AGIRRemoteError("invalid peer-card schema or fields")
    if not _valid_node_id(str(card.get("node_id", ""))):
        raise AGIRRemoteError("invalid peer node_id")
    if len(str(card.get("tls_ca_pem", "")).encode("ascii", errors="ignore")) > 65536:
        raise AGIRRemoteError("peer TLS CA certificate exceeds size limit")
    unsigned = {k: card[k] for k in required if k != "signature"}
    try:
        public_key = base64.b64decode(card["identity_public_key_b64"], validate=True)
        if len(public_key) != 32:
            raise ValueError("invalid Ed25519 key length")
        fingerprint = hashlib.sha256(public_key).hexdigest()
        if fingerprint != card["identity_fingerprint_sha256"]:
            raise ValueError("peer identity fingerprint mismatch")
        Ed25519PublicKey.from_public_bytes(public_key).verify(bytes.fromhex(str(card["signature"])), _canonical(unsigned))
        now = int(time.time())
        if int(card["issued_at"]) > now + 300 or int(card["expires_at"]) <= now or int(card["expires_at"]) - int(card["issued_at"]) > 90 * 86400:
            raise ValueError("peer card expired or outside validity policy")
        endpoint = urlparse(str(card["endpoint"]))
        if endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.password:
            raise ValueError("peer endpoint must be an https URL without embedded credentials")
        ca = x509.load_pem_x509_certificate(str(card["tls_ca_pem"]).encode())
        constraints = ca.extensions.get_extension_for_class(x509.BasicConstraints).value
        if not constraints.ca or ca.subject != ca.issuer:
            raise ValueError("peer TLS certificate is not a self-issued CA")
        ca.public_key().verify(ca.signature, ca.tbs_certificate_bytes)
    except Exception as exc:
        if isinstance(exc, AGIRRemoteError):
            raise
        raise AGIRRemoteError(f"peer card verification failed: {exc}") from exc
    return {"node_id": str(card["node_id"]), "endpoint": str(card["endpoint"]).rstrip("/"),
            "public_key": public_key, "fingerprint": fingerprint, "tls_ca_pem": str(card["tls_ca_pem"])}


def import_peer_card(data_dir: str | Path, card_path: str | Path, *, expected_fingerprint: str,
                     scopes: set[str] | None = None) -> dict[str, str]:
    """Trust peer only after explicit out-of-band fingerprint comparison."""
    root = Path(data_dir).resolve()
    card = json.loads(Path(card_path).read_text(encoding="utf-8"))
    peer = verify_peer_card(card)
    if not expected_fingerprint or not __import__("hmac").compare_digest(peer["fingerprint"], expected_fingerprint.strip().lower()):
        raise AGIRRemoteError("out-of-band fingerprint confirmation does not match; peer not trusted")
    local_id = NodeIdentity.load_or_create(str(json.loads((root / "node-config.json").read_text())["node_id"]), root / "identity.pem")
    if peer["node_id"] == local_id.node_id:
        raise AGIRRemoteError("cannot trust this node as its own peer")
    store = NodeTrustStore(root / "node.db")
    fingerprint = store.trust(peer["node_id"], peer["public_key"], scopes or {"agir:read", "agir:write"})
    peer_dir = root / "trusted-peers"
    peer_dir.mkdir(exist_ok=True)
    ca_path = peer_dir / f"{peer['node_id']}.ca.pem"
    if ca_path.exists() and ca_path.read_text(encoding="ascii") != peer["tls_ca_pem"]:
        raise AGIRRemoteError("peer TLS CA changed; remove trust explicitly and re-enrol after verification")
    if not ca_path.exists():
        ca_path.write_text(peer["tls_ca_pem"], encoding="ascii")
        ca_path.chmod(0o644)
    ca_files = sorted(peer_dir.glob("*.ca.pem"))
    (peer_dir / "ca-bundle.pem").write_text("\n".join(p.read_text(encoding="ascii").strip() for p in ca_files) + "\n", encoding="ascii")
    (peer_dir / f"{peer['node_id']}.json").write_text(json.dumps({
        "node_id": peer["node_id"], "endpoint": peer["endpoint"], "fingerprint": fingerprint,
        "ca_certificate": str(ca_path.relative_to(root)),
    }, indent=2) + "\n")
    return {"node_id": peer["node_id"], "fingerprint": fingerprint, "ca_certificate": str(ca_path)}


class OutboxStore:
    """SQLite durable outbox with idempotency, delivery leases and operator replay."""
    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS agir_outbox (
                item_id TEXT PRIMARY KEY, peer_node_id TEXT NOT NULL, frame_json TEXT NOT NULL,
                capability_grant_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at REAL NOT NULL,
                last_error TEXT, created_at REAL NOT NULL, delivered_at REAL,
                idempotency_key TEXT, lease_until REAL, replay_count INTEGER NOT NULL DEFAULT 0)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(agir_outbox)")}
            for name, declaration in (("idempotency_key", "TEXT"), ("lease_until", "REAL"),
                                      ("replay_count", "INTEGER NOT NULL DEFAULT 0")):
                if name not in columns:
                    db.execute(f"ALTER TABLE agir_outbox ADD COLUMN {name} {declaration}")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_agir_outbox_idempotency ON agir_outbox(idempotency_key) WHERE idempotency_key IS NOT NULL")
            db.execute("CREATE INDEX IF NOT EXISTS idx_agir_outbox_due ON agir_outbox(status,next_attempt_at)")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=30000")
        return db

    def enqueue(self, peer_node_id: str, frame: AGIRFrame, capability_grant: Mapping[str, Any], *, idempotency_key: str | None = None) -> str:
        if not peer_node_id or len(peer_node_id) > 128 or not isinstance(capability_grant, Mapping):
            raise ValueError("valid peer and signed capability grant are required")
        key = idempotency_key or f"{peer_node_id}:{frame.frame_id}"
        if not key or len(key) > 256:
            raise ValueError("idempotency key must be 1..256 characters")
        frame_json = frame.model_dump_json()
        grant_json = json.dumps(dict(capability_grant), sort_keys=True, separators=(",", ":"))
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT * FROM agir_outbox WHERE idempotency_key=?", (key,)).fetchone()
            if existing:
                if existing["peer_node_id"] != peer_node_id or existing["frame_json"] != frame_json:
                    db.rollback()
                    raise AGIRRemoteError("idempotency key already exists with different peer or document")
                if existing["capability_grant_json"] != grant_json and existing["status"] in {"pending", "dead_letter"}:
                    db.execute("UPDATE agir_outbox SET capability_grant_json=? WHERE item_id=?", (grant_json, existing["item_id"]))
                db.commit()
                return str(existing["item_id"])
            item_id = uuid.uuid4().hex
            db.execute("INSERT INTO agir_outbox(item_id,peer_node_id,frame_json,capability_grant_json,status,attempts,next_attempt_at,last_error,created_at,delivered_at,idempotency_key,lease_until,replay_count) VALUES(?,?,?,?,'pending',0,?,NULL,?,NULL,?,NULL,0)",
                       (item_id, peer_node_id, frame_json, grant_json, now, now, key))
            db.commit()
        return item_id

    def due(self, *, limit: int = 25, now: float | None = None) -> list[dict[str, Any]]:
        if not 1 <= limit <= 250:
            raise ValueError("limit must be 1..250")
        with self._connect() as db:
            rows = db.execute("SELECT * FROM agir_outbox WHERE status='pending' AND next_attempt_at<=? ORDER BY created_at LIMIT ?",
                              (time.time() if now is None else now, limit)).fetchall()
        return [dict(row) for row in rows]

    def claim_due(self, *, limit: int = 25, now: float | None = None, lease_seconds: int = 60) -> list[dict[str, Any]]:
        """Atomically lease due rows; expired in-flight rows are safely retried."""
        if not 1 <= limit <= 250 or not 1 <= lease_seconds <= 3600:
            raise ValueError("limit must be 1..250 and lease_seconds 1..3600")
        stamp = time.time() if now is None else float(now)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE agir_outbox SET status='pending',lease_until=NULL WHERE status='sending' AND (lease_until IS NULL OR lease_until<=?)", (stamp,))
            rows = db.execute("SELECT item_id FROM agir_outbox WHERE status='pending' AND next_attempt_at<=? ORDER BY created_at LIMIT ?", (stamp, limit)).fetchall()
            ids = [row["item_id"] for row in rows]
            if ids:
                placeholders = ",".join("?" for _ in ids)
                db.execute(f"UPDATE agir_outbox SET status='sending',lease_until=? WHERE item_id IN ({placeholders}) AND status='pending'", (stamp + lease_seconds, *ids))
                claimed = db.execute(f"SELECT * FROM agir_outbox WHERE item_id IN ({placeholders}) AND status='sending' ORDER BY created_at", ids).fetchall()
            else:
                claimed = []
            db.commit()
        return [dict(row) for row in claimed]

    def mark_delivered(self, item_id: str) -> None:
        with self._connect() as db:
            cur = db.execute("UPDATE agir_outbox SET status='delivered',delivered_at=?,last_error=NULL,lease_until=NULL WHERE item_id=? AND status IN ('pending','sending')", (time.time(), item_id))
            if cur.rowcount != 1:
                raise AGIRRemoteError("outbox item is not pending or leased")

    def mark_failed(self, item_id: str, error: str, *, max_attempts: int = 12, base_delay: float = 2.0, max_delay: float = 3600.0) -> None:
        if max_attempts < 1 or base_delay <= 0 or max_delay < base_delay:
            raise ValueError("invalid retry policy")
        with self._connect() as db:
            row = db.execute("SELECT attempts FROM agir_outbox WHERE item_id=? AND status IN ('pending','sending')", (item_id,)).fetchone()
            if row is None:
                return
            attempts = int(row["attempts"]) + 1
            status = "dead_letter" if attempts >= max_attempts else "pending"
            delay = min(max_delay, base_delay * (2 ** min(attempts - 1, 20)))
            db.execute("UPDATE agir_outbox SET attempts=?,status=?,next_attempt_at=?,last_error=?,lease_until=NULL WHERE item_id=?",
                       (attempts, status, time.time() + delay, str(error)[:1000], item_id))

    def replace_capability_grant(self, item_id: str, capability_grant: Mapping[str, Any]) -> bool:
        """Attach a newly issued peer grant to a dead-lettered document before replay."""
        if not isinstance(capability_grant, Mapping) or not capability_grant:
            raise ValueError("a replacement signed capability grant is required")
        encoded = json.dumps(dict(capability_grant), sort_keys=True, separators=(",", ":"))
        with self._connect() as db:
            cur = db.execute("UPDATE agir_outbox SET capability_grant_json=? WHERE item_id=? AND status='dead_letter'", (encoded, item_id))
            return cur.rowcount == 1

    def requeue_dead_letter(self, item_id: str) -> bool:
        """Explicit operator replay; the replay counter is retained in the database."""
        with self._connect() as db:
            cur = db.execute("UPDATE agir_outbox SET status='pending',attempts=0,next_attempt_at=?,last_error=NULL,lease_until=NULL,replay_count=replay_count+1 WHERE item_id=? AND status='dead_letter'", (time.time(), item_id))
            return cur.rowcount == 1

    def get(self, item_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM agir_outbox WHERE item_id=?", (item_id,)).fetchone()
        return dict(row) if row else None


def deliver_pending(data_dir: str | Path, *, limit: int = 25, timeout_seconds: float = 15.0,
                    max_attempts: int = 12) -> dict[str, Any]:
    """Attempt due document deliveries using peer-specific mTLS and signed envelopes."""
    root = Path(data_dir).resolve()
    config = json.loads((root / "node-config.json").read_text(encoding="utf-8"))
    identity = NodeIdentity.load_or_create(config["node_id"], root / config["identity_file"])
    trust = NodeTrustStore(root / config["trust_database"])
    protocol = AGIRRemoteProtocol(identity, trust)
    outbox = OutboxStore(root / config["outbox_database"])
    results = []
    for item in outbox.claim_due(limit=limit):
        peer_meta_path = root / "trusted-peers" / f"{item['peer_node_id']}.json"
        try:
            if not peer_meta_path.exists():
                raise AGIRRemoteError("peer is not enrolled")
            peer = json.loads(peer_meta_path.read_text(encoding="utf-8"))
            trusted = trust.get(item["peer_node_id"])
            if trusted is None or trusted["fingerprint"] != peer["fingerprint"]:
                raise AGIRRemoteError("peer trust record missing or fingerprint mismatch")
            grant = json.loads(item["capability_grant_json"])
            frame = AGIRFrame.model_validate_json(item["frame_json"])
            envelope = protocol.create_envelope(item["peer_node_id"], "agir.document.put",
                {"document": frame.model_dump(mode="json")}, capability_grant=grant)
            context = create_mtls_client_context(root / peer["ca_certificate"], root / config["tls_certificate"], root / config["tls_private_key"])
            with httpx.Client(verify=context, timeout=timeout_seconds) as client:
                response = client.post(peer["endpoint"] + "/agir/remote/documents", json=envelope)
                response.raise_for_status()
                payload = response.json()
                if not payload.get("accepted") or payload.get("frame_id") != frame.frame_id:
                    raise AGIRRemoteError("peer returned an invalid document acknowledgement")
            outbox.mark_delivered(item["item_id"])
            results.append({"item_id": item["item_id"], "status": "delivered", "frame_id": frame.frame_id})
        except Exception as exc:
            outbox.mark_failed(item["item_id"], f"{type(exc).__name__}: {exc}", max_attempts=max_attempts)
            current = outbox.get(item["item_id"])
            results.append({"item_id": item["item_id"], "status": current["status"] if current else "unknown",
                            "attempts": current["attempts"] if current else None, "error": str(exc)[:300]})
    return {"attempted": len(results), "results": results}


def create_signed_evidence_manifest(data_dir: str | Path, checks: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Create node-signed local evidence; not an external timestamp/attestation."""
    root = Path(data_dir).resolve()
    config = json.loads((root / "node-config.json").read_text(encoding="utf-8"))
    identity = NodeIdentity.load_or_create(config["node_id"], root / config["identity_file"])
    unsigned = {"schema": "agir-node-evidence/v1", "node_id": identity.node_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "checks": [dict(item) for item in checks]}
    digest = hashlib.sha256(_canonical(unsigned)).hexdigest()
    return {**unsigned, "manifest_sha256": digest, "signature": identity.sign({"manifest_sha256": digest})}

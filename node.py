"""Self-contained AGIR node provisioning and mTLS service helpers."""
from __future__ import annotations
import hashlib, ipaddress, json, os, secrets, time
from pathlib import Path
from typing import Any
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from fastapi import FastAPI
from agix.agir.remote import NodeIdentity, NodeTrustStore, AGIRRemoteProtocol, create_agir_remote_router


def _write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f: f.write(data)


def _cert(ca_key, ca_cert, common_name: str, path: Path, *, server: bool):
    key = Ed25519PrivateKey.generate()
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc)
    builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(ca_cert.subject)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - __import__('datetime').timedelta(minutes=1))
        .not_valid_after(now + __import__('datetime').timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH, ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False))
    sans = [x509.DNSName("localhost"), x509.DNSName(common_name), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
    cert = builder.add_extension(x509.SubjectAlternativeName(sans), critical=False).sign(ca_key, algorithm=None)
    _write_private(path.with_suffix('.key'), key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM)); path.chmod(0o644)


def provision_pair(root: str | Path, node_a: str = "node-a", node_b: str = "node-b", *, ports: tuple[int, int] = (8761, 8762)) -> dict[str, Any]:
    """Create two isolated node data dirs, identities, trust stores and a local mTLS CA."""
    root = Path(root).resolve()
    if root.exists() and any(root.iterdir()): raise FileExistsError(f"refusing to overwrite non-empty provisioning root: {root}")
    root.mkdir(parents=True, exist_ok=True)
    pki = root / "pki"; pki.mkdir()
    ca_key = Ed25519PrivateKey.generate()
    now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "AGIR local pilot CA")])
    ca_cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now - __import__('datetime').timedelta(minutes=1))
        .not_valid_after(now + __import__('datetime').timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False, data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True, encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False).sign(ca_key, algorithm=None))
    _write_private(pki / "ca.key", ca_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (pki / "ca.crt").write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    if len(ports) != 2 or any(not 1 <= int(port) <= 65535 for port in ports) or ports[0] == ports[1]:
        raise ValueError("ports must be two distinct TCP ports in 1..65535")
    nodes = {}
    for node_id, port in ((node_a, int(ports[0])), (node_b, int(ports[1]))):
        directory = root / node_id; directory.mkdir()
        identity = NodeIdentity.load_or_create(node_id, directory / "identity.pem")
        store = NodeTrustStore(directory / "node.db")
        _cert(ca_key, ca_cert, node_id, directory / "tls.crt", server=True)
        nodes[node_id] = {"port": port, "identity": identity, "store": store, "directory": directory}
    # Each node pins the other's Ed25519 key; fingerprints are out-of-band in this local provisioning run.
    fingerprints = {}
    for local, peer in ((node_a, node_b), (node_b, node_a)):
        peer_identity = nodes[peer]["identity"]
        fingerprints[local] = nodes[local]["store"].trust(peer, peer_identity.public_key_bytes())
    # A grant issued by B authorizes A to write documents to B; it is signed by B.
    grant_b_to_a = AGIRRemoteProtocol(nodes[node_b]["identity"], nodes[node_b]["store"]).issue_capability_grant(node_a, scopes={"agir:read", "agir:write"}, ttl_seconds=600)
    grant_a_to_b = AGIRRemoteProtocol(nodes[node_a]["identity"], nodes[node_a]["store"]).issue_capability_grant(node_b, scopes={"agir:read", "agir:write"}, ttl_seconds=600)
    (nodes[node_a]["directory"] / "grant-to-node-b.json").write_text(json.dumps(grant_b_to_a, indent=2))
    (nodes[node_b]["directory"] / "grant-to-node-a.json").write_text(json.dumps(grant_a_to_b, indent=2))
    config = {"schema": "agir-node-pair/v1", "ca_certificate": "pki/ca.crt", "nodes": {
        node_id: {"host": "127.0.0.1", "port": nodes[node_id]["port"], "data_dir": node_id,
                  "identity_file": f"{node_id}/identity.pem", "database": f"{node_id}/node.db",
                  "tls_certificate": f"{node_id}/tls.crt", "tls_private_key": f"{node_id}/tls.key",
                  "peer": node_b if node_id == node_a else node_a,
                  "peer_fingerprint": fingerprints[node_id]}
        for node_id in (node_a, node_b)}}
    (root / "nodes.json").write_text(json.dumps(config, indent=2))
    return {"root": root, "nodes": nodes, "fingerprints": fingerprints}


def create_node_app(node_id: str, data_dir: str | Path) -> FastAPI:
    data_dir = Path(data_dir); identity = NodeIdentity.load_or_create(node_id, data_dir / "identity.pem")
    store = NodeTrustStore(data_dir / "node.db")
    protocol = AGIRRemoteProtocol(identity, store)
    app = FastAPI(title=f"AGIR node {node_id}", version="1.0")

    @app.get("/health")
    async def health():
        return {"status": "ok", "node_id": node_id, "protocol": "AGIR document-only"}

    app.include_router(create_agir_remote_router(protocol, store))
    peer_card_path = data_dir / "peer-card.json"
    if peer_card_path.exists():
        @app.get("/agir/discovery/peer-card", tags=["agir-peer-discovery"])
        async def peer_card():
            # A signed card is public metadata; consumers must verify it and pin
            # its fingerprint out of band before adding it to NodeTrustStore.
            return json.loads(peer_card_path.read_text(encoding="utf-8"))
    return app


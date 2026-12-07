"""Operator CLI for independent AGIR peer provisioning and durable delivery."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from agix.agir.independent import (
    OutboxStore, create_signed_evidence_manifest, deliver_pending,
    import_peer_card, provision_independent_node,
)
from agix.agir.remote import AGIRRemoteProtocol, NodeIdentity, NodeTrustStore
from agix.agir.schema import AGIRFrame


def main() -> None:
    parser = argparse.ArgumentParser(prog="agix-peer", description="Provision and operate an independently administered AGIR node")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("provision", help="create one node's independent identity and TLS PKI")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--node-id", required=True); p.add_argument("--advertise-url", required=True)
    p = commands.add_parser("trust-peer", help="verify a peer card and pin its out-of-band fingerprint")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--peer-card", type=Path, required=True); p.add_argument("--expected-fingerprint", required=True)
    p = commands.add_parser("issue-grant", help="issue a document-only grant for a remote peer")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--subject-node-id", required=True); p.add_argument("--output", type=Path, required=True); p.add_argument("--ttl-seconds", type=int, default=600)
    p = commands.add_parser("enqueue", help="persist a document for later delivery")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--peer-node-id", required=True); p.add_argument("--document", type=Path, required=True); p.add_argument("--grant", type=Path, required=True)
    p = commands.add_parser("replace-grant", help="replace an expired grant on a dead-lettered item")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--item-id", required=True); p.add_argument("--grant", type=Path, required=True)
    p = commands.add_parser("replay", help="explicitly requeue one dead-lettered document")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--item-id", required=True)
    p = commands.add_parser("deliver", help="deliver due documents; failures remain queued with backoff")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--limit", type=int, default=25); p.add_argument("--max-attempts", type=int, default=12)
    p = commands.add_parser("evidence", help="write a locally signed evidence manifest")
    p.add_argument("--data-dir", type=Path, required=True); p.add_argument("--checks", type=Path, required=True); p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "provision":
        result = provision_independent_node(args.data_dir, args.node_id, args.advertise_url)
    elif args.command == "trust-peer":
        result = import_peer_card(args.data_dir, args.peer_card, expected_fingerprint=args.expected_fingerprint)
    elif args.command == "issue-grant":
        config = json.loads((args.data_dir / "node-config.json").read_text())
        identity = NodeIdentity.load_or_create(config["node_id"], args.data_dir / config["identity_file"])
        grant = AGIRRemoteProtocol(identity, NodeTrustStore(args.data_dir / config["trust_database"])).issue_capability_grant(
            args.subject_node_id, scopes={"agir:read", "agir:write"}, ttl_seconds=args.ttl_seconds)
        args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(grant, indent=2) + "\n")
        result = {"output": str(args.output), "issuer": identity.node_id, "subject": args.subject_node_id}
    elif args.command == "enqueue":
        config = json.loads((args.data_dir / "node-config.json").read_text())
        frame = AGIRFrame.model_validate_json(args.document.read_text())
        grant = json.loads(args.grant.read_text())
        item_id = OutboxStore(args.data_dir / config["outbox_database"]).enqueue(args.peer_node_id, frame, grant)
        result = {"item_id": item_id, "status": "pending"}
    elif args.command == "replace-grant":
        config = json.loads((args.data_dir / "node-config.json").read_text())
        grant = json.loads(args.grant.read_text())
        updated = OutboxStore(args.data_dir / config["outbox_database"]).replace_capability_grant(args.item_id, grant)
        result = {"item_id": args.item_id, "grant_replaced": updated}
    elif args.command == "replay":
        config = json.loads((args.data_dir / "node-config.json").read_text())
        replayed = OutboxStore(args.data_dir / config["outbox_database"]).requeue_dead_letter(args.item_id)
        result = {"item_id": args.item_id, "requeued": replayed}
    elif args.command == "deliver":
        result = deliver_pending(args.data_dir, limit=args.limit, max_attempts=args.max_attempts)
    else:
        checks = json.loads(args.checks.read_text())
        result = create_signed_evidence_manifest(args.data_dir, checks)
        args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, indent=2) + "\n")
        result = {"output": str(args.output), "manifest_sha256": result["manifest_sha256"], "attestation": "node_signature_only"}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

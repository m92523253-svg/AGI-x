"""Integrity, backup, and recovery decorator for durable AGI-XAT memory stores.

This wrapper provides per-record SHA-256 verification and a separate backup
namespace. It detects accidental/tampered record changes and can restore a
record from its last verified backup. It does not claim multi-host consensus:
the wrapped backend still defines its concurrency and durability guarantees.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import datetime, timezone
from typing import Sequence

from .contracts import MemoryKind, MemoryQuery, MemoryRecord


_DIGEST_KEY = "_integrity_sha256"
_BACKUP_DIGEST_KEY = "_backup_original_sha256"


def _canonical(record: MemoryRecord) -> bytes:
    payload = {
        "record_id": record.record_id,
        "namespace": record.namespace,
        "kind": record.kind.value,
        "content": record.content,
        "provenance": dict(record.provenance),
        "created_at": record.created_at.isoformat(),
        "confidence": record.confidence,
        "expires_at": record.expires_at.isoformat() if record.expires_at else None,
        "metadata": {k: v for k, v in dict(record.metadata).items()
                     if k != _DIGEST_KEY},
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), default=str).encode("utf-8")


def _digest(record: MemoryRecord) -> str:
    return hashlib.sha256(_canonical(record)).hexdigest()


class IntegrityMemoryStore:
    """MemoryStore decorator with verified backups, recovery, and deletion."""

    def __init__(self, backend, *, allow_legacy_records: bool = False):
        self.backend = backend
        # Legacy records have no checksum and cannot be authenticated. Keep
        # migration opt-in; the default must fail closed and restore from a
        # verified backup instead of silently blessing a checksum-stripped row.
        self.allow_legacy_records = bool(allow_legacy_records)
        self.recoveries: list[dict[str, str]] = []

    @staticmethod
    def _backup_namespace(namespace: str) -> str:
        return f"__agix_integrity_backup__:{namespace}"

    def _verified(self, record: MemoryRecord) -> bool:
        expected = record.metadata.get(_DIGEST_KEY)
        if expected is None:
            return self.allow_legacy_records
        return expected == _digest(record)

    @staticmethod
    def _public_record(record: MemoryRecord) -> MemoryRecord:
        metadata = {
            k: v for k, v in dict(record.metadata).items()
            if k not in {_DIGEST_KEY, _BACKUP_DIGEST_KEY}
        }
        return replace(record, metadata=metadata)

    async def put(self, record: MemoryRecord) -> str:
        metadata = {k: v for k, v in dict(record.metadata).items()
                    if k not in {_DIGEST_KEY, _BACKUP_DIGEST_KEY}}
        clean = replace(record, metadata=metadata)
        digest = _digest(clean)
        primary = replace(clean, metadata={**metadata, _DIGEST_KEY: digest})
        await self.backend.put(primary)
        # Some transactional backends (PostgreSQL) may legitimately mark a new
        # semantic claim disputed while serializing concurrent writers. Seal the
        # committed representation, not the pre-normalized caller object.
        committed = await self.backend.get(record.namespace, record.record_id)
        if committed is not None:
            committed_metadata = {
                k: v for k, v in dict(committed.metadata).items()
                if k not in {_DIGEST_KEY, _BACKUP_DIGEST_KEY}
            }
            clean = replace(committed, metadata=committed_metadata)
            metadata = committed_metadata
            digest = _digest(clean)
            if committed.metadata.get(_DIGEST_KEY) != digest:
                primary = replace(clean, metadata={**metadata, _DIGEST_KEY: digest})
                await self.backend.put(primary)
        backup_metadata = {**metadata, _BACKUP_DIGEST_KEY: digest}
        backup = replace(
            clean,
            namespace=self._backup_namespace(record.namespace),
            metadata=backup_metadata,
        )
        backup_digest = _digest(backup)
        backup = replace(backup, metadata={**backup_metadata, _DIGEST_KEY: backup_digest})
        await self.backend.put(backup)
        return record.record_id

    async def _restore(self, namespace: str, record_id: str, bad: MemoryRecord | None):
        backup = await self.backend.get(self._backup_namespace(namespace), record_id)
        if backup is None:
            raise RuntimeError(f"memory integrity failure: no verified backup for {namespace}/{record_id}")
        if not self._verified(backup):
            raise RuntimeError(f"memory integrity failure: backup checksum mismatch for {namespace}/{record_id}")
        metadata = {k: v for k, v in dict(backup.metadata).items()
                    if k not in {_DIGEST_KEY, _BACKUP_DIGEST_KEY}}
        restored = replace(backup, namespace=namespace, metadata=metadata)
        expected = backup.metadata.get(_BACKUP_DIGEST_KEY)
        if not expected or _digest(restored) != expected:
            raise RuntimeError(f"memory integrity failure: backup payload mismatch for {namespace}/{record_id}")
        restored = replace(restored, metadata={**metadata, _DIGEST_KEY: expected})
        await self.backend.put(restored)
        recovered_at = datetime.now(timezone.utc)
        event = {
            "namespace": namespace, "record_id": record_id,
            "recovered_at": recovered_at.isoformat(),
        }
        self.recoveries.append(event)
        # Persist a content-free recovery event separately from the repaired
        # record so recovery evidence survives process restarts.
        audit = MemoryRecord(
            record_id=f"recovery:{record_id}:{recovered_at.strftime('%Y%m%dT%H%M%S%fZ')}",
            namespace=f"__agix_integrity_audit__:{namespace}",
            kind=MemoryKind.WORKING,
            content="A memory record was restored from its verified backup.",
            provenance={"source": "AGI-XAT integrity recovery"},
            created_at=recovered_at, confidence=1.0,
            metadata={"recovered_record_id": record_id, "original_sha256": expected},
        )
        await self.put(audit)
        return restored

    async def get(self, namespace: str, record_id: str) -> MemoryRecord | None:
        record = await self.backend.get(namespace, record_id)
        if record is None:
            return None
        if self._verified(record):
            if record.metadata.get(_DIGEST_KEY) is None:
                await self.put(record)
                record = await self.backend.get(namespace, record_id)
            return None if record is None else self._public_record(record)
        restored = await self._restore(namespace, record_id, record)
        return self._public_record(restored)

    async def search(self, query: MemoryQuery) -> Sequence[MemoryRecord]:
        records = await self.backend.search(query)
        verified = []
        for record in records:
            verified.append(await self.get(query.namespace, record.record_id))
        return [record for record in verified if record is not None]

    async def delete(self, namespace: str, record_id: str) -> bool:
        delete = getattr(self.backend, "delete", None)
        if delete is None:
            raise NotImplementedError("memory backend does not support explicit deletion")
        primary = await delete(namespace, record_id)
        await delete(self._backup_namespace(namespace), record_id)
        return bool(primary)

    async def resolve_semantic_claim(
        self, *, namespace: str, claim_key: str, winning_record_id: str,
        verifier_id: str, method: str, evidence_refs,
    ):
        resolver = getattr(self.backend, "resolve_semantic_claim", None)
        if resolver is None:
            return None
        records = await resolver(
            namespace=namespace, claim_key=claim_key,
            winning_record_id=winning_record_id, verifier_id=verifier_id,
            method=method, evidence_refs=evidence_refs,
        )
        return [self._public_record(record) for record in records]

    async def purge_expired(self, namespace: str | None = None) -> int:
        purge = getattr(self.backend, "purge_expired", None)
        if purge is None:
            raise NotImplementedError("memory backend does not support expiry purging")
        removed = await purge(namespace)
        if namespace is not None:
            removed += await purge(self._backup_namespace(namespace))
        return int(removed)

    async def integrity_check(self, namespace: str, *, limit: int = 10000) -> dict:
        records = await self.backend.search(MemoryQuery(namespace, "", limit=limit + 1))
        scan_truncated = len(records) > limit
        records = list(records[:limit])
        before = len(self.recoveries)
        verified = 0
        backups_verified = 0
        errors = []
        for record in records:
            try:
                current = await self.get(namespace, record.record_id)
                if current is None:
                    raise RuntimeError("primary record disappeared during integrity scan")
                verified += 1
                backup = await self.backend.get(self._backup_namespace(namespace), record.record_id)
                if backup is None:
                    raise RuntimeError("verified backup is missing")
                if not self._verified(backup):
                    raise RuntimeError("backup checksum mismatch")
                backup_metadata = {
                    k: v for k, v in dict(backup.metadata).items()
                    if k not in {_DIGEST_KEY, _BACKUP_DIGEST_KEY}
                }
                backup_original = replace(backup, namespace=namespace, metadata=backup_metadata)
                if backup.metadata.get(_BACKUP_DIGEST_KEY) != _digest(backup_original):
                    raise RuntimeError("backup payload does not match its original digest")
                backups_verified += 1
            except Exception as exc:
                errors.append({"record_id": record.record_id, "error": str(exc)})
        audit_namespace = f"__agix_integrity_audit__:{namespace}"
        audit_rows = await self.backend.search(
            MemoryQuery(audit_namespace, "", kinds=[MemoryKind.WORKING], limit=1000)
        )
        recovery_history = []
        for audit_row in audit_rows:
            audit_record = await self.get(audit_namespace, audit_row.record_id)
            if audit_record is not None and audit_record.metadata.get("recovered_record_id"):
                recovery_history.append({
                    "namespace": namespace,
                    "record_id": audit_record.metadata["recovered_record_id"],
                    "recovered_at": audit_record.created_at.isoformat(),
                    "audit_record_id": audit_record.record_id,
                })
        return {
            "namespace": namespace,
            "records_checked": len(records),
            "records_verified_or_recovered": verified,
            "backups_verified": backups_verified,
            "scan_truncated": scan_truncated,
            "recovered_records": recovery_history[-100:] or list(self.recoveries[-100:]),
            "recovered_during_scan": self.recoveries[before:],
            "errors": errors,
            "passed": not errors and not scan_truncated and verified == len(records)
                and backups_verified == len(records),
            "distributed_consistency": getattr(
                self.backend, "consistency_model", "backend_defined"
            ),
        }

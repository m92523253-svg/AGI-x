"""PostgreSQL memory backend for multi-process and multi-host AGI-XAT use.

PostgreSQL provides transactional, shared persistence across independent
processes/hosts. Semantic claim writes are serialized with transaction-scoped
advisory locks so contradictory claims cannot race past each other. Configure
with a private DATABASE_URL; never commit credentials.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import datetime, timezone
from typing import Sequence

from .contracts import MemoryKind, MemoryQuery, MemoryRecord
from .integrity import _BACKUP_DIGEST_KEY, _DIGEST_KEY, _digest


class PostgresMemoryStore:
    """Async PostgreSQL MemoryStore with serializable writes and shared namespaces."""

    consistency_model = "postgresql_shared_transactions_and_advisory_claim_locks"

    def __init__(self, dsn: str, *, min_size: int = 1, max_size: int = 10):
        if not dsn or not dsn.strip():
            raise ValueError("PostgreSQL DSN must be non-empty")
        if min_size < 1 or max_size < min_size:
            raise ValueError("invalid PostgreSQL pool bounds")
        self.dsn = dsn
        self.min_size = min_size
        self.max_size = max_size
        self._pool = None
        self._init_lock = asyncio.Lock()

    async def _ensure_ready(self):
        if self._pool is not None:
            return
        async with self._init_lock:
            if self._pool is None:
                try:
                    import asyncpg
                except ImportError as exc:
                    raise RuntimeError(
                        "PostgresMemoryStore requires the optional 'postgres' extra (asyncpg)"
                    ) from exc
                self._pool = await asyncpg.create_pool(
                    self.dsn, min_size=self.min_size, max_size=self.max_size,
                    command_timeout=30,
                )
                async with self._pool.acquire() as conn:
                    await conn.execute("""
                        CREATE TABLE IF NOT EXISTS agix_xat_memory (
                            namespace TEXT NOT NULL,
                            record_id TEXT NOT NULL,
                            kind TEXT NOT NULL,
                            content TEXT NOT NULL,
                            provenance_json JSONB NOT NULL,
                            created_at TIMESTAMPTZ NOT NULL,
                            confidence DOUBLE PRECISION,
                            expires_at TIMESTAMPTZ,
                            metadata_json JSONB NOT NULL,
                            version BIGINT NOT NULL DEFAULT 1,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            PRIMARY KEY (namespace, record_id)
                        )
                    """)
                    await conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_agix_xat_memory_ns_kind
                        ON agix_xat_memory(namespace, kind)
                    """)
                    await conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_agix_xat_memory_expiry
                        ON agix_xat_memory(expires_at)
                    """)
                    await conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_agix_xat_memory_claim_key
                        ON agix_xat_memory(namespace, (metadata_json->>'claim_key'))
                        WHERE kind='semantic'
                    """)
                    await conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_agix_xat_memory_created
                        ON agix_xat_memory(namespace, created_at DESC)
                    """)

    @staticmethod
    def _json(value):
        if isinstance(value, str):
            return json.loads(value)
        return dict(value or {})

    @classmethod
    def _record(cls, row) -> MemoryRecord:
        return MemoryRecord(
            record_id=row["record_id"], namespace=row["namespace"],
            kind=MemoryKind(row["kind"]), content=row["content"],
            provenance=cls._json(row["provenance_json"]),
            created_at=row["created_at"], confidence=row["confidence"],
            expires_at=row["expires_at"],
            metadata=cls._json(row["metadata_json"]),
        )

    @staticmethod
    def _validate(record: MemoryRecord):
        if not record.namespace.strip() or not record.record_id.strip():
            raise ValueError("namespace and record_id must be non-empty")
        if record.confidence is not None and not 0 <= record.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        for stamp in (record.created_at, record.expires_at):
            if stamp is not None and (stamp.tzinfo is None or stamp.utcoffset() is None):
                raise ValueError("timestamps must be timezone-aware")

    async def put(self, record: MemoryRecord) -> str:
        self._validate(record)
        await self._ensure_ready()
        metadata = dict(record.metadata)
        claim_key = (
            metadata.get("claim_key")
            if record.kind == MemoryKind.SEMANTIC
            and not record.namespace.startswith("__agix_integrity_backup__:")
            else None
        )
        claim_value = metadata.get("claim_value") if claim_key else None
        for attempt in range(3):
            try:
                async with self._pool.acquire() as conn:
                    async with conn.transaction(isolation="read_committed"):
                        if claim_key:
                            lock_key = f"{record.namespace}:{claim_key}"
                            await conn.execute(
                                "SELECT pg_advisory_xact_lock(hashtextextended($1, 0))",
                                lock_key,
                            )
                            rows = await conn.fetch("""
                                SELECT *
                                FROM agix_xat_memory
                                WHERE namespace=$1 AND kind=$2
                                  AND metadata_json->>'claim_key'=$3
                                  AND record_id<>$4
                                FOR UPDATE
                            """, record.namespace, MemoryKind.SEMANTIC.value,
                                str(claim_key), record.record_id)
                            conflicts = []
                            for row in rows:
                                old_record = self._record(row)
                                old_meta = dict(old_record.metadata)
                                if str(old_meta.get("claim_value")) != str(claim_value):
                                    if old_meta.get("verification_status") != "rejected":
                                        conflicts.append((old_record, old_meta))
                            if conflicts:
                                metadata["verification_status"] = "disputed"
                                metadata["disputed_at"] = metadata.get("disputed_at") or datetime.now(timezone.utc).isoformat()
                                for old_record, old_meta in conflicts:
                                    old_id = old_record.record_id
                                    relations = list(old_meta.get("relations", []))
                                    edge = {"type": "contradicts", "target_record_id": record.record_id}
                                    if edge not in relations:
                                        relations.append(edge)
                                    old_meta["relations"] = relations
                                    old_meta["verification_status"] = "disputed"
                                    old_meta["disputed_at"] = old_meta.get("disputed_at") or metadata["disputed_at"]
                                    clean_old = replace(old_record, metadata=old_meta)
                                    primary_old = replace(clean_old, metadata={**old_meta, _DIGEST_KEY: _digest(clean_old)})
                                    await conn.execute("""
                                        UPDATE agix_xat_memory SET metadata_json=$3::jsonb,
                                            version=version+1, updated_at=NOW()
                                        WHERE namespace=$1 AND record_id=$2
                                    """, record.namespace, old_id, json.dumps(dict(primary_old.metadata)))
                                    # Keep the integrity backup in lockstep with the
                                    # legitimate conflict-state transition.
                                    backup_ns = f"__agix_integrity_backup__:{record.namespace}"
                                    backup_exists = await conn.fetchval(
                                        "SELECT 1 FROM agix_xat_memory WHERE namespace=$1 AND record_id=$2",
                                        backup_ns, old_id,
                                    )
                                    if backup_exists:
                                        backup_clean = replace(
                                            clean_old, namespace=backup_ns,
                                            metadata={**old_meta, _BACKUP_DIGEST_KEY: _digest(clean_old)},
                                        )
                                        backup_sealed = replace(
                                            backup_clean,
                                            metadata={**dict(backup_clean.metadata), _DIGEST_KEY: _digest(backup_clean)},
                                        )
                                        await conn.execute("""
                                            UPDATE agix_xat_memory SET metadata_json=$3::jsonb,
                                                version=version+1, updated_at=NOW()
                                            WHERE namespace=$1 AND record_id=$2
                                        """, backup_ns, old_id, json.dumps(dict(backup_sealed.metadata)))
                                    new_relations = list(metadata.get("relations", []))
                                    new_edge = {"type": "contradicts", "target_record_id": old_id}
                                    if new_edge not in new_relations:
                                        new_relations.append(new_edge)
                                    metadata["relations"] = new_relations
                        await conn.execute("""
                            INSERT INTO agix_xat_memory (
                                namespace, record_id, kind, content, provenance_json,
                                created_at, confidence, expires_at, metadata_json
                            ) VALUES ($1,$2,$3,$4,$5::jsonb,$6,$7,$8,$9::jsonb)
                            ON CONFLICT(namespace, record_id) DO UPDATE SET
                                kind=EXCLUDED.kind, content=EXCLUDED.content,
                                provenance_json=EXCLUDED.provenance_json,
                                created_at=EXCLUDED.created_at,
                                confidence=EXCLUDED.confidence,
                                expires_at=EXCLUDED.expires_at,
                                metadata_json=EXCLUDED.metadata_json,
                                version=agix_xat_memory.version+1,
                                updated_at=NOW()
                        """, record.namespace, record.record_id, record.kind.value,
                            record.content, json.dumps(dict(record.provenance)),
                            record.created_at, record.confidence, record.expires_at,
                            json.dumps(metadata))
                return record.record_id
            except Exception as exc:
                # Retry only PostgreSQL serialization/deadlock conflicts.
                name = type(exc).__name__.casefold()
                if attempt == 2 or not any(x in name for x in ("serialization", "deadlock")):
                    raise
                await asyncio.sleep(0.02 * (attempt + 1))
        raise RuntimeError("PostgreSQL memory write retry budget exhausted")

    async def get(self, namespace: str, record_id: str) -> MemoryRecord | None:
        await self._ensure_ready()
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT * FROM agix_xat_memory
                WHERE namespace=$1 AND record_id=$2
                  AND (expires_at IS NULL OR expires_at>NOW())
            """, namespace, record_id)
        return None if row is None else self._record(row)

    async def search(self, query: MemoryQuery) -> Sequence[MemoryRecord]:
        if query.limit < 1:
            raise ValueError("limit must be at least 1")
        if query.min_confidence is not None and not 0 <= query.min_confidence <= 1:
            raise ValueError("min_confidence must be between 0 and 1")
        await self._ensure_ready()
        clauses = ["namespace=$1", "(expires_at IS NULL OR expires_at>NOW())"]
        params = [query.namespace]
        if query.kinds:
            params.append([kind.value for kind in query.kinds])
            clauses.append(f"kind = ANY(${len(params)}::text[])")
        if query.min_confidence is not None:
            params.append(query.min_confidence)
            clauses.append(f"confidence >= ${len(params)}")
        needle = query.text.casefold().strip()
        if needle:
            params.append("%" + needle + "%")
            clauses.append(f"content ILIKE ${len(params)}")
        params.append(query.limit)
        sql = (
            "SELECT * FROM agix_xat_memory WHERE " + " AND ".join(clauses)
            + f" ORDER BY created_at DESC LIMIT ${len(params)}"
        )
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(sql, *params)
        return [self._record(row) for row in rows]

    async def delete(self, namespace: str, record_id: str) -> bool:
        await self._ensure_ready()
        async with self._pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM agix_xat_memory WHERE namespace=$1 AND record_id=$2",
                namespace, record_id,
            )
        return result.endswith(" 1")

    async def purge_expired(self, namespace: str | None = None) -> int:
        await self._ensure_ready()
        async with self._pool.acquire() as conn:
            if namespace is None:
                result = await conn.execute(
                    "DELETE FROM agix_xat_memory WHERE expires_at IS NOT NULL AND expires_at<=NOW()"
                )
            else:
                result = await conn.execute(
                    "DELETE FROM agix_xat_memory WHERE namespace=$1 AND expires_at IS NOT NULL AND expires_at<=NOW()",
                    namespace,
                )
        return int(result.rsplit(" ", 1)[-1])

    async def resolve_semantic_claim(
        self, *, namespace: str, claim_key: str, winning_record_id: str,
        verifier_id: str, method: str, evidence_refs: Sequence[str],
    ) -> list[MemoryRecord]:
        """Atomically resolve every conflicting claim across independent clients."""
        if not verifier_id.strip() or not method.strip() or not evidence_refs:
            raise ValueError("conflict resolution requires verifier_id, method and evidence_refs")
        await self._ensure_ready()
        changed = []
        async with self._pool.acquire() as conn:
            async with conn.transaction(isolation="read_committed"):
                await conn.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended($1, 0))",
                    f"{namespace}:{claim_key}",
                )
                rows = await conn.fetch("""
                    SELECT * FROM agix_xat_memory
                    WHERE namespace=$1 AND kind=$2
                      AND metadata_json->>'claim_key'=$3
                    ORDER BY record_id
                    FOR UPDATE
                """, namespace, MemoryKind.SEMANTIC.value, claim_key)
                if not rows or not any(row["record_id"] == winning_record_id for row in rows):
                    raise KeyError(winning_record_id)
                verified_at = datetime.now(timezone.utc).isoformat()
                refs = list(dict.fromkeys(str(ref) for ref in evidence_refs if str(ref).strip()))
                if not refs:
                    raise ValueError("conflict resolution evidence_refs must contain non-empty values")
                backup_namespace = f"__agix_integrity_backup__:{namespace}"
                for row in rows:
                    record = self._record(row)
                    metadata = {
                        key: value for key, value in dict(record.metadata).items()
                        if key not in {_DIGEST_KEY, _BACKUP_DIGEST_KEY}
                    }
                    is_winner = record.record_id == winning_record_id
                    metadata["verification_status"] = "verified" if is_winner else "rejected"
                    metadata["verification"] = {
                        "verifier_id": verifier_id,
                        "method": method,
                        "verified_at": verified_at,
                        "evidence_refs": refs,
                        "resolution": "selected" if is_winner else "rejected_conflicting_claim",
                        "winning_record_id": winning_record_id,
                    }
                    metadata["evidence_refs"] = list(dict.fromkeys(
                        list(metadata.get("evidence_refs", [])) + refs
                    ))
                    if not is_winner:
                        relations = list(metadata.get("relations", []))
                        edge = {"type": "supersedes", "target_record_id": winning_record_id}
                        if edge not in relations:
                            relations.append(edge)
                        metadata["relations"] = relations
                    clean = replace(record, metadata=metadata)
                    primary_metadata = {**metadata, _DIGEST_KEY: _digest(clean)}
                    await conn.execute("""
                        UPDATE agix_xat_memory SET metadata_json=$3::jsonb,
                            version=version+1, updated_at=NOW()
                        WHERE namespace=$1 AND record_id=$2
                    """, namespace, record.record_id, json.dumps(primary_metadata))
                    backup_clean = replace(
                        clean, namespace=backup_namespace,
                        metadata={**metadata, _BACKUP_DIGEST_KEY: _digest(clean)},
                    )
                    backup_metadata = {
                        **dict(backup_clean.metadata), _DIGEST_KEY: _digest(backup_clean)
                    }
                    await conn.execute("""
                        INSERT INTO agix_xat_memory (
                            namespace, record_id, kind, content, provenance_json,
                            created_at, confidence, expires_at, metadata_json
                        ) VALUES ($1,$2,$3,$4,$5::jsonb,$6,$7,$8,$9::jsonb)
                        ON CONFLICT(namespace, record_id) DO UPDATE SET
                            kind=EXCLUDED.kind, content=EXCLUDED.content,
                            provenance_json=EXCLUDED.provenance_json,
                            created_at=EXCLUDED.created_at,
                            confidence=EXCLUDED.confidence,
                            expires_at=EXCLUDED.expires_at,
                            metadata_json=EXCLUDED.metadata_json,
                            version=agix_xat_memory.version+1,
                            updated_at=NOW()
                    """, backup_namespace, record.record_id, backup_clean.kind.value,
                        backup_clean.content, json.dumps(dict(backup_clean.provenance)),
                        backup_clean.created_at, backup_clean.confidence,
                        backup_clean.expires_at, json.dumps(backup_metadata))
                    changed.append(clean)
        return changed

    async def close(self):
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

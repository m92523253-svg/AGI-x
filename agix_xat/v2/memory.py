"""SQLite-backed durable implementation of the AGI-XAT MemoryStore contract."""
from __future__ import annotations

import asyncio
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from .contracts import MemoryKind, MemoryQuery, MemoryRecord


class SQLiteMemoryStore:
    """Namespace-isolated SQLite memory with provenance and expiry filtering.

    Each operation opens its own connection and runs off the event loop. The
    store is suitable for a single-host durable adapter; it is not a distributed
    multi-writer database.
    """

    consistency_model = "single_host_sqlite_wal_transactions"

    def __init__(self, database: str | Path, *, timeout: float = 10.0) -> None:
        self.database = str(database)
        self.timeout = timeout
        if self.database == ":memory:":
            raise ValueError("SQLiteMemoryStore requires a file-backed database for durable operation")
        if self.database != ":memory:":
            Path(self.database).expanduser().resolve().parent.mkdir(
                parents=True, exist_ok=True
            )
        self._ready = False
        self._init_lock = asyncio.Lock()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=self.timeout)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize_sync(self) -> None:
        with self._connection() as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS xat_memory (
                    namespace TEXT NOT NULL,
                    record_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    provenance_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    confidence REAL,
                    expires_at TEXT,
                    metadata_json TEXT NOT NULL,
                    PRIMARY KEY (namespace, record_id)
                )
                """
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_xat_memory_namespace_kind "
                "ON xat_memory(namespace, kind)"
            )

    async def _ensure_ready(self) -> None:
        if self._ready:
            return
        async with self._init_lock:
            if not self._ready:
                await asyncio.to_thread(self._initialize_sync)
                self._ready = True

    @staticmethod
    def _to_record(row: sqlite3.Row) -> MemoryRecord:
        return MemoryRecord(
            record_id=row["record_id"],
            namespace=row["namespace"],
            kind=MemoryKind(row["kind"]),
            content=row["content"],
            provenance=json.loads(row["provenance_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            confidence=row["confidence"],
            expires_at=(
                datetime.fromisoformat(row["expires_at"])
                if row["expires_at"] else None
            ),
            metadata=json.loads(row["metadata_json"]),
        )

    async def put(self, record: MemoryRecord) -> str:
        if not record.namespace.strip() or not record.record_id.strip():
            raise ValueError("namespace and record_id must be non-empty")
        if record.confidence is not None and not 0.0 <= record.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        if record.created_at.tzinfo is None or record.created_at.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        if record.expires_at is not None and (record.expires_at.tzinfo is None or record.expires_at.utcoffset() is None):
            raise ValueError("expires_at must be timezone-aware")
        await self._ensure_ready()

        def write() -> None:
            with self._connection() as db:
                db.execute(
                    """
                    INSERT INTO xat_memory (
                        namespace, record_id, kind, content, provenance_json,
                        created_at, confidence, expires_at, metadata_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(namespace, record_id) DO UPDATE SET
                        kind=excluded.kind, content=excluded.content,
                        provenance_json=excluded.provenance_json,
                        created_at=excluded.created_at,
                        confidence=excluded.confidence,
                        expires_at=excluded.expires_at,
                        metadata_json=excluded.metadata_json
                    """,
                    (
                        record.namespace, record.record_id, record.kind.value,
                        record.content,
                        json.dumps(dict(record.provenance), sort_keys=True),
                        record.created_at.isoformat(), record.confidence,
                        record.expires_at.isoformat() if record.expires_at else None,
                        json.dumps(dict(record.metadata), sort_keys=True),
                    ),
                )
        await asyncio.to_thread(write)
        return record.record_id

    async def get(self, namespace: str, record_id: str) -> MemoryRecord | None:
        await self._ensure_ready()

        def read():
            with self._connection() as db:
                return db.execute(
                    "SELECT * FROM xat_memory WHERE namespace=? AND record_id=?",
                    (namespace, record_id),
                ).fetchone()
        row = await asyncio.to_thread(read)
        if row is None:
            return None
        record = self._to_record(row)
        if record.expires_at and record.expires_at <= datetime.now(timezone.utc):
            return None
        return record

    async def search(self, query: MemoryQuery) -> Sequence[MemoryRecord]:
        if query.limit < 1:
            raise ValueError("limit must be at least 1")
        if query.min_confidence is not None and not 0.0 <= query.min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0 and 1")
        await self._ensure_ready()
        kinds = [kind.value for kind in query.kinds]
        clauses = ["namespace=?"]
        params: list[object] = [query.namespace]
        if kinds:
            clauses.append("kind IN (" + ",".join("?" for _ in kinds) + ")")
            params.extend(kinds)
        if query.min_confidence is not None:
            clauses.append("confidence >= ?")
            params.append(query.min_confidence)
        now = datetime.now(timezone.utc).isoformat()
        clauses.append("(expires_at IS NULL OR expires_at > ?)")
        params.append(now)
        needle = query.text.casefold().strip()
        if needle:
            clauses.append("LOWER(content) LIKE ?")
            params.append("%" + needle.lower() + "%")
        sql = (
            "SELECT * FROM xat_memory WHERE " + " AND ".join(clauses)
            + " ORDER BY created_at DESC LIMIT ?"
        )
        params.append(query.limit)

        def read():
            with self._connection() as db:
                return db.execute(sql, params).fetchall()
        rows = await asyncio.to_thread(read)
        needle = query.text.casefold().strip()
        return [self._to_record(row) for row in rows]

    async def delete(self, namespace: str, record_id: str) -> bool:
        """Explicitly forget one record in exactly one namespace."""
        await self._ensure_ready()
        def remove():
            with self._connection() as db:
                cursor = db.execute(
                    "DELETE FROM xat_memory WHERE namespace=? AND record_id=?",
                    (namespace, record_id),
                )
                return cursor.rowcount > 0
        return bool(await asyncio.to_thread(remove))

    async def purge_expired(self, namespace: str | None = None) -> int:
        """Purge expired records, optionally within one namespace."""
        await self._ensure_ready()
        now = datetime.now(timezone.utc).isoformat()
        def purge():
            with self._connection() as db:
                if namespace is None:
                    cursor = db.execute(
                        "DELETE FROM xat_memory WHERE expires_at IS NOT NULL AND expires_at <= ?",
                        (now,),
                    )
                else:
                    cursor = db.execute(
                        "DELETE FROM xat_memory WHERE namespace=? AND expires_at IS NOT NULL AND expires_at <= ?",
                        (namespace, now),
                    )
                return cursor.rowcount
        return int(await asyncio.to_thread(purge))


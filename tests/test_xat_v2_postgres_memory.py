"""PostgreSQL shared-memory integration tests (enabled in CI service container)."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone

import pytest

from agix_xat.v2.contracts import MemoryKind, MemoryQuery, MemoryRecord
from agix_xat.v2.postgres_memory import PostgresMemoryStore


@pytest.mark.asyncio
async def test_independent_postgres_clients_serialize_conflicting_semantic_claims():
    dsn = os.getenv("AGIX_XAT_TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip("PostgreSQL integration DSN is not configured")
    left = PostgresMemoryStore(dsn)
    right = PostgresMemoryStore(dsn)
    await left._ensure_ready()
    await right._ensure_ready()
    namespace = "postgres-concurrency-test"

    def fact(record_id: str, value: str):
        return MemoryRecord(
            record_id=record_id, namespace=namespace, kind=MemoryKind.SEMANTIC,
            content=f"claim={value}", provenance={"source": record_id},
            created_at=datetime.now(timezone.utc), confidence=0.7,
            metadata={
                "claim_key": "shared-claim",
                "claim_value": value,
                "verification_status": "unverified",
                "relations": [],
            },
        )

    try:
        await asyncio.gather(
            left.put(fact("left-claim", "alpha")),
            right.put(fact("right-claim", "beta")),
        )
        a, b = await asyncio.gather(
            left.get(namespace, "left-claim"),
            right.get(namespace, "right-claim"),
        )
        assert a is not None and b is not None
        assert a.metadata["verification_status"] == "disputed"
        assert b.metadata["verification_status"] == "disputed"
        assert {x["target_record_id"] for x in a.metadata["relations"]} == {"right-claim"}
        assert {x["target_record_id"] for x in b.metadata["relations"]} == {"left-claim"}

        # A third independent pool sees the same committed state and namespace isolation.
        reader = PostgresMemoryStore(dsn)
        try:
            assert await reader.get(namespace, "left-claim") is not None
            assert await reader.get("different-namespace", "left-claim") is None
            expired = MemoryRecord(
                record_id="expired", namespace=namespace, kind=MemoryKind.EPISODIC,
                content="retention candidate", provenance={"source": "test"},
                created_at=datetime.now(timezone.utc) - timedelta(days=2),
                expires_at=datetime.now(timezone.utc) - timedelta(days=1),
            )
            await reader.put(expired)
            assert await reader.get(namespace, "expired") is None
            assert await reader.purge_expired(namespace) >= 1
        finally:
            await reader.close()
    finally:
        await left.close()
        await right.close()


@pytest.mark.asyncio
async def test_postgres_integrity_wrapper_keeps_disputed_records_and_backups_consistent():
    dsn = os.getenv("AGIX_XAT_TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip("PostgreSQL integration DSN is not configured")
    from agix_xat.v2.memory_lifecycle import MemoryManager

    left = MemoryManager(PostgresMemoryStore(dsn), namespace="postgres-integrity-race")
    right = MemoryManager(PostgresMemoryStore(dsn), namespace="postgres-integrity-race")
    await left.store.backend._ensure_ready()
    await right.store.backend._ensure_ready()
    try:
        await asyncio.gather(
            left.record_fact(
                record_id="fact-left", claim_key="temperature", claim_value="20C",
                content="Temperature is 20 C.", source="left-source", confidence=0.8,
            ),
            right.record_fact(
                record_id="fact-right", claim_key="temperature", claim_value="21C",
                content="Temperature is 21 C.", source="right-source", confidence=0.7,
            ),
        )
        first, second = await asyncio.gather(
            left.store.get("postgres-integrity-race", "fact-left"),
            right.store.get("postgres-integrity-race", "fact-right"),
        )
        assert first.metadata["verification_status"] == "disputed"
        assert second.metadata["verification_status"] == "disputed"
        assert (await left.integrity_check())["passed"] is True
        resolved = await left.resolve_conflict(
            winning_record_id="fact-left", verifier_id="independent-reviewer",
            method="source-cross-check-and-replay",
            evidence_refs=["source://primary", "replay://verified"],
        )
        winner = next(record for record in resolved if record.record_id == "fact-left")
        rejected = next(record for record in resolved if record.record_id == "fact-right")
        assert winner.metadata["verification_status"] == "verified"
        assert rejected.metadata["verification_status"] == "rejected"
        assert (await right.integrity_check())["passed"] is True
    finally:
        await left.store.backend.close()
        await right.store.backend.close()

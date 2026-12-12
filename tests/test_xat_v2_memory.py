from datetime import datetime, timedelta, timezone

import pytest

from agix_xat.v2.contracts import MemoryKind, MemoryQuery, MemoryRecord
from agix_xat.v2.memory import SQLiteMemoryStore


def record(record_id, namespace="alpha", content="A durable fact", **kwargs):
    return MemoryRecord(record_id,namespace,kwargs.get("kind",MemoryKind.SEMANTIC),content,{"source":"unit-test"},datetime.now(timezone.utc),kwargs.get("confidence",0.9),kwargs.get("expires_at"),{"tag":"test"})


@pytest.mark.asyncio
async def test_memory_survives_store_recreation(tmp_path):
    path=tmp_path/"persistent.sqlite3"
    await SQLiteMemoryStore(path).put(record("r1"))
    loaded=await SQLiteMemoryStore(path).get("alpha","r1")
    assert loaded is not None and loaded.content=="A durable fact"
    assert loaded.provenance["source"]=="unit-test"


@pytest.mark.asyncio
async def test_memory_is_namespace_isolated(tmp_path):
    store=SQLiteMemoryStore(tmp_path/"memory.db")
    await store.put(record("same-id","alpha","alpha secret"))
    await store.put(record("same-id","beta","beta record"))
    assert (await store.get("alpha","same-id")).content=="alpha secret"
    assert (await store.get("beta","same-id")).content=="beta record"
    assert await store.get("gamma","same-id") is None
    assert [x.record_id for x in await store.search(MemoryQuery("alpha","secret"))]==["same-id"]


@pytest.mark.asyncio
async def test_memory_filters_kind_confidence_and_expiry(tmp_path):
    store=SQLiteMemoryStore(tmp_path/"memory.db")
    await store.put(record("semantic",kind=MemoryKind.SEMANTIC,confidence=0.9))
    await store.put(record("episodic",kind=MemoryKind.EPISODIC,confidence=0.4))
    await store.put(record("expired",expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)))
    results=await store.search(MemoryQuery("alpha","",[MemoryKind.SEMANTIC],10,0.8))
    assert [x.record_id for x in results]==["semantic"]
    assert await store.get("alpha","expired") is None


@pytest.mark.asyncio
async def test_memory_upsert_and_validation(tmp_path):
    store=SQLiteMemoryStore(tmp_path/"memory.db")
    await store.put(record("r1",content="old"))
    await store.put(record("r1",content="new"))
    assert (await store.get("alpha","r1")).content=="new"
    with pytest.raises(ValueError): await store.put(record("bad",confidence=1.5))
    with pytest.raises(ValueError): await store.search(MemoryQuery("alpha","",limit=0))

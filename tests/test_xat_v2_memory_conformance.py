"""Identical MemoryStore conformance tests for both durable implementations."""
from datetime import datetime,timedelta,timezone
import pytest
from agix_xat.v2.contracts import MemoryKind,MemoryQuery,MemoryRecord,MemoryStore
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.json_memory import JsonFileMemoryStore

def rec(rid,ns="space-a",content="shared durable knowledge",**kw):
    return MemoryRecord(rid,ns,kw.get("kind",MemoryKind.SEMANTIC),content,{"source":"conformance"},datetime.now(timezone.utc),kw.get("confidence",0.8),kw.get("expires_at"),{"suite":"shared"})

@pytest.fixture(params=["sqlite","json"])
def store(request,tmp_path):
    obj=SQLiteMemoryStore(tmp_path/"memory.sqlite3") if request.param=="sqlite" else JsonFileMemoryStore(tmp_path/"memory.json")
    assert isinstance(obj,MemoryStore)
    return obj

@pytest.mark.asyncio
async def test_put_get_provenance_roundtrip(store):
    item=rec("r1"); assert await store.put(item)=="r1"
    loaded=await store.get("space-a","r1"); assert loaded==item and loaded.provenance["source"]=="conformance"

@pytest.mark.asyncio
async def test_namespace_isolation_and_duplicate_ids(store):
    await store.put(rec("same","space-a","alpha")); await store.put(rec("same","space-b","beta"))
    assert (await store.get("space-a","same")).content=="alpha"
    assert (await store.get("space-b","same")).content=="beta"
    assert await store.get("space-c","same") is None

@pytest.mark.asyncio
async def test_kind_confidence_text_and_expiry_filters(store):
    await store.put(rec("s",content="market evidence",confidence=.9))
    await store.put(rec("e",content="market event",kind=MemoryKind.EPISODIC,confidence=.4))
    await store.put(rec("old",expires_at=datetime.now(timezone.utc)-timedelta(seconds=2)))
    got=await store.search(MemoryQuery("space-a","market",[MemoryKind.SEMANTIC],10,.8))
    assert [x.record_id for x in got]==["s"]

@pytest.mark.asyncio
async def test_restart_recovery_and_upsert(store,tmp_path):
    await store.put(rec("r1",content="before restart"))
    fresh = (SQLiteMemoryStore(tmp_path/"memory.sqlite3") if isinstance(store, SQLiteMemoryStore) else JsonFileMemoryStore(tmp_path/"memory.json"))
    assert (await fresh.get("space-a","r1")).content=="before restart"
    await fresh.put(rec("r1",content="after update"))
    assert (await fresh.get("space-a","r1")).content=="after update"

@pytest.mark.asyncio
async def test_expired_record_hidden_by_get(store):
    await store.put(rec("old",expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)))
    assert await store.get("space-a","old") is None

@pytest.mark.asyncio
async def test_invalid_limit_rejected(store):
    with pytest.raises(ValueError): await store.search(MemoryQuery("space-a","",limit=0))

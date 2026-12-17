"""Atomic JSON-file MemoryStore for portable, modest single-process workloads."""
from __future__ import annotations
import asyncio, json, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence
from .contracts import MemoryKind, MemoryQuery, MemoryRecord

class JsonFileMemoryStore:
    """Durable atomic-replace JSON backend; use SQLite for concurrent writers."""

    consistency_model = "single_process_atomic_replace"
    def __init__(self, path: str | Path):
        self.path=Path(path).expanduser().resolve(); self.path.parent.mkdir(parents=True,exist_ok=True); self._lock=asyncio.Lock()
    def _load(self):
        if not self.path.exists(): return {"version":1,"records":{}}
        try: data=json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError) as exc: raise RuntimeError("memory file unreadable") from exc
        if data.get("version")!=1 or not isinstance(data.get("records"),dict): raise RuntimeError("unsupported or malformed memory file")
        return data
    def _save(self,data):
        fd,tmp=tempfile.mkstemp(prefix=self.path.name+".",dir=self.path.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                json.dump(data,f,ensure_ascii=False,sort_keys=True,separators=(",",":")); f.flush(); os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    @staticmethod
    def _key(ns,rid): return json.dumps([ns,rid],ensure_ascii=False,separators=(",",":"))
    @staticmethod
    def _dump(r):
        return {"record_id":r.record_id,"namespace":r.namespace,"kind":r.kind.value,"content":r.content,"provenance":dict(r.provenance),"created_at":r.created_at.isoformat(),"confidence":r.confidence,"expires_at":r.expires_at.isoformat() if r.expires_at else None,"metadata":dict(r.metadata)}
    @staticmethod
    def _record(d):
        return MemoryRecord(d["record_id"],d["namespace"],MemoryKind(d["kind"]),d["content"],d["provenance"],datetime.fromisoformat(d["created_at"]),d.get("confidence"),datetime.fromisoformat(d["expires_at"]) if d.get("expires_at") else None,d.get("metadata",{}))
    @staticmethod
    def _validate(r):
        if not r.namespace.strip() or not r.record_id.strip(): raise ValueError("namespace and record_id must be non-empty")
        if r.confidence is not None and not 0<=r.confidence<=1: raise ValueError("confidence must be between 0 and 1")
        for dt in (r.created_at,r.expires_at):
            if dt is not None and (dt.tzinfo is None or dt.utcoffset() is None): raise ValueError("timestamps must be timezone-aware")
    async def put(self,record:MemoryRecord)->str:
        self._validate(record)
        async with self._lock:
            data=await asyncio.to_thread(self._load); data["records"][self._key(record.namespace,record.record_id)]=self._dump(record); await asyncio.to_thread(self._save,data)
        return record.record_id
    async def get(self,namespace:str,record_id:str)->MemoryRecord|None:
        async with self._lock: data=await asyncio.to_thread(self._load)
        raw=data["records"].get(self._key(namespace,record_id))
        if raw is None:return None
        r=self._record(raw)
        return None if r.expires_at and r.expires_at<=datetime.now(timezone.utc) else r
    async def search(self,query:MemoryQuery)->Sequence[MemoryRecord]:
        if query.limit<1: raise ValueError("limit must be at least 1")
        if query.min_confidence is not None and not 0<=query.min_confidence<=1: raise ValueError("min_confidence must be between 0 and 1")
        async with self._lock: data=await asyncio.to_thread(self._load)
        now=datetime.now(timezone.utc); kinds=set(query.kinds); needle=query.text.casefold().strip(); out=[]
        for raw in data["records"].values():
            r=self._record(raw)
            if r.namespace!=query.namespace or (kinds and r.kind not in kinds): continue
            if query.min_confidence is not None and (r.confidence is None or r.confidence<query.min_confidence): continue
            if r.expires_at and r.expires_at<=now: continue
            if needle and needle not in r.content.casefold(): continue
            out.append(r)
        out.sort(key=lambda r:r.created_at,reverse=True); return out[:query.limit]

    async def delete(self,namespace:str,record_id:str)->bool:
        """Explicitly forget one record in exactly one namespace."""
        async with self._lock:
            data=await asyncio.to_thread(self._load)
            key=self._key(namespace,record_id)
            existed=key in data["records"]
            data["records"].pop(key,None)
            if existed:
                await asyncio.to_thread(self._save,data)
            return existed

    async def purge_expired(self,namespace:str|None=None)->int:
        """Purge expired records, optionally within one namespace."""
        now=datetime.now(timezone.utc)
        async with self._lock:
            data=await asyncio.to_thread(self._load)
            expired=[]
            for key,raw in data["records"].items():
                if namespace is not None and raw.get("namespace")!=namespace:
                    continue
                expiry=raw.get("expires_at")
                if expiry and datetime.fromisoformat(expiry)<=now:
                    expired.append(key)
            for key in expired:
                data["records"].pop(key,None)
            if expired:
                await asyncio.to_thread(self._save,data)
            return len(expired)


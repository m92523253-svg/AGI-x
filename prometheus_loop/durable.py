"""Crash-resilient, SQLite-backed PROMETHEUS control loop.

Cycles are checkpointed, leases are fenced, errors back off, and operators
can pause/resume it through durable control state. A cycle handler is injected
by deployment; this module never executes model-produced code.
"""
from __future__ import annotations
import argparse, importlib, json, os, signal, sqlite3, threading, time, uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

def _now(): return time.time()
def _json(value): return json.dumps(dict(value), sort_keys=True, separators=(",", ":"), allow_nan=False)

@dataclass(frozen=True)
class CycleLease:
    cycle_id: str
    sequence: int
    owner: str
    token: int
    expires_at: float

class LoopStore:
    """Transactional singleton loop control and append-only cycle/event journal."""
    def __init__(self, database: str | Path):
        self.database=str(database)
        if self.database != ":memory:": Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._lock=threading.RLock()
        self._db=sqlite3.connect(self.database,timeout=30,isolation_level=None,check_same_thread=False)
        self._db.row_factory=sqlite3.Row
        self._db.execute("PRAGMA foreign_keys=ON")
        self._db.execute("PRAGMA busy_timeout=30000")
        self._db.execute("PRAGMA synchronous=FULL")
        if self.database != ":memory:": self._db.execute("PRAGMA journal_mode=WAL")
        self._db.executescript("""
        CREATE TABLE IF NOT EXISTS loop_control(
          singleton INTEGER PRIMARY KEY CHECK(singleton=1), enabled INTEGER NOT NULL,
          next_sequence INTEGER NOT NULL, lease_owner TEXT, lease_token INTEGER NOT NULL,
          lease_until REAL, consecutive_failures INTEGER NOT NULL, updated_at REAL NOT NULL);
        INSERT OR IGNORE INTO loop_control VALUES(1,0,1,NULL,0,NULL,0,0);
        CREATE TABLE IF NOT EXISTS loop_cycles(
          cycle_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL UNIQUE, owner TEXT NOT NULL,
          lease_token INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN
          ('RUNNING','COMPLETED','FAILED','INTERRUPTED')), started_at REAL NOT NULL,
          finished_at REAL, result_json TEXT, error TEXT);
        CREATE TABLE IF NOT EXISTS loop_events(
          event_id INTEGER PRIMARY KEY AUTOINCREMENT, cycle_id TEXT, event_type TEXT NOT NULL,
          payload_json TEXT NOT NULL, created_at REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_loop_cycles_status ON loop_cycles(status,sequence);
        CREATE TRIGGER IF NOT EXISTS loop_events_no_update BEFORE UPDATE ON loop_events
          BEGIN SELECT RAISE(ABORT,'loop event journal is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS loop_events_no_delete BEFORE DELETE ON loop_events
          BEGIN SELECT RAISE(ABORT,'loop event journal is append-only'); END;
        """)
    def close(self):
        with self._lock: self._db.close()
    def _event(self, cycle_id, event_type, payload):
        self._db.execute("INSERT INTO loop_events(cycle_id,event_type,payload_json,created_at) VALUES(?,?,?,?)",
                         (cycle_id,event_type,_json(payload),_now()))
    def resume(self):
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("UPDATE loop_control SET enabled=1,updated_at=? WHERE singleton=1",(_now(),))
            self._event(None,"LOOP_RESUMED",{})
            self._db.commit()
    def pause(self, reason="operator request"):
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("UPDATE loop_control SET enabled=0,updated_at=? WHERE singleton=1",(_now(),))
            self._event(None,"LOOP_PAUSED",{"reason":reason[:500]})
            self._db.commit()
    def status(self):
        with self._lock:
            row=dict(self._db.execute("SELECT * FROM loop_control WHERE singleton=1").fetchone())
            row["enabled"]=bool(row["enabled"])
            row["latest_cycles"]=[dict(r) for r in self._db.execute(
                "SELECT cycle_id,sequence,owner,lease_token,status,started_at,finished_at,error FROM loop_cycles ORDER BY sequence DESC LIMIT 10")]
            return row
    def claim(self, owner, lease_seconds=120.0):
        if not owner or len(owner)>200 or not 5<=lease_seconds<=3600: raise ValueError("invalid worker identity or lease duration")
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            c=self._db.execute("SELECT * FROM loop_control WHERE singleton=1").fetchone()
            now=_now()
            if not c["enabled"]: self._db.commit(); return None
            if c["lease_until"] is not None and c["lease_until"]>now: self._db.commit(); return None
            if c["lease_owner"]:
                self._db.execute("UPDATE loop_cycles SET status='INTERRUPTED',finished_at=?,error=? WHERE status='RUNNING' AND owner=? AND lease_token=?",
                    (now,"worker lease expired; cycle will be replayed",c["lease_owner"],c["lease_token"]))
                self._event(None,"LEASE_EXPIRED",{"previous_owner":c["lease_owner"],"previous_token":c["lease_token"]})
            seq=int(c["next_sequence"]); token=int(c["lease_token"])+1
            cid=str(uuid.uuid4()); expires=now+lease_seconds
            self._db.execute("INSERT INTO loop_cycles(cycle_id,sequence,owner,lease_token,status,started_at) VALUES(?,?,?,?,?,?)",
                             (cid,seq,owner,token,"RUNNING",now))
            self._db.execute("UPDATE loop_control SET next_sequence=?,lease_owner=?,lease_token=?,lease_until=?,updated_at=? WHERE singleton=1",
                             (seq+1,owner,token,expires,now))
            self._event(cid,"CYCLE_CLAIMED",{"sequence":seq,"owner":owner,"token":token})
            self._db.commit()
            return CycleLease(cid,seq,owner,token,expires)
    def heartbeat(self, lease, lease_seconds=120.0):
        if not 5<=lease_seconds<=3600: raise ValueError("lease duration must be between 5 and 3600 seconds")
        now=_now()
        with self._lock:
            changed=self._db.execute("UPDATE loop_control SET lease_until=?,updated_at=? WHERE singleton=1 AND enabled=1 AND lease_owner=? AND lease_token=?",
                (now+lease_seconds,now,lease.owner,lease.token)).rowcount
            return changed==1
    def finish(self, lease, *, result=None, error=None):
        if (result is None)==(error is None): raise ValueError("provide exactly one of result or error")
        raw=_json(result) if result is not None else None; now=_now()
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            c=self._db.execute("SELECT * FROM loop_control WHERE singleton=1").fetchone()
            if c["lease_owner"]!=lease.owner or c["lease_token"]!=lease.token:
                self._event(lease.cycle_id,"STALE_CYCLE_RESULT_REJECTED",{"owner":lease.owner,"token":lease.token})
                self._db.commit(); return False
            status="COMPLETED" if error is None else "FAILED"
            changed=self._db.execute("UPDATE loop_cycles SET status=?,finished_at=?,result_json=?,error=? WHERE cycle_id=? AND status='RUNNING' AND lease_token=?",
                (status,now,raw,error[:2000] if error else None,lease.cycle_id,lease.token)).rowcount
            if changed!=1: self._db.rollback(); return False
            failures=0 if error is None else int(c["consecutive_failures"])+1
            self._db.execute("UPDATE loop_control SET lease_owner=NULL,lease_until=NULL,consecutive_failures=?,updated_at=? WHERE singleton=1 AND lease_token=?",
                (failures,now,lease.token))
            self._event(lease.cycle_id,"CYCLE_"+status,{"sequence":lease.sequence,"error":error[:1000] if error else None})
            self._db.commit(); return True
    def events(self,limit=100):
        if not 1<=limit<=1000: raise ValueError("event limit must be 1..1000")
        with self._lock:
            return [dict(r) for r in self._db.execute("SELECT * FROM loop_events ORDER BY event_id DESC LIMIT ?",(limit,))]

def run_forever(store, handler: Callable[[CycleLease],Mapping[str,Any]], *, owner=None,
                lease_seconds=120.0,idle_seconds=2.0,max_cycles=None,stop_event=None):
    """Run until durable pause or process signal; recover errors with bounded backoff."""
    if not .1<=idle_seconds<=60: raise ValueError("idle_seconds must be between 0.1 and 60")
    if max_cycles is not None and max_cycles<1: raise ValueError("max_cycles must be positive")
    owner=owner or f"worker-{uuid.uuid4()}"; stop_event=stop_event or threading.Event(); completed=0
    while not stop_event.is_set():
        lease=store.claim(owner,lease_seconds)
        if lease is None:
            if not store.status()["enabled"]: break
            stop_event.wait(idle_seconds); continue
        heartbeat_stop=threading.Event()
        lease_lost=threading.Event()
        def keep_lease_alive():
            interval=max(1.0,lease_seconds/3.0)
            while not heartbeat_stop.wait(interval):
                if not store.heartbeat(lease,lease_seconds):
                    lease_lost.set()
                    return
        heartbeat_thread=threading.Thread(target=keep_lease_alive,name="prometheus-lease-heartbeat",daemon=True)
        heartbeat_thread.start()
        try:
            result=handler(lease)
            if lease_lost.is_set(): raise RuntimeError("cycle lease was lost; result will not be committed")
            if not isinstance(result,Mapping): raise TypeError("cycle handler must return a mapping")
            if not store.finish(lease,result=result): raise RuntimeError("cycle lease was fenced before result commit")
            completed+=1
            if max_cycles is not None and completed>=max_cycles: break
        except Exception as exc:
            store.finish(lease,error=f"{type(exc).__name__}: {exc}")
            failures=store.status()["consecutive_failures"]
            stop_event.wait(min(300.0,idle_seconds*(2**min(failures,8))))
        finally:
            heartbeat_stop.set()
            heartbeat_thread.join(timeout=2.0)
    return completed

def _load_handler(spec):
    if ":" not in spec: raise ValueError("executor must use module:function syntax")
    mod,name=spec.split(":",1)
    if not mod.startswith("prometheus_"): raise ValueError("executor module must be within a PROMETHEUS package")
    fn=getattr(importlib.import_module(mod),name)
    if not callable(fn): raise TypeError("configured executor is not callable")
    return fn

def main():
    p=argparse.ArgumentParser(description="Durable PROMETHEUS research-loop supervisor")
    p.add_argument("command",choices=("run","pause","resume","status","events"))
    p.add_argument("--db",default=os.getenv("PROMETHEUS_LOOP_DB","data/prometheus-loop.sqlite3"))
    p.add_argument("--executor",default=os.getenv("PROMETHEUS_LOOP_EXECUTOR",""))
    p.add_argument("--lease-seconds",type=float,default=120)
    p.add_argument("--idle-seconds",type=float,default=2)
    p.add_argument("--max-cycles",type=int,default=None)
    a=p.parse_args(); store=LoopStore(a.db)
    try:
        if a.command=="pause": store.pause()
        elif a.command=="resume": store.resume()
        elif a.command=="status": print(json.dumps(store.status(),indent=2))
        elif a.command=="events": print(json.dumps(store.events(),indent=2))
        else:
            if not a.executor: p.error("run requires PROMETHEUS_LOOP_EXECUTOR=prometheus_package:handler")
            handler=_load_handler(a.executor); stop=threading.Event()
            for sig in (signal.SIGINT,signal.SIGTERM): signal.signal(sig,lambda *_:stop.set())
            run_forever(store,handler,lease_seconds=a.lease_seconds,idle_seconds=a.idle_seconds,
                        max_cycles=a.max_cycles,stop_event=stop)
    finally: store.close()
    return 0

if __name__=="__main__": raise SystemExit(main())

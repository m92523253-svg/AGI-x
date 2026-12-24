import sqlite3, threading, time
import pytest
from prometheus_loop.durable import LoopStore, run_forever

def test_pause_resume_persists_across_restart(tmp_path):
    path=tmp_path/"loop.sqlite3"; s=LoopStore(path)
    assert s.claim("worker") is None
    s.resume(); lease=s.claim("worker"); assert lease is not None
    assert s.finish(lease,result={"evidence":"test"}); s.close()
    s=LoopStore(path); assert s.status()["enabled"] is True
    assert s.status()["next_sequence"]==2
    assert s.claim("worker-2") is not None
    s.pause("maintenance"); assert s.claim("worker-3") is None; s.close()

def test_only_one_worker_claims_active_lease(tmp_path):
    s=LoopStore(tmp_path/"leases.sqlite3"); s.resume()
    lease=s.claim("worker-a",30); assert lease is not None
    assert s.claim("worker-b",30) is None
    assert s.finish(lease,result={"ok":True})
    assert s.claim("worker-b",30) is not None; s.close()

def test_expired_worker_is_fenced_and_late_result_rejected(tmp_path):
    s=LoopStore(tmp_path/"fence.sqlite3"); s.resume()
    first=s.claim("slow",5); assert first is not None
    s._db.execute("UPDATE loop_control SET lease_until=?",(time.time()-1,))
    second=s.claim("replacement",30); assert second is not None and second.token>first.token
    assert not s.finish(first,result={"stale":True})
    assert s.finish(second,result={"fresh":True})
    assert any(e["event_type"]=="STALE_CYCLE_RESULT_REJECTED" for e in s.events()); s.close()

def test_runner_retries_transient_error_and_advances(tmp_path):
    s=LoopStore(tmp_path/"retry.sqlite3"); s.resume(); calls=[]
    def handler(lease):
        calls.append(lease.sequence)
        if len(calls)==1: raise RuntimeError("transient")
        return {"sequence":lease.sequence}
    assert run_forever(s,handler,idle_seconds=.1,max_cycles=1)==1
    assert calls==[1,2] and s.status()["consecutive_failures"]==0
    assert [e["status"] for e in s.status()["latest_cycles"]]==["COMPLETED","FAILED"]
    s.close()

def test_event_journal_is_append_only(tmp_path):
    s=LoopStore(tmp_path/"events.sqlite3"); s.resume()
    with pytest.raises(sqlite3.IntegrityError,match="append-only"):
        s._db.execute("UPDATE loop_events SET event_type='forged'")
    s.close()

def test_runner_continues_until_explicit_pause(tmp_path):
    s=LoopStore(tmp_path/"pause.sqlite3"); s.resume(); calls=[]
    def handler(lease):
        calls.append(lease.sequence)
        if len(calls)==3: s.pause("test pause")
        return {"sequence":lease.sequence}
    assert run_forever(s,handler,idle_seconds=.1)==3
    assert s.status()["enabled"] is False; s.close()

def test_heartbeat_renews_only_current_worker_lease(tmp_path):
    s=LoopStore(tmp_path/"heartbeat.sqlite3")
    s.resume()
    lease=s.claim("worker-a",5)
    assert lease is not None
    assert s.heartbeat(lease,30)
    assert s.claim("worker-b",5) is None
    stale=type(lease)(lease.cycle_id,lease.sequence,lease.owner,lease.token-1,lease.expires_at)
    assert not s.heartbeat(stale,30)
    s.close()

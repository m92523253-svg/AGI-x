from prometheus_rsi.swarm import ROLE_INSTRUCTIONS, run_specialist_swarm
from prometheus_rsi.engine import CycleMemory

class FakeLLM:
    def generate_json(self, system, prompt):
        role=system.split("role ",1)[1].split(".",1)[0]
        if role=="falsifier":
            raise RuntimeError("simulated model timeout")
        return {"findings":[f"{role} finding"],"hypothesis":f"{role} hypothesis",
                "target_paths":[],"falsification_test":"run a regression",
                "risks":[],"evidence_refs":[],"confidence_basis":"static context only"}

def test_fifteen_specialist_roles_run_with_failure_isolation():
    result=run_specialist_swarm(FakeLLM(),"===== FILE: prometheus_math/exact.py =====\nexact math","abc123",max_workers=3)
    assert result["roles_total"]==15
    assert result["roles_completed"]==14
    assert result["status"]=="FAILED"
    assert "falsifier" in result["failures"]
    assert all(role in result["summary"] for role in ROLE_INSTRUCTIONS)
    assert result["outputs"]["transfer"]["hypothesis"]=="transfer hypothesis"

def test_cycle_memory_persists_role_reports_and_failures(tmp_path):
    memory=CycleMemory(tmp_path/"cycles.sqlite3")
    result=run_specialist_swarm(FakeLLM(),"source context","sha-1",max_workers=2)
    memory.record_swarm(base_sha="sha-1",reports=result)
    rows=memory.swarm_reports("sha-1")
    assert len(rows)==15
    assert sum(row["failure"] is not None for row in rows)==1
    assert all(row["base_sha"]=="sha-1" for row in rows)
    memory.db.close()

def test_cycle_memory_prunes_old_raw_reports_but_keeps_latest_cycle(tmp_path):
    memory=CycleMemory(tmp_path/"retention.sqlite3",max_swarm_rows=15)
    first=run_specialist_swarm(FakeLLM(),"source context","sha-1",max_workers=2)
    second=run_specialist_swarm(FakeLLM(),"source context","sha-2",max_workers=2)
    memory.record_swarm(base_sha="sha-1",reports=first)
    memory.record_swarm(base_sha="sha-2",reports=second)
    assert memory.swarm_reports("sha-1")==[]
    assert len(memory.swarm_reports("sha-2"))==15
    memory.db.close()

from pathlib import Path
from prometheus_loop.durable import CycleLease
import prometheus_rsi.durable_executor as adapter

class FakeMemory:
    def __init__(self): self.db=self
    def close(self): self.closed=True

class FakeEngine:
    def __init__(self,repo,state,model,endpoint):
        self.memory=FakeMemory()
        self.args=(repo,state,model,endpoint)
    def cycle(self):
        return {"status":"no_patch","base_sha":"abc123","hypothesis":"no safe patch"}

def test_durable_executor_adapts_rsi_cycle(monkeypatch,tmp_path):
    monkeypatch.setattr(adapter,"RepositoryRSI",FakeEngine)
    monkeypatch.setenv("PROMETHEUS_RSI_REPO",str(tmp_path))
    monkeypatch.setenv("PROMETHEUS_RSI_STATE_DIR",str(tmp_path/"state"))
    lease=CycleLease("cycle-1",7,"worker",4,9999999999.0)
    result=adapter.run_cycle(lease)
    assert result["loop_cycle_id"]=="cycle-1"
    assert result["loop_sequence"]==7
    assert result["rsi_status"]=="no_patch"
    assert result["base_sha"]=="abc123"

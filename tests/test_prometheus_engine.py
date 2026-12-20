import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from prometheus_engine import app as engine
def test_session_evidence_and_no_self_verification():
 with tempfile.TemporaryDirectory() as d:
  engine.DB=Path(d)/"t.sqlite3";c=TestClient(engine.app)
  assert c.get("/health").status_code==200
  s=c.post("/sessions",json={"title":"test","objective":"test objective"});sid=s.json()["id"]
  e=c.post(f"/sessions/{sid}/evidence",json={"kind":"HYPOTHESIS","claim":"A testable claim","confidence":"VERIFIED","verification_status":"VERIFIED"})
  assert e.status_code==200
  assert e.json()["confidence"]=="HIGH"
  assert e.json()["verification_status"]=="UNVERIFIED"
  assert c.get(f"/sessions/{sid}/evidence").json()[0]["kind"]=="HYPOTHESIS"

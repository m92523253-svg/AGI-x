import tempfile
from pathlib import Path
import sys\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))\nimport prometheus_engine.app as engine
from fastapi.testclient import TestClient

def test_session_evidence_and_no_self_verification():
    with tempfile.TemporaryDirectory() as d:
        engine.DB = Path(d) / "test.sqlite3"
        client = TestClient(engine.app)
        assert client.get("/health").status_code == 200
        session = client.post("/sessions", json={"title":"test","objective":"test objective"})
        assert session.status_code == 200
        sid = session.json()["id"]
        result = client.post(f"/sessions/{sid}/evidence", json={"kind":"HYPOTHESIS","claim":"A testable claim","confidence":"VERIFIED","verification_status":"VERIFIED"})
        assert result.status_code == 200
        assert result.json()["confidence"] == "HIGH"
        assert result.json()["verification_status"] == "UNVERIFIED"
        assert client.get(f"/sessions/{sid}/evidence").json()[0]["kind"] == "HYPOTHESIS"

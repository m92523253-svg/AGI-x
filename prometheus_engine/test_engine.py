from fastapi.testclient import TestClient

import prometheus_engine.app as engine


def test_health_sessions_evidence_and_no_self_verification(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = TestClient(engine.app)
    assert client.get("/health").status_code == 200
    session = client.post("/sessions", json={"title": "test", "objective": "test objective"})
    assert session.status_code == 201
    sid = session.json()["id"]
    result = client.post(f"/sessions/{sid}/evidence", json={
        "kind": "HYPOTHESIS", "claim": "A testable claim",
        "confidence": "HIGH", "provenance": {"test": "unit"},
    })
    assert result.status_code == 201
    assert result.json()["verification_status"] == "UNVERIFIED"
    assert client.get(f"/sessions/{sid}/evidence").json()[0]["kind"] == "HYPOTHESIS"


def test_research_requires_configured_provider(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    monkeypatch.setattr(engine, "MODEL_ENDPOINT", "")
    monkeypatch.setattr(engine, "MODEL_NAME", "")
    response = TestClient(engine.app).post("/ask", json={"prompt": "Explain a theorem"})
    assert response.status_code == 503


def test_csg_versions_are_immutable_and_lifecycle_is_ordered(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = TestClient(engine.app)
    payload = {
        "genome_id": "CSG-TEST-001", "version": 1, "name": "Test",
        "domain": "logic", "description": "A test mechanism",
        "procedure": [{"step": "check premise"}],
    }
    created = client.post("/csg", json=payload)
    assert created.status_code == 201
    assert client.post("/csg", json=payload).status_code == 409
    assert client.post("/csg/CSG-TEST-001/1/transition?target=VERIFIED").status_code == 409
    for stage in ["COMPILED", "TESTED", "VERIFIED", "STORED", "REUSED"]:
        response = client.post(f"/csg/CSG-TEST-001/1/transition?target={stage}")
        assert response.status_code == 200
    assert client.get("/csg/CSG-TEST-001/1").json()["status"] == "REUSED"


def test_csg_rejects_non_independent_verification(tmp_path, monkeypatch):\n    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")\n    engine.init_db()\n    client = TestClient(engine.app)\n    payload = {"genome_id": "CSG-TEST-002", "version": 1, "name": "Test", "domain": "logic", "description": "Test"}\n    assert client.post("/csg", json=payload).status_code == 201\n    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")\n    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"trusted-reviewer"})\n    response = client.post("/csg/CSG-TEST-002/1/verification", headers={"Authorization": "Bearer test-secret"}, json={\n        "verifier_id": "generator", "evidence_digest": "b" * 64,\n        "tests_passed": True,\n    })\n    assert response.status_code == 403\n\n\ndef test_session_history_is_persistent(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = TestClient(engine.app)
    sid = client.post("/sessions", json={"title": "history", "objective": "remember"}).json()["id"]
    with engine.connect() as c:
        c.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",
                  ("m1", sid, "user", "hello", None, "2026-01-01T00:00:00+00:00"))
    assert client.get(f"/sessions/{sid}/messages").json()[0]["content"] == "hello"

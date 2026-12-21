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
    assert client.post("/csg", json=payload).status_code == 201
    assert client.post("/csg", json=payload).status_code == 409
    for stage in ["COMPILED", "TESTED"]:
        assert client.post(f"/csg/CSG-TEST-001/1/transition?target={stage}").status_code == 200
    assert client.post("/csg/CSG-TEST-001/1/transition?target=VERIFIED").status_code == 409
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"independent-test-verifier"})
    proof = client.post(
        "/csg/CSG-TEST-001/1/verification",
        headers={"Authorization": "Bearer test-secret"},
        json={"verifier_id": "independent-test-verifier", "evidence_digest": "a" * 64, "tests_passed": True},
    )
    assert proof.status_code == 201
    for stage in ["VERIFIED", "STORED", "REUSED"]:
        assert client.post(f"/csg/CSG-TEST-001/1/transition?target={stage}").status_code == 200
    assert client.get("/csg/CSG-TEST-001/1").json()["status"] == "REUSED"


def test_csg_rejects_untrusted_verifier(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = TestClient(engine.app)
    payload = {"genome_id": "CSG-TEST-002", "version": 1, "name": "Test", "domain": "logic", "description": "Test"}
    assert client.post("/csg", json=payload).status_code == 201
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"trusted-reviewer"})
    response = client.post(
        "/csg/CSG-TEST-002/1/verification",
        headers={"Authorization": "Bearer test-secret"},
        json={"verifier_id": "generator", "evidence_digest": "b" * 64, "tests_passed": True},
    )
    assert response.status_code == 403



def test_failed_verification_is_preserved_and_cannot_promote(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = TestClient(engine.app)
    payload = {"genome_id": "CSG-TEST-003", "version": 1, "name": "Test", "domain": "logic", "description": "Test"}
    assert client.post("/csg", json=payload).status_code == 201
    assert client.post("/csg/CSG-TEST-003/1/transition?target=COMPILED").status_code == 200
    assert client.post("/csg/CSG-TEST-003/1/transition?target=TESTED").status_code == 200
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"independent-reviewer"})
    result = client.post(
        "/csg/CSG-TEST-003/1/verification",
        headers={"Authorization": "Bearer test-secret"},
        json={"verifier_id": "independent-reviewer", "evidence_digest": "c" * 64, "tests_passed": False},
    )
    assert result.status_code == 201
    assert result.json()["tests_passed"] is False
    assert client.post("/csg/CSG-TEST-003/1/transition?target=VERIFIED").status_code == 409

def test_session_history_is_persistent(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = TestClient(engine.app)
    sid = client.post("/sessions", json={"title": "history", "objective": "remember"}).json()["id"]
    with engine.connect() as c:
        c.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",
                  ("m1", sid, "user", "hello", None, "2026-01-01T00:00:00+00:00"))
    assert client.get(f"/sessions/{sid}/messages").json()[0]["content"] == "hello"

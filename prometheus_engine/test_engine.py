from fastapi.testclient import TestClient

import prometheus_engine.app as engine


def authorized_client(monkeypatch):
    monkeypatch.setattr(engine, "ACCESS_TOKEN", "test-access-token")
    return TestClient(
        engine.app,
        headers={"Authorization": "Bearer test-access-token"},
    )


def test_missing_api_access_token_is_rejected(monkeypatch):
    monkeypatch.setattr(engine, "ACCESS_TOKEN", "test-access-token")
    response = TestClient(engine.app).post(
        "/sessions", json={"title": "blocked", "objective": "no credentials"}
    )
    assert response.status_code == 401


def test_health_sessions_evidence_and_no_self_verification(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = authorized_client(monkeypatch)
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
    client = authorized_client(monkeypatch)
    response = client.post("/ask", json={"prompt": "Explain a theorem"})
    assert response.status_code == 503


def test_csg_versions_are_immutable_and_lifecycle_is_ordered(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = authorized_client(monkeypatch)
    payload = {
        "genome_id": "CSG-TEST-001", "version": 1, "name": "Test",
        "domain": "logic", "description": "A test mechanism",
        "procedure": [{"step": "check premise"}],
    }
    created = client.post("/csg", json=payload)
    assert created.status_code == 201
    genome_digest = created.json()["digest"]
    assert client.post("/csg", json=payload).status_code == 409
    for stage in ["COMPILED", "TESTED"]:
        assert client.post(f"/csg/CSG-TEST-001/1/transition?target={stage}").status_code == 200
    assert client.post("/csg/CSG-TEST-001/1/transition?target=VERIFIED").status_code == 409
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"independent-test-verifier"})
    mismatched = client.post(
        "/csg/CSG-TEST-001/1/verification",
        headers={"X-PROMETHEUS-VERIFIER-TOKEN": "Bearer test-secret"},
        json={"verifier_id": "independent-test-verifier", "genome_digest": "f" * 64, "evidence_digest": "a" * 64, "tests_passed": True},
    )
    assert mismatched.status_code == 409
    proof = client.post(
        "/csg/CSG-TEST-001/1/verification",
        headers={"X-PROMETHEUS-VERIFIER-TOKEN": "Bearer test-secret"},
        json={"verifier_id": "independent-test-verifier", "genome_digest": genome_digest, "evidence_digest": "a" * 64, "tests_passed": True},
    )
    assert proof.status_code == 201
    for stage in ["VERIFIED", "STORED", "REUSED"]:
        assert client.post(f"/csg/CSG-TEST-001/1/transition?target={stage}").status_code == 200
    assert client.get("/csg/CSG-TEST-001/1").json()["status"] == "REUSED"


def test_csg_rejects_untrusted_verifier(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = authorized_client(monkeypatch)
    payload = {"genome_id": "CSG-TEST-002", "version": 1, "name": "Test", "domain": "logic", "description": "Test"}
    created = client.post("/csg", json=payload)
    assert created.status_code == 201
    genome_digest = created.json()["digest"]
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"trusted-reviewer"})
    response = client.post(
        "/csg/CSG-TEST-002/1/verification",
        headers={"X-PROMETHEUS-VERIFIER-TOKEN": "Bearer test-secret"},
        json={"verifier_id": "generator", "genome_digest": genome_digest, "evidence_digest": "b" * 64, "tests_passed": True},
    )
    assert response.status_code == 403


def test_failed_verification_is_preserved_and_cannot_promote(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = authorized_client(monkeypatch)
    payload = {"genome_id": "CSG-TEST-003", "version": 1, "name": "Test", "domain": "logic", "description": "Test"}
    created = client.post("/csg", json=payload)
    assert created.status_code == 201
    genome_digest = created.json()["digest"]
    assert client.post("/csg/CSG-TEST-003/1/transition?target=COMPILED").status_code == 200
    assert client.post("/csg/CSG-TEST-003/1/transition?target=TESTED").status_code == 200
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "test-secret")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"independent-reviewer"})
    result = client.post(
        "/csg/CSG-TEST-003/1/verification",
        headers={"X-PROMETHEUS-VERIFIER-TOKEN": "Bearer test-secret"},
        json={"verifier_id": "independent-reviewer", "genome_digest": genome_digest, "evidence_digest": "c" * 64, "tests_passed": False},
    )
    assert result.status_code == 201
    assert result.json()["tests_passed"] is False
    assert client.post("/csg/CSG-TEST-003/1/transition?target=VERIFIED").status_code == 409


def test_research_request_uses_provider_contract_and_persists_history(tmp_path, monkeypatch):
    import json

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps({
                "choices": [{"message": {"content": "A model-generated test answer."}}]
            }).encode()

    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    monkeypatch.setattr(engine, "MODEL_ENDPOINT", "http://model.test/v1/chat/completions")
    monkeypatch.setattr(engine, "MODEL_NAME", "test-model")
    monkeypatch.setattr(engine, "urlopen", lambda request, timeout: FakeResponse())
    engine.init_db()
    client = authorized_client(monkeypatch)
    sid = client.post("/sessions", json={"title": "provider test", "objective": "test request"}).json()["id"]
    response = client.post("/api/v1/research", json={"prompt": "Investigate a test claim", "session_id": sid})
    assert response.status_code == 200
    assert response.json()["answer"] == "A model-generated test answer."
    assert response.json()["evidence_status"] == "MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED"
    history = client.get(f"/sessions/{sid}/messages").json()
    assert [message["role"] for message in history] == ["user", "assistant"]


def test_session_history_is_persistent(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    engine.init_db()
    client = authorized_client(monkeypatch)
    sid = client.post("/sessions", json={"title": "history", "objective": "remember"}).json()["id"]
    with engine.connect() as c:
        c.execute(
            "INSERT INTO messages VALUES(?,?,?,?,?,?)",
            ("m1", sid, "user", "hello", None, "2026-01-01T00:00:00+00:00"),
        )
    assert client.get(f"/sessions/{sid}/messages").json()[0]["content"] == "hello"

def test_deterministic_math_endpoint_runs_without_model(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "math-api.sqlite3")
    monkeypatch.setenv("PROMETHEUS_MODEL_MODE", "disabled")
    client = authorized_client(monkeypatch)
    capabilities = client.get("/compute/capabilities")
    assert capabilities.status_code == 200
    assert "rational.add" in capabilities.json()["capabilities"]
    response = client.post("/compute", json={
        "task_type": "rational.add", "payload": {"a": "1/3", "b": "1/6"}
    })
    assert response.status_code == 200
    assert response.json()["value"] == {"numerator": 1, "denominator": 2}
    assert response.json()["engine"] == "deterministic"
    assert response.json()["evidence"] == "COMPUTED"
    assert response.json()["provider_used"] is False


def test_deterministic_math_endpoint_never_falls_back_to_model(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "math-api.sqlite3")
    monkeypatch.setenv("PROMETHEUS_MODEL_MODE", "disabled")
    monkeypatch.setattr(engine, "call_model", lambda *args: (_ for _ in ()).throw(AssertionError("model called")))
    client = authorized_client(monkeypatch)
    response = client.post("/compute", json={"task_type": "unknown", "payload": {}})
    assert response.status_code == 422


def test_deterministic_math_endpoint_validates_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "math-api.sqlite3")
    monkeypatch.setenv("PROMETHEUS_MODEL_MODE", "disabled")
    client = authorized_client(monkeypatch)
    zero = client.post("/compute", json={
        "task_type": "rational.divide", "payload": {"a": 1, "b": 0}
    })
    assert zero.status_code == 422
    float_input = client.post("/compute", json={
        "task_type": "rational.add", "payload": {"a": 0.1, "b": 1}
    })
    assert float_input.status_code == 422


def test_deterministic_math_endpoint_linear_algebra(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "math-api.sqlite3")
    monkeypatch.setenv("PROMETHEUS_MODEL_MODE", "disabled")
    client = authorized_client(monkeypatch)
    response = client.post("/compute", json={
        "task_type": "linear.solve",
        "payload": {"matrix": [[2, 1], [1, -1]], "rhs": [5, 1]},
    })
    assert response.status_code == 200
    assert response.json()["value"] == [
        {"numerator": 2, "denominator": 1},
        {"numerator": 1, "denominator": 1},
    ]


def test_deterministic_math_endpoint_requires_authentication():
    response = TestClient(engine.app).post("/compute", json={
        "task_type": "rational.add", "payload": {"a": 1, "b": 2}
    })
    assert response.status_code == 401

def test_deterministic_math_endpoint_enforces_resource_bounds(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "math-api.sqlite3")
    monkeypatch.setenv("PROMETHEUS_MODEL_MODE", "disabled")
    client = authorized_client(monkeypatch)
    huge_integer = client.post("/compute", json={
        "task_type": "rational.add", "payload": {"a": 1 << 5000, "b": 1}
    })
    assert huge_integer.status_code == 422
    excessive_polynomial = client.post("/compute", json={
        "task_type": "polynomial.evaluate",
        "payload": {"coefficients": [1] * 257, "x": 2},
    })
    assert excessive_polynomial.status_code == 422
    boolean_input = client.post("/compute", json={
        "task_type": "rational.add", "payload": {"a": True, "b": 1}
    })
    assert boolean_input.status_code == 422

import importlib

import pytest
from fastapi.testclient import TestClient

engine = importlib.import_module("prometheus_engine.app")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "DB", tmp_path / "prometheus-test.sqlite3")
    monkeypatch.setattr(engine, "API_TOKEN", "client-test-token")
    monkeypatch.setattr(engine, "MODEL_ENDPOINT", "https://model.example/v1/chat/completions")
    monkeypatch.setattr(engine, "MODEL_NAME", "test-model")
    monkeypatch.setattr(engine, "MODEL_API_KEY", "")
    monkeypatch.setattr(engine, "VERIFIER_TOKEN", "verifier-test-token")
    monkeypatch.setattr(engine, "TRUSTED_VERIFIERS", {"independent-ci-verifier"})
    with TestClient(engine.app) as test_client:
        yield test_client


@pytest.fixture
def auth():
    return {"Authorization": "Bearer client-test-token"}


def test_health_and_readiness(client):
    assert client.get("/health").status_code == 200
    ready = client.get("/ready").json()
    assert ready["ready"] is True
    assert ready["api_auth_configured"] is True


def test_data_routes_require_bearer_token(client):
    response = client.get("/sessions")
    assert response.status_code == 401
    assert client.get("/health").status_code == 200


def test_session_evidence_is_unverified_by_default(client, auth):
    created = client.post("/sessions", headers=auth, json={
        "title": "Evidence test", "objective": "Check provenance handling"
    })
    assert created.status_code == 201
    session_id = created.json()["id"]
    evidence = client.post(f"/sessions/{session_id}/evidence", headers=auth, json={
        "kind": "OBSERVATION",
        "claim": "A test observation",
        "source": "fixture",
        "provenance": {"test": True},
    })
    assert evidence.status_code == 201
    assert evidence.json()["verification_status"] == "UNVERIFIED"
    assert client.get(f"/sessions/{session_id}/evidence", headers=auth).json()[0]["verification_status"] == "UNVERIFIED"


def test_research_answer_is_persisted_and_labelled(client, auth, monkeypatch):
    monkeypatch.setattr(engine, "call_model", lambda prompt, history: "A test answer with explicit limits.")
    session = client.post("/sessions", headers=auth, json={
        "title": "Research test", "objective": "Test model response persistence"
    }).json()
    response = client.post("/api/v1/research", headers=auth, json={
        "prompt": "What is the test objective?", "session_id": session["id"]
    })
    assert response.status_code == 200
    assert response.json()["answer"] == "A test answer with explicit limits."
    assert response.json()["evidence_status"] == "MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED"
    messages = client.get(f"/sessions/{session['id']}/messages", headers=auth).json()
    assert [m["role"] for m in messages] == ["user", "assistant"]


def test_csg_requires_independent_passing_verification_before_verified(client, auth):
    genome = {
        "genome_id": "test-genome",
        "version": 1,
        "name": "Test mechanism",
        "domain": "testing",
        "description": "A mechanism used to test lifecycle gates.",
        "procedure": [{"step": 1, "action": "check"}],
        "assumptions": ["The fixture is deterministic"],
        "invariants": ["The version digest remains stable"],
        "counterexamples": ["A deliberately invalid input"],
    }
    created = client.post("/csg", headers=auth, json=genome)
    assert created.status_code == 201
    assert created.json()["status"] == "DISCOVERED"
    assert client.post("/csg/test-genome/1/transition?target=COMPILED", headers=auth).status_code == 200
    assert client.post("/csg/test-genome/1/transition?target=TESTED", headers=auth).status_code == 200

    blocked = client.post("/csg/test-genome/1/transition?target=VERIFIED", headers=auth)
    assert blocked.status_code == 409

    proof = client.post(
        "/csg/test-genome/1/verification",
        headers={"Authorization": "Bearer verifier-test-token"},
        json={
            "verifier_id": "independent-ci-verifier",
            "evidence_digest": "a" * 64,
            "tests_passed": True,
        },
    )
    assert proof.status_code == 201
    verified = client.post("/csg/test-genome/1/transition?target=VERIFIED", headers=auth)
    assert verified.status_code == 200
    assert verified.json()["status"] == "VERIFIED"

    duplicate = client.post("/csg", headers=auth, json=genome)
    assert duplicate.status_code == 409


def test_untrusted_verifier_cannot_record_verification(client):
    response = client.post(
        "/csg/missing/1/verification",
        headers={"Authorization": "Bearer verifier-test-token"},
        json={
            "verifier_id": "untrusted",
            "evidence_digest": "b" * 64,
            "tests_passed": True,
        },
    )
    assert response.status_code == 403

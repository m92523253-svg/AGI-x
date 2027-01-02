import json
import pytest
from fastapi.testclient import TestClient

import prometheus_engine.app as engine


def client_for_learning(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "ACCESS_TOKEN", "learning-test-token")
    monkeypatch.setattr(engine, "DB", tmp_path / "engine.sqlite3")
    monkeypatch.setenv("PROMETHEUS_DB", str(tmp_path / "learning.sqlite3"))
    return TestClient(engine.app, headers={"Authorization": "Bearer learning-test-token"})


def candidate_payload(mechanism_id="api_affine"):
    return {
        "mechanism_id": mechanism_id,
        "inputs": ["x"],
        "outputs": {
            "y": {
                "op": "add",
                "left": {
                    "op": "mul",
                    "left": {"op": "const", "value": "3/2"},
                    "right": {"op": "input", "value": "x"},
                },
                "right": {"op": "const", "value": "1/3"},
            }
        },
        "bounds": [{"name": "x", "minimum": "-10", "maximum": "10"}],
        "assumptions": ["x is rational"],
        "invariants": ["exact rational output"],
        "failure_boundaries": ["x outside declared bounds"],
        "provenance": {"source": "api-test", "method": "typed AST"},
    }


def test_learning_api_candidate_validation_and_cross_request_reuse(tmp_path, monkeypatch):
    client = client_for_learning(monkeypatch, tmp_path)
    created = client.post("/learning/mechanisms", json=candidate_payload())
    assert created.status_code == 201
    assert created.json()["status"] == "CANDIDATE"
    assert client.post("/learning/mechanisms/api_affine/execute", json={"inputs": {"x": "1"}}).status_code == 422

    validated = client.post("/learning/mechanisms/api_affine/validate", json={
        "heldout_cases": [
            {"inputs": {"x": "0"}, "expected": {"y": "1/3"}},
            {"inputs": {"x": "2/3"}, "expected": {"y": "4/3"}},
        ],
        "falsification_cases": [{"inputs": {"x": "11"}}],
    })
    assert validated.status_code == 200
    assert validated.json()["status"] == "VALIDATED"
    assert validated.json()["verification_scope"] == "LOCAL_DETERMINISTIC_TEST_CORPUS_NOT_INDEPENDENT_ATTESTATION"

    reused = client.post("/learning/mechanisms/api_affine/execute", json={"inputs": {"x": "4/3"}})
    assert reused.status_code == 200
    assert reused.json()["outputs"] == {"y": "7/3"}
    assert client.get("/learning/mechanisms/api_affine").json()["version"] == 2


def test_learning_api_failed_validation_quarantines_mechanism(tmp_path, monkeypatch):
    client = client_for_learning(monkeypatch, tmp_path)
    assert client.post("/learning/mechanisms", json=candidate_payload("api_bad")).status_code == 201
    response = client.post("/learning/mechanisms/api_bad/validate", json={
        "heldout_cases": [{"inputs": {"x": "1"}, "expected": {"y": "999"}}],
        "falsification_cases": [{"inputs": {"x": "11"}}],
    })
    assert response.status_code == 200
    assert response.json()["status"] == "QUARANTINED"
    assert client.post("/learning/mechanisms/api_bad/execute", json={"inputs": {"x": "1"}}).status_code == 422


def test_learning_api_is_covered_by_existing_bearer_auth(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "ACCESS_TOKEN", "expected-secret")
    monkeypatch.setattr(engine, "DB", tmp_path / "engine-auth.sqlite3")
    monkeypatch.setenv("PROMETHEUS_DB", str(tmp_path / "auth.sqlite3"))
    response = TestClient(engine.app).get("/learning/mechanisms")
    assert response.status_code == 401


def test_learning_api_synthesizes_and_persists_exact_affine_candidate(tmp_path, monkeypatch):
    client = client_for_learning(monkeypatch, tmp_path)
    response = client.post("/learning/synthesize/affine", json={
        "mechanism_id": "api_learned",
        "samples": [
            {"x": "0", "y": "1/3"},
            {"x": "2/3", "y": "4/3"},
            {"x": "2", "y": "10/3"},
        ],
        "provenance": {"source": "api-synthesis-test"},
    })
    assert response.status_code == 201
    assert response.json()["status"] == "CANDIDATE"
    assert response.json()["slope"] == "3/2"
    assert response.json()["intercept"] == "1/3"
    assert client.get("/learning/mechanisms/api_learned").status_code == 200


def test_learning_api_retirement_is_append_only_and_disables_reuse(tmp_path, monkeypatch):
    client = client_for_learning(monkeypatch, tmp_path)
    assert client.post("/learning/mechanisms", json=candidate_payload("api_retire")).status_code == 201
    valid = client.post("/learning/mechanisms/api_retire/validate", json={
        "heldout_cases": [{"inputs": {"x": "0"}, "expected": {"y": "1/3"}}],
        "falsification_cases": [{"inputs": {"x": "11"}}],
    })
    assert valid.json()["status"] == "VALIDATED"
    retired = client.post("/learning/mechanisms/api_retire/retire", json={"reason": "superseded"})
    assert retired.status_code == 200
    assert retired.json()["status"] == "RETIRED"
    assert client.post("/learning/mechanisms/api_retire/execute", json={"inputs": {"x": "1"}}).status_code == 422


def test_api_imports_verified_csg_as_candidate_without_trusting_it(tmp_path, monkeypatch):
    import hashlib
    from agix_xat.prometheus.genomes import SQLiteGenomeRegistry, VerificationReceipt, create_candidate_genome
    from agix_xat.prometheus.mechanisms import Expression, MechanismProgram

    client = client_for_learning(monkeypatch, tmp_path)
    csg_path = tmp_path / "csg.sqlite3"
    monkeypatch.setenv("PROMETHEUS_CSG_DB", str(csg_path))
    source = SQLiteGenomeRegistry(csg_path)
    program = MechanismProgram(
        program_id="api_bridge",
        inputs=("x",),
        outputs={"y": Expression.binary("add", Expression.input("x"), Expression.constant(2))},
    )
    source.register(create_candidate_genome("api-bridge-genome", program, provenance={"source":"api-test"}))
    source.verify("api-bridge-genome", VerificationReceipt(
        verifier_id="independent-api-verifier",
        evidence_digest=hashlib.sha256(b"independent-api-evidence").hexdigest(),
        heldout_cases=4, passed_cases=4, falsification_cases=2,
        passed=True, independent=True, verified_at="2026-12-24T00:00:00+00:00",
    ))
    source.close()

    response = client.post("/learning/import-csg", json={"genome_id":"api-bridge-genome"})
    assert response.status_code == 200
    assert response.json()["target_status"] == "CANDIDATE"
    assert response.json()["next_gate"].startswith("run independent exact-rational")
    assert client.post("/learning/mechanisms/api_bridge/execute", json={"inputs":{"x":"1"}}).status_code == 422


def test_persistent_swarm_requires_separate_worker_reviewer_and_approver(tmp_path, monkeypatch):
    client = client_for_learning(monkeypatch, tmp_path)
    actors = {
        "audit-worker": "audit-token-00000001",
        "audit-worker-reviewer": "audit-token-00000002",
        "audit-worker-integrator": "audit-token-00000003",
        "audit-worker-approver": "audit-token-00000004",
        "research-worker": "research-token-00000005",
        "research-worker-reviewer": "research-token-00000006",
        "research-worker-integrator": "research-token-00000007",
        "research-worker-approver": "research-token-00000008",
    }
    monkeypatch.setenv("PROMETHEUS_SWARM_ACTOR_TOKENS", json.dumps(actors))
    seeded = client.post("/learning/swarm/seed")
    assert seeded.status_code == 201
    assert seeded.json()["created"] == 15
    assert len(client.get("/learning/swarm/tasks").json()) == 15

    # The architecture lane is dependency-gated until both foundation tasks are accepted.
    assert "P02-ARCHITECTURE" not in {
        item["task_id"] for item in client.get("/learning/swarm/ready").json()
    }
    for task_id, worker in [("P00-AUDIT", "audit-worker"), ("P01-RESEARCH", "research-worker")]:
        denied = client.post(f"/learning/swarm/tasks/{task_id}/claim", json={"worker_id": worker, "worker_token": "incorrect-token-value"})
        assert denied.status_code == 403
        claimed = client.post(f"/learning/swarm/tasks/{task_id}/claim", json={"worker_id": worker, "worker_token": actors[worker]})
        assert claimed.status_code == 200
        settled = client.post(f"/learning/swarm/tasks/{task_id}/settle", json={
            "worker_id": worker, "worker_token": actors[worker], "state": "implemented",
            "result": {"summary": "completed bounded work"},
        })
        assert settled.status_code == 200
        # Implementer cannot review its own work.
        self_review = client.post(f"/learning/swarm/tasks/{task_id}/verify", json={
            "reviewer_id": worker, "reviewer_token": actors[worker], "evidence_refs": ["ci://run/1"],
            "passed": True,
        })
        assert self_review.status_code == 409
        reviewed = client.post(f"/learning/swarm/tasks/{task_id}/verify", json={
            "reviewer_id": worker + "-reviewer",
            "reviewer_token": actors[worker + "-reviewer"],
            "evidence_refs": ["ci://run/1"], "passed": True,
        })
        assert reviewed.status_code == 200
        integrated = client.post(f"/learning/swarm/tasks/{task_id}/integrate", json={
            "integrator_id": worker + "-integrator",
            "integrator_token": actors[worker + "-integrator"],
            "evidence_refs": ["git://commit/abc"],
        })
        assert integrated.status_code == 200
        accepted = client.post(f"/learning/swarm/tasks/{task_id}/accept", json={
            "approver_id": worker + "-approver",
            "approver_token": actors[worker + "-approver"],
            "approval_ref": "approval://independent-review/1",
        })
        assert accepted.status_code == 200
        assert accepted.json()["state"] == "accepted"

    ready = client.get("/learning/swarm/ready").json()
    assert "P02-ARCHITECTURE" in {item["task_id"] for item in ready}

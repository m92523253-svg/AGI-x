import pytest
from fastapi.testclient import TestClient

from agix_xat import api
from agix_xat.service import app


@pytest.mark.asyncio
async def test_authenticated_hypothesis_api_tracks_unfinished_work(tmp_path, monkeypatch):
    monkeypatch.setenv("AGIX_XAT_API_KEY", "hypothesis-api-test-key")
    monkeypatch.delenv("AGIX_XAT_MODEL_PROVIDER", raising=False)
    monkeypatch.setenv("AGIX_XAT_PERSISTENT_MEMORY_ENABLED", "false")
    previous_db_path = api._store.db_path
    previous_manager = api._memory_manager
    previous_adapter = api._adapter
    api._store.db_path = str(tmp_path / "hypothesis-api.sqlite3")
    headers = {"X-AGIX-XAT-Key": "hypothesis-api-test-key"}

    try:
        with TestClient(app) as client:
            created = client.post(
                "/api/xat/research/hypotheses",
                headers=headers,
                json={
                    "hypothesis_id": "transfer-001",
                    "workspace": "agix-xat-research",
                    "title": "Verified memory transfers across model changes",
                    "statement": "A replacement model can apply a stored verified strategy to a related task.",
                    "next_action": "Freeze a related transfer task and evaluator.",
                },
            )
            assert created.status_code == 201, created.text
            assert created.json()["status"] == "proposed"
            assert created.json()["revision"] == 1

            active = client.patch(
                "/api/xat/research/hypotheses/transfer-001",
                headers=headers,
                json={
                    "workspace": "agix-xat-research",
                    "expected_revision": 1,
                    "status": "active",
                    "next_action": "Run the frozen transfer experiment.",
                    "actor": "research-planner",
                    "note": "accepted",
                },
            )
            assert active.status_code == 200, active.text
            assert active.json()["revision"] == 2

            rejected = client.patch(
                "/api/xat/research/hypotheses/transfer-001",
                headers=headers,
                json={
                    "workspace": "agix-xat-research",
                    "expected_revision": 2,
                    "status": "supported",
                    "actor": "verifier",
                },
            )
            assert rejected.status_code == 409

            supported = client.patch(
                "/api/xat/research/hypotheses/transfer-001",
                headers=headers,
                json={
                    "workspace": "agix-xat-research",
                    "expected_revision": 2,
                    "status": "supported",
                    "confidence": 0.94,
                    "evidence_refs": ["run://transfer/scorecard"],
                    "related_run_ids": ["transfer-run-1"],
                    "actor": "independent-evaluator",
                    "note": "replayed with unchanged evaluator",
                },
            )
            assert supported.status_code == 200, supported.text
            assert supported.json()["status"] == "supported"
            assert supported.json()["revision"] == 3

            listed = client.get(
                "/api/xat/research/hypotheses",
                params={"workspace": "agix-xat-research", "status": "supported"},
                headers=headers,
            )
            assert listed.status_code == 200, listed.text
            assert [x["hypothesis_id"] for x in listed.json()["hypotheses"]] == ["transfer-001"]

            events = client.get(
                "/api/xat/research/hypotheses/transfer-001/events",
                params={"workspace": "agix-xat-research"},
                headers=headers,
            )
            assert events.status_code == 200, events.text
            assert len(events.json()["events"]) == 3
            assert events.json()["events"][-1]["actor"] == "independent-evaluator"

            unauthorized = client.get(
                "/api/xat/research/hypotheses",
                params={"workspace": "agix-xat-research"},
            )
            assert unauthorized.status_code == 401
    finally:
        api._store.db_path = previous_db_path
        api._memory_manager = previous_manager
        api._adapter = previous_adapter

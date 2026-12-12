import json

import pytest
from fastapi.testclient import TestClient

from agix_xat import api
from agix_xat.service import app
from agix_xat.storage import XATStore


@pytest.mark.asyncio
async def test_authenticated_learning_experiment_evidence_api(tmp_path, monkeypatch):
    monkeypatch.setenv("AGIX_XAT_API_KEY", "learning-api-test-key")
    monkeypatch.delenv("AGIX_XAT_MODEL_PROVIDER", raising=False)
    monkeypatch.setenv("AGIX_XAT_PERSISTENT_MEMORY_ENABLED", "false")
    previous_db_path = api._store.db_path
    previous_manager = api._memory_manager
    previous_adapter = api._adapter
    api._store.db_path = str(tmp_path / "learning-api.sqlite3")
    headers = {"X-AGIX-XAT-Key": "learning-api-test-key"}

    try:
        with TestClient(app) as client:
            api._store.save_improvement_experiment(
                "experiment-1",
                "accepted",
                json.dumps({
                    "experiment_id": "experiment-1",
                    "accepted": True,
                    "candidate_mean_score": 1.0,
                }),
            )
            detail = client.get(
                "/api/xat/learning/experiments/experiment-1",
                headers=headers,
            )
            assert detail.status_code == 200, detail.text
            assert detail.json()["result"]["accepted"] is True

            listing = client.get(
                "/api/xat/learning/experiments",
                headers=headers,
            )
            assert listing.status_code == 200, listing.text
            assert listing.json()["experiments"][0]["experiment_id"] == "experiment-1"

            unauthorized = client.get("/api/xat/learning/experiments")
            assert unauthorized.status_code == 401
    finally:
        api._store.db_path = previous_db_path
        api._memory_manager = previous_manager
        api._adapter = previous_adapter

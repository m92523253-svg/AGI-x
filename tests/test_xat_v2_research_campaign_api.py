import pytest
from fastapi.testclient import TestClient

from agix_xat import api
from agix_xat.service import app


@pytest.mark.asyncio
async def test_authenticated_research_campaign_lifecycle_api(tmp_path, monkeypatch):
    monkeypatch.setenv("AGIX_XAT_API_KEY", "campaign-api-test-key")
    monkeypatch.delenv("AGIX_XAT_MODEL_PROVIDER", raising=False)
    monkeypatch.setenv("AGIX_XAT_PERSISTENT_MEMORY_ENABLED", "false")
    previous_db_path = api._store.db_path
    previous_manager = api._memory_manager
    previous_adapter = api._adapter
    api._store.db_path = str(tmp_path / "campaign-api.sqlite3")
    headers = {"X-AGIX-XAT-Key": "campaign-api-test-key"}

    try:
        with TestClient(app) as client:
            created = client.post(
                "/api/xat/research/campaigns",
                headers=headers,
                json={
                    "campaign_id": "api-campaign-1",
                    "workspace": "api-workspace",
                    "title": "API campaign",
                    "objective": "Validate durable campaign creation and controls.",
                    "milestones": [{
                        "milestone_id": "first",
                        "title": "First milestone",
                        "objective": "Run one frozen task.",
                        "task_ids": ["XAT-09-CORRECTION-001"],
                        "seeds": [11],
                        "repetitions": 1,
                    }],
                    "max_total_attempts": 1,
                    "max_total_wall_time_seconds": 180,
                    "max_total_model_calls": 4,
                    "max_total_tool_calls": 8,
                },
            )
            assert created.status_code == 201, created.text
            assert created.json()["status"] == "draft"

            listed = client.get(
                "/api/xat/research/campaigns",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert listed.status_code == 200
            assert listed.json()["campaigns"][0]["campaign_id"] == "api-campaign-1"

            activated = client.post(
                "/api/xat/research/campaigns/api-campaign-1/activate",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert activated.status_code == 200
            assert activated.json()["status"] == "active"

            paused = client.post(
                "/api/xat/research/campaigns/api-campaign-1/pause",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert paused.status_code == 200
            assert paused.json()["status"] == "paused"

            resumed = client.post(
                "/api/xat/research/campaigns/api-campaign-1/resume",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert resumed.status_code == 200
            assert resumed.json()["status"] == "active"

            detail = client.get(
                "/api/xat/research/campaigns/api-campaign-1",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert detail.status_code == 200
            assert detail.json()["revision"] == 4

            events = client.get(
                "/api/xat/research/campaigns/api-campaign-1/events",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert events.status_code == 200
            assert len(events.json()["events"]) == 4

            no_model = client.post(
                "/api/xat/research/campaigns/api-campaign-1/advance",
                params={"workspace": "api-workspace"},
                headers=headers,
            )
            assert no_model.status_code == 503

            unauthorized = client.get(
                "/api/xat/research/campaigns",
                params={"workspace": "api-workspace"},
            )
            assert unauthorized.status_code == 401
    finally:
        api._store.db_path = previous_db_path
        api._memory_manager = previous_manager
        api._adapter = previous_adapter

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agix_xat import api
from agix_xat.service import app
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.memory_lifecycle import MemoryManager


@pytest.mark.asyncio
async def test_authenticated_memory_api_preserves_and_resolves_conflicts(tmp_path, monkeypatch):
    monkeypatch.setenv("AGIX_XAT_API_KEY", "memory-api-test-key")
    monkeypatch.delenv("AGIX_XAT_MODEL_PROVIDER", raising=False)
    monkeypatch.setenv("AGIX_XAT_PERSISTENT_MEMORY_ENABLED", "true")
    monkeypatch.setenv("AGIX_XAT_MEMORY_DB_PATH", str(tmp_path / "api-memory.sqlite3"))
    monkeypatch.setenv("AGIX_XAT_MEMORY_NAMESPACE", "api-test-workspace")
    api._store.db_path = str(tmp_path / "api-runs.sqlite3")
    previous_manager = api._memory_manager
    headers = {"X-AGIX-XAT-Key": "memory-api-test-key"}

    try:
        with TestClient(app) as client:
            assert api._memory_manager is not None
            created = client.post(
                "/api/xat/memory/facts",
                headers=headers,
                json={
                    "record_id": "claim-a",
                    "claim_key": "benchmark-task-version",
                    "claim_value": "1.0.0",
                    "content": "The task uses version 1.0.0.",
                    "source": "catalog-review",
                    "confidence": 0.9,
                    "evidence_refs": ["catalog://sha256/a"],
                },
            )
            assert created.status_code == 201, created.text
            assert created.json()["verification_status"] == "unverified"

            created_b = client.post(
                "/api/xat/memory/facts",
                headers=headers,
                json={
                    "record_id": "claim-b",
                    "claim_key": "benchmark-task-version",
                    "claim_value": "2.0.0",
                    "content": "The task uses version 2.0.0.",
                    "source": "alternate-review",
                    "confidence": 0.8,
                },
            )
            assert created_b.status_code == 201, created_b.text

            disputed = client.get(
                "/api/xat/memory/search",
                params={"kind": "semantic", "verification": "disputed"},
                headers=headers,
            )
            assert disputed.status_code == 200, disputed.text
            assert {x["record_id"] for x in disputed.json()["records"]} == {"claim-a", "claim-b"}

            verified = client.post(
                "/api/xat/memory/conflicts/resolve",
                headers=headers,
                json={
                    "winning_record_id": "claim-a",
                    "verifier_id": "independent-reviewer",
                    "method": "compare-frozen-catalog",
                    "evidence_refs": ["catalog://sha256/frozen"],
                },
            )
            assert verified.status_code == 200, verified.text
            assert {x["verification_status"] for x in verified.json()["resolved_records"]} == {"verified", "rejected"}

            final = client.get(
                "/api/xat/memory/search",
                params={"kind": "semantic", "verification": "verified"},
                headers=headers,
            )
            assert final.status_code == 200, final.text
            assert [x["record_id"] for x in final.json()["records"]] == ["claim-a"]

            unauthorized = client.get("/api/xat/memory/search")
            assert unauthorized.status_code == 401
    finally:
        api._memory_manager = previous_manager

import asyncio

import pytest
from fastapi.testclient import TestClient

from agix_xat.adapter import ExecutionContext
from agix_xat.api import configure_adapter
from agix_xat.models import AgentResponse, Budget, OutcomeStatus, RunStatus
from agix_xat.report import build_report
from agix_xat.runner import XATRunner
from agix_xat.storage import XATStore
from agix_xat.tasks import build_task, task_ids


class FixedAdapter:
    adapter_id = "test-fixed-adapter"

    async def execute(self, request, context: ExecutionContext):
        return AgentResponse(output="0", confidence=0.4)


class SlowAdapter:
    adapter_id = "test-slow-adapter"

    async def execute(self, request, context: ExecutionContext):
        await asyncio.sleep(0.05)
        return AgentResponse(output="0")


def test_task_generation_is_reproducible_and_parameterized():
    first = build_task(task_ids()[0], 123)
    repeated = build_task(task_ids()[0], 123)
    changed = build_task(task_ids()[0], 124)
    assert first.instance_hash == repeated.instance_hash
    assert first.prompt == repeated.prompt
    assert first.instance_hash != changed.instance_hash


@pytest.mark.asyncio
async def test_runner_persists_completed_run_and_report(tmp_path):
    store = XATStore(str(tmp_path / "xat.sqlite3"))
    runner = XATRunner(FixedAdapter(), store=store, max_concurrency=99)
    record = await runner.run(seeds=[5], selected_task_ids=task_ids())
    assert record.status == RunStatus.COMPLETED
    assert len(record.attempts) == 3
    assert all(a.status == OutcomeStatus.FAILURE for a in record.attempts)
    persisted = store.get(record.run_id)
    assert persisted is not None
    assert persisted.attempts[0].task_id == record.attempts[0].task_id
    report = build_report(persisted)
    assert report.task_attempts == 3
    assert sum(d.attempted for d in report.domain_reports) == 3
    assert sum(d.coverage_status == "not_assessed" for d in report.domain_reports) == 7


@pytest.mark.asyncio
async def test_runner_marks_timeout_as_failure(tmp_path):
    runner = XATRunner(SlowAdapter(), store=XATStore(str(tmp_path / "timeout.sqlite3")))
    record = await runner.run(
        seeds=[1], selected_task_ids=[task_ids()[0]],
        budget=Budget(wall_time_seconds=0.001),
    )
    assert record.status == RunStatus.COMPLETED
    assert record.attempts[0].status == OutcomeStatus.FAILURE
    assert record.attempts[0].failure_reason == "wall_time_budget_exceeded"


@pytest.mark.asyncio
async def test_runner_rejects_unknown_task_and_excessive_attempts():
    runner = XATRunner(FixedAdapter())
    with pytest.raises(ValueError, match="Unknown task IDs"):
        await runner.run(selected_task_ids=["XAT-DOES-NOT-EXIST"])
    with pytest.raises(ValueError, match="exceeds 100"):
        await runner.run(seeds=list(range(1, 21)))


def test_api_exposes_catalog_but_does_not_claim_runtime_is_connected():
    from app import app

    configure_adapter(None)
    with TestClient(app) as client:
        catalog = client.get("/api/xat/tasks")
        assert catalog.status_code == 200
        assert catalog.json()["benchmark_id"] == "AGI-XAT"
        response = client.post("/api/xat/runs", json={"seeds": [1]})
        assert response.status_code == 503
        assert "No AGI-XAT runtime adapter" in response.json()["detail"]

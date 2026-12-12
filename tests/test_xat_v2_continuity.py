import re

import pytest

from agix_xat.adapter import ExecutionContext
from agix_xat.models import (
    AgentResponse, AttemptResult, Budget, OutcomeStatus, utc_now,
)
from agix_xat.runner import XATRunner
from agix_xat.storage import XATStore
from agix_xat.tasks import build_task


class ModelBAdapter:
    adapter_id = "provider-b:model-b"

    def __init__(self):
        self.calls = 0

    async def execute(self, request, context: ExecutionContext):
        self.calls += 1
        match = re.search(r"(\d+) \+ (\d+) \* (\d+)", request.prompt)
        if match:
            a, b, c = map(int, match.groups())
            answer = str(a + b * c)
        else:
            answer = "20"
        return AgentResponse(
            output=answer,
            confidence=0.9,
            tool_calls=1,
            metadata={"model_provider": "provider-b", "model": "model-b"},
        )


@pytest.mark.asyncio
async def test_runner_resumes_completed_attempt_after_restart_and_model_switch(tmp_path):
    path = tmp_path / "continuity.sqlite3"
    first_task = build_task("XAT-09-CORRECTION-001", 11)
    prior_attempt = AttemptResult(
        task_id=first_task.task_id,
        task_version=first_task.version,
        domain=first_task.domain,
        status=OutcomeStatus.SUCCESS,
        score=1.0,
        seed=11,
        agent_output="20",
        confidence=0.95,
        tool_calls=1,
        evaluator_id=first_task.evaluator_id,
        evidence={
            "instance_hash": first_task.instance_hash,
            "attempted_turns": 1,
            "agent_metadata": {
                "model_provider": "provider-a",
                "model": "model-a",
            },
        },
        started_at=utc_now(),
        completed_at=utc_now(),
    )

    original_store = XATStore(str(path))
    original_store.initialize()
    original_store.save_checkpoint("resume-run-1", prior_attempt, first_task.instance_hash)

    # A new store instance represents a process restart. The resumed run uses
    # a different model for work that was not checkpointed.
    restarted_store = XATStore(str(path))
    adapter = ModelBAdapter()
    record = await XATRunner(adapter, store=restarted_store).run(
        seeds=[11],
        selected_task_ids=["XAT-09-CORRECTION-001", "XAT-01-ARITH-001"],
        run_id="resume-run-1",
        budget=Budget(),
    )

    assert record.status.value == "completed"
    assert adapter.calls == 1
    assert [item.status.value for item in record.attempts] == ["success", "success"]
    assert record.config["continuity"] == {
        "resumed_from_checkpoints": True,
        "reused_attempts": 1,
        "newly_executed_attempts": 1,
        "checkpoint_count": 2,
    }
    assert record.config["model_identities"] == [
        "provider-a/model-a",
        "provider-b/model-b",
    ]
    assert record.config["mixed_model_identities"] is True
    persisted = restarted_store.get_checkpoint(
        "resume-run-1", "XAT-09-CORRECTION-001", 11
    )
    assert persisted is not None
    assert persisted["attempt"].agent_output == "20"


def test_checkpoint_integrity_hash_detects_tampering(tmp_path):
    store = XATStore(str(tmp_path / "integrity.sqlite3"))
    task = build_task("XAT-09-CORRECTION-001", 23)
    attempt = AttemptResult(
        task_id=task.task_id,
        task_version=task.version,
        domain=task.domain,
        status=OutcomeStatus.SUCCESS,
        score=1.0,
        seed=23,
        agent_output="20",
        evaluator_id=task.evaluator_id,
        evidence={"instance_hash": task.instance_hash},
        started_at=utc_now(),
        completed_at=utc_now(),
    )
    store.save_checkpoint("integrity-run", attempt, task.instance_hash)
    with store._connect() as db:
        db.execute(
            "UPDATE xat_attempt_checkpoints SET attempt_json=? WHERE run_id=?",
            (attempt.model_dump_json() + " ", "integrity-run"),
        )
    with pytest.raises(RuntimeError, match="integrity check failed"):
        store.get_checkpoint("integrity-run", task.task_id, 23)


@pytest.mark.asyncio
async def test_job_worker_restart_resumes_from_attempt_checkpoint(tmp_path):
    import asyncio

    from agix_xat.jobs import XATJobManager
    from agix_xat.models import XATRunRequest

    path = tmp_path / "worker-restart.sqlite3"
    store = XATStore(str(path))
    store.initialize()
    task = build_task("XAT-09-CORRECTION-001", 11)
    checkpoint_attempt = AttemptResult(
        task_id=task.task_id,
        task_version=task.version,
        domain=task.domain,
        status=OutcomeStatus.SUCCESS,
        score=1.0,
        seed=11,
        agent_output="20",
        evaluator_id=task.evaluator_id,
        evidence={
            "instance_hash": task.instance_hash,
            "agent_metadata": {"model_provider": "provider-a", "model": "model-a"},
        },
        started_at=utc_now(),
        completed_at=utc_now(),
    )
    job_id = "interrupted-research-job"
    request = XATRunRequest(
        seeds=[11],
        task_ids=["XAT-09-CORRECTION-001", "XAT-01-ARITH-001"],
    )
    store.enqueue_job(job_id, request)
    claimed = store.claim_next_job(max_attempts=2)
    assert claimed is not None and claimed["status"] == "running"
    store.save_checkpoint(job_id, checkpoint_attempt, task.instance_hash)

    adapter = ModelBAdapter()
    manager = XATJobManager(store, lambda: adapter, max_attempts=2)
    try:
        await manager.start()
        job = None
        for _ in range(400):
            job = manager.get(job_id)
            if job and job["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.01)
        assert job is not None and job["status"] == "completed", job
        run = store.get(job_id)
        assert run is not None
        assert run.config["continuity"]["reused_attempts"] == 1
        assert run.config["continuity"]["newly_executed_attempts"] == 1
        assert adapter.calls == 1
    finally:
        await manager.stop()

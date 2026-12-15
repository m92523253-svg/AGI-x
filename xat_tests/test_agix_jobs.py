import asyncio
import re
import tempfile
import unittest
from pathlib import Path

from agix_xat.jobs import XATJobManager
from agix_xat.models import AgentResponse, AttemptResult, OutcomeStatus, RunRecord, RunStatus, XATRunRequest, utc_now
from agix_xat.storage import XATStore
from agix_xat.tasks import build_task


class CorrectArithmeticAdapter:
    adapter_id = "test-job-adapter"

    async def execute(self, request, context):
        match = re.search(r"(\d+) \+ (\d+) \* (\d+)", request.prompt)
        if match:
            a, b, c = map(int, match.groups())
            return AgentResponse(output=str(a + b * c))
        return AgentResponse(output="0")


class BlockingAdapter:
    adapter_id = "test-blocking-adapter"

    def __init__(self):
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def execute(self, request, context):
        self.started.set()
        await self.release.wait()
        return AgentResponse(output="0")


class XATJobManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_queued_job_runs_and_persists_result(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "jobs.sqlite3"))
            manager = XATJobManager(store, lambda: CorrectArithmeticAdapter())
            try:
                job_id = await manager.submit(XATRunRequest(
                    seeds=[11], task_ids=["XAT-01-ARITH-001"]
                ))
                for _ in range(300):
                    job = manager.get(job_id)
                    if job and job["status"] in {"completed", "failed"}:
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(job["status"], "completed", job)
                record = store.get(job["run_id"])
                self.assertIsNotNone(record)
                self.assertEqual(record.run_id, job_id)
                self.assertEqual(record.attempts[0].status, OutcomeStatus.SUCCESS)
                self.assertIsNotNone(store.get_metacognitive_report(job_id))
            finally:
                await manager.stop()

    async def test_queue_limit_includes_running_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "queue.sqlite3"))
            adapter = BlockingAdapter()
            manager = XATJobManager(store, lambda: adapter, max_pending=1)
            try:
                await manager.submit(XATRunRequest(
                    seeds=[1], task_ids=["XAT-01-ARITH-001"]
                ))
                await asyncio.wait_for(adapter.started.wait(), timeout=2)
                with self.assertRaises(OverflowError):
                    await manager.submit(XATRunRequest(
                        seeds=[2], task_ids=["XAT-01-ARITH-001"]
                    ))
            finally:
                adapter.release.set()
                await manager.stop()

    async def test_interrupted_jobs_are_requeued_once_then_failed(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "recovery.sqlite3"))
            store.initialize()
            job_id = "interrupted-job"
            store.enqueue_job(job_id, XATRunRequest(
                seeds=[1], task_ids=["XAT-01-ARITH-001"]
            ))
            with store._connect() as db:
                db.execute(
                    "UPDATE xat_jobs SET status='running', attempts=1 WHERE job_id=?",
                    (job_id,),
                )
            recovered = store.recover_interrupted_jobs(max_attempts=2)
            self.assertEqual(recovered["requeued"], 1)
            self.assertEqual(store.get_job(job_id)["status"], "queued")
            with store._connect() as db:
                db.execute(
                    "UPDATE xat_jobs SET status='running', attempts=2 WHERE job_id=?",
                    (job_id,),
                )
            recovered = store.recover_interrupted_jobs(max_attempts=2)
            self.assertEqual(recovered["failed"], 1)
            self.assertEqual(store.get_job(job_id)["status"], "failed")
    async def test_recovered_job_reuses_existing_run_instead_of_executing_twice(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "idempotent.sqlite3"))
            store.initialize()
            job_id = "stable-run-id"
            request = XATRunRequest(seeds=[1], task_ids=["XAT-01-ARITH-001"])
            store.enqueue_job(job_id, request)
            task = build_task("XAT-01-ARITH-001", 1)
            existing_attempt = AttemptResult(
                task_id=task.task_id,
                task_version=task.version,
                domain=task.domain,
                status=OutcomeStatus.SUCCESS,
                score=1.0,
                seed=1,
                agent_output="14",
                evaluator_id=task.evaluator_id,
                evidence={
                    "instance_hash": task.instance_hash,
                    "agent_metadata": {"model_provider": "test", "model": "model-a"},
                },
                started_at=utc_now(),
                completed_at=utc_now(),
            )
            existing_record = RunRecord(
                run_id=job_id,
                status=RunStatus.COMPLETED,
                mode="baseline",
                adapter_id="already-executed",
                task_count=1,
                attempts=[existing_attempt],
                created_at=utc_now(),
                completed_at=utc_now(),
                config={"model_identities": ["test/model-a"]},
            )
            store.save(existing_record)
            with store._connect() as db:
                db.execute(
                    "UPDATE xat_jobs SET status='running', attempts=1 WHERE job_id=?",
                    (job_id,),
                )

            def adapter_must_not_be_called():
                raise AssertionError("recovered job attempted duplicate execution")

            manager = XATJobManager(store, adapter_must_not_be_called)
            try:
                await manager.start()
                for _ in range(200):
                    job = manager.get(job_id)
                    if job and job["status"] in {"completed", "failed"}:
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(job["status"], "completed", job)
                self.assertEqual(job["run_id"], job_id)
                self.assertIsNotNone(store.get_metacognitive_report(job_id))
            finally:
                await manager.stop()


class XATApiJobTests(unittest.TestCase):
    def test_api_returns_202_and_exposes_persisted_job_result(self):
        import os
        import time
        from fastapi.testclient import TestClient
        from agix_xat import api
        from agix_xat.api import configure_adapter
        from agix_xat.service import app

        with tempfile.TemporaryDirectory() as directory:
            os.environ["AGIX_XAT_API_KEY"] = "test-xat-key"
            api._store.db_path = str(Path(directory) / "api-jobs.sqlite3")
            api._store.initialize()
            with TestClient(app) as client:
                configure_adapter(CorrectArithmeticAdapter())
                unauthorized = client.post("/api/xat/runs", json={"seeds": [11], "task_ids": ["XAT-01-ARITH-001"]})
                self.assertEqual(unauthorized.status_code, 401)
                response = client.post(
                    "/api/xat/runs",
                    json={"seeds": [11], "task_ids": ["XAT-01-ARITH-001"]},
                    headers={"X-AGIX-XAT-Key": "test-xat-key"},
                )
                self.assertEqual(response.status_code, 202, response.text)
                job_id = response.json()["job_id"]
                job = None
                for _ in range(300):
                    job_response = client.get(f"/api/xat/jobs/{job_id}", headers={"X-AGIX-XAT-Key": "test-xat-key"})
                    self.assertEqual(job_response.status_code, 200)
                    job = job_response.json()
                    if job["status"] in {"completed", "failed"}:
                        break
                    time.sleep(0.01)
                self.assertEqual(job["status"], "completed", job)
                result = client.get(f"/api/xat/jobs/{job_id}/result", headers={"X-AGIX-XAT-Key": "test-xat-key"})
                self.assertEqual(result.status_code, 200, result.text)
                self.assertEqual(result.json()["run"]["attempts"][0]["status"], "success")
                self.assertEqual(result.json()["report"]["task_attempts"], 1)
                configure_adapter(None)
                os.environ.pop("AGIX_XAT_API_KEY", None)


if __name__ == "__main__":
    unittest.main()


class XATJobFailureSemanticsTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_run_is_not_reported_as_completed_job(self):
        class InvalidAdapter:
            adapter_id = "invalid-test-adapter"
            async def execute(self, request, context):
                raise ValueError("synthetic invalid result")

        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "invalid-job.sqlite3"))
            manager = XATJobManager(store, lambda: InvalidAdapter(), max_attempts=1)
            try:
                job_id = await manager.submit(XATRunRequest(
                    seeds=[11], task_ids=["XAT-01-ARITH-001"]
                ))
                for _ in range(300):
                    job = manager.get(job_id)
                    if job and job["status"] in {"completed", "failed"}:
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(job["status"], "failed", job)
                self.assertIn("run did not complete successfully: invalid", job["error"])
            finally:
                await manager.stop()

    async def test_retry_transition_is_atomic_and_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "retry.sqlite3"))
            store.initialize()
            job_id = "bounded-retry-job"
            store.enqueue_job(job_id, XATRunRequest(
                seeds=[11], task_ids=["XAT-01-ARITH-001"]
            ))
            first = store.claim_next_job(max_attempts=2)
            self.assertEqual(first["attempts"], 1)
            self.assertTrue(store.retry_job(job_id, "first transient failure", max_attempts=2))
            self.assertEqual(store.get_job(job_id)["status"], "queued")
            second = store.claim_next_job(max_attempts=2)
            self.assertEqual(second["attempts"], 2)
            self.assertFalse(store.retry_job(job_id, "second transient failure", max_attempts=2))
            store.fail_job(job_id, "retry budget exhausted")
            self.assertEqual(store.get_job(job_id)["status"], "failed")

    async def test_complete_job_rejects_non_completed_run(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "complete-guard.sqlite3"))
            store.initialize()
            job_id = "failed-run-job"
            store.enqueue_job(job_id, XATRunRequest(
                seeds=[11], task_ids=["XAT-01-ARITH-001"]
            ))
            store.claim_next_job(max_attempts=1)
            failed = RunRecord(
                run_id=job_id, status=RunStatus.FAILED, mode="baseline",
                adapter_id="test", task_count=1, created_at=utc_now(),
            )
            store.save(failed)
            with self.assertRaisesRegex(ValueError, "run status failed"):
                store.complete_job(job_id, job_id)
            self.assertEqual(store.get_job(job_id)["status"], "running")


    async def test_second_process_cannot_recover_or_execute_active_worker_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            store_a = XATStore(str(Path(directory) / "shared-jobs.sqlite3"))
            store_b = XATStore(str(Path(directory) / "shared-jobs.sqlite3"))
            adapter_a = BlockingAdapter()
            adapter_b = BlockingAdapter()
            manager_a = XATJobManager(store_a, lambda: adapter_a)
            manager_b = XATJobManager(store_b, lambda: adapter_b)
            try:
                first_job = await manager_a.submit(XATRunRequest(
                    seeds=[1], task_ids=["XAT-01-ARITH-001"]
                ))
                await asyncio.wait_for(adapter_a.started.wait(), timeout=2)
                self.assertEqual(store_a.get_job(first_job)["status"], "running")

                second_job = await manager_b.submit(XATRunRequest(
                    seeds=[2], task_ids=["XAT-01-ARITH-001"]
                ))
                await asyncio.sleep(0.1)
                self.assertEqual(store_a.get_job(first_job)["status"], "running")
                self.assertEqual(store_a.get_job(second_job)["status"], "queued")
                self.assertFalse(adapter_b.started.is_set())

                # Gracefully stop the active owner while its first job is
                # running. It must finish that job, leave the queued job intact,
                # release the lease, and let the waiting process take over.
                stopping_owner = asyncio.create_task(manager_a.stop())
                await asyncio.sleep(0.05)
                adapter_a.release.set()
                await asyncio.wait_for(stopping_owner, timeout=5)
                await asyncio.wait_for(adapter_b.started.wait(), timeout=5)
                adapter_b.release.set()
                for _ in range(400):
                    first = store_a.get_job(first_job)
                    second = store_a.get_job(second_job)
                    if first and second and first["status"] == second["status"] == "completed":
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(first["status"], "completed", first)
                self.assertEqual(second["status"], "completed", second)
                self.assertTrue(adapter_b.started.is_set())
            finally:
                adapter_a.release.set()
                adapter_b.release.set()
                await manager_b.stop()
                await manager_a.stop()

    async def test_job_worker_lease_fencing_is_monotonic_after_release(self):
        with tempfile.TemporaryDirectory() as directory:
            store = XATStore(str(Path(directory) / "worker-leases.sqlite3"))
            store.initialize()
            first = store.claim_job_worker_lease(owner_id="process-a", lease_seconds=30)
            self.assertIsNotNone(first)
            self.assertTrue(store.release_job_worker_lease(lease_token=first["lease_token"]))
            second = store.claim_job_worker_lease(owner_id="process-b", lease_seconds=30)
            self.assertIsNotNone(second)
            self.assertEqual(second["fencing_token"], first["fencing_token"] + 1)

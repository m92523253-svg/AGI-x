"""Bounded asynchronous AGI-XAT job worker backed by SQLite."""
from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Callable

from .kernel import CognitiveKernel
from .models import RunStatus, XATRunRequest
from .storage import XATStore


logger = logging.getLogger("agix_xat.jobs")


class XATJobManager:
    def __init__(
        self,
        store: XATStore,
        adapter_getter: Callable[[], object | None],
        *,
        max_pending: int = 20,
        max_attempts: int = 2,
        memory_manager_getter: Callable[[], object | None] | None = None,
    ):
        self.store = store
        self.adapter_getter = adapter_getter
        self.memory_manager_getter = memory_manager_getter or (lambda: None)
        self.max_pending = max(1, min(max_pending, 100))
        self.max_attempts = max(1, min(max_attempts, 3))
        self._worker_task: asyncio.Task | None = None
        self._wake_event: asyncio.Event | None = None
        self._stopping = False
        self._owner_id = str(uuid.uuid4())
        self._worker_name = "default"
        self._worker_lease_seconds = 60
        self._worker_lease_token: str | None = None
        self._heartbeat_task: asyncio.Task | None = None
        self._lease_retry_task: asyncio.Task | None = None
        self._lease_lost = False

    async def start(self) -> None:
        if self._worker_task is not None and not self._worker_task.done():
            return
        if self._worker_lease_token is not None:
            self.store.release_job_worker_lease(
                lease_token=self._worker_lease_token, worker_name=self._worker_name
            )
            self._worker_lease_token = None
        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None
        self._stopping = False
        self.store.initialize()
        lease = self.store.claim_job_worker_lease(
            owner_id=self._owner_id, worker_name=self._worker_name,
            lease_seconds=self._worker_lease_seconds,
        )
        if lease is None:
            # Another API process owns the shared SQLite queue. Enqueue remains
            # available to this process; the active owner will consume the job.
            logger.info("AGI-XAT queue worker is already active in another process")
            if self._lease_retry_task is None or self._lease_retry_task.done():
                self._lease_retry_task = asyncio.create_task(
                    self._retry_worker_lease(), name="agix-xat-worker-lease-retry"
                )
            return
        self._worker_lease_token = lease["lease_token"]
        self._lease_lost = False
        recovery = self.store.recover_interrupted_jobs(self.max_attempts)
        if recovery["requeued"] or recovery["failed"]:
            logger.warning("Recovered interrupted AGI-XAT jobs: %s", recovery)
        self._wake_event = asyncio.Event()
        self._worker_task = asyncio.create_task(self._worker_loop(), name="agix-xat-worker")
        self._heartbeat_task = asyncio.create_task(
            self._heartbeat_loop(), name="agix-xat-worker-lease-heartbeat"
        )
        self._wake_event.set()

    async def stop(self) -> None:
        self._stopping = True
        if self._lease_retry_task is not None:
            self._lease_retry_task.cancel()
            try:
                await self._lease_retry_task
            except asyncio.CancelledError:
                pass
        self._lease_retry_task = None
        if self._wake_event is not None:
            self._wake_event.set()
        if self._worker_task is not None:
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        self._worker_task = None
        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        self._heartbeat_task = None
        if self._worker_lease_token is not None:
            self.store.release_job_worker_lease(
                lease_token=self._worker_lease_token, worker_name=self._worker_name
            )
        self._worker_lease_token = None
        self._wake_event = None

    async def _retry_worker_lease(self) -> None:
        """Take over automatically after the current worker releases or expires."""
        while not self._stopping and self._worker_lease_token is None:
            await asyncio.sleep(2.0)
            if self._stopping:
                return
            await self.start()
            if self._worker_lease_token is not None:
                return

    async def _heartbeat_loop(self) -> None:
        interval = max(3.0, self._worker_lease_seconds / 3)
        # Keep renewing during graceful shutdown until the active job has
        # finished; otherwise a long task could outlive its lease and be
        # recovered by a second process while this worker is still executing.
        while self._worker_lease_token is not None:
            await asyncio.sleep(interval)
            try:
                renewed = self.store.renew_job_worker_lease(
                    lease_token=self._worker_lease_token,
                    worker_name=self._worker_name,
                    lease_seconds=self._worker_lease_seconds,
                )
            except Exception:
                renewed = False
            if not renewed:
                self._lease_lost = True
                logger.error("AGI-XAT queue worker lease lost; stopping stale worker")
                if self._wake_event is not None:
                    self._wake_event.set()
                if self._worker_task is not None and not self._worker_task.done():
                    self._worker_task.cancel()
                return

    async def submit(self, request: XATRunRequest) -> str:
        await self.start()
        job_id = str(uuid.uuid4())
        self.store.enqueue_job(job_id, request, max_pending=self.max_pending)
        if self._wake_event is not None:
            self._wake_event.set()
        return job_id

    async def _worker_loop(self) -> None:
        while not self._stopping and not self._lease_lost:
            try:
                renewed = (
                    self._worker_lease_token is not None
                    and self.store.renew_job_worker_lease(
                        lease_token=self._worker_lease_token,
                        worker_name=self._worker_name,
                        lease_seconds=self._worker_lease_seconds,
                    )
                )
            except Exception:
                renewed = False
            if not renewed:
                self._lease_lost = True
                return
            job = self.store.claim_next_job(self.max_attempts)
            if job is None:
                if self._wake_event is None:
                    return
                self._wake_event.clear()
                try:
                    await asyncio.wait_for(self._wake_event.wait(), timeout=1.0)
                except asyncio.TimeoutError:
                    pass
                continue

            job_id = job["job_id"]
            try:
                existing = self.store.get(job_id)
                if existing is not None and existing.status == RunStatus.COMPLETED:
                    if existing.attempts and self.store.get_metacognitive_report(job_id) is None:
                        CognitiveKernel(
                            self.store,
                            memory_manager=self.memory_manager_getter(),
                        ).assess_existing(existing)
                    self.store.complete_job(job_id, existing.run_id)
                    continue
                if existing is not None and existing.status == RunStatus.INVALID:
                    self.store.fail_job(job_id, "persisted run is invalid; inspect the run evidence")
                    continue
                adapter = self.adapter_getter()
                if adapter is None:
                    raise RuntimeError("AGI-XAT runtime adapter is not configured")
                request = XATRunRequest.model_validate_json(job["request_json"])
                kernel = CognitiveKernel(
                    self.store,
                    memory_manager=self.memory_manager_getter(),
                )
                result = await kernel.run(
                    adapter,
                    seeds=request.seeds,
                    selected_task_ids=request.task_ids,
                    budget=request.budget,
                    run_id=job_id,
                )
                if result.run.status == RunStatus.COMPLETED:
                    self.store.complete_job(job_id, result.run.run_id)
                else:
                    self.store.fail_job(
                        job_id,
                        f"run did not complete successfully: {result.run.status.value}",
                    )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                existing = self.store.get(job_id)
                if existing is not None and existing.status == RunStatus.COMPLETED:
                    if not existing.attempts or self.store.get_metacognitive_report(job_id) is not None:
                        self.store.complete_job(job_id, existing.run_id)
                        continue
                message = f"{type(exc).__name__}: job execution failed; inspect service-side diagnostics"
                logger.error("AGI-XAT job %s failed (%s)", job_id, type(exc).__name__)
                if self.store.retry_job(job_id, message, max_attempts=self.max_attempts):
                    if self._wake_event is not None:
                        self._wake_event.set()
                else:
                    self.store.fail_job(job_id, message)

    def get(self, job_id: str):
        return self.store.get_job(job_id)

    def list(self, limit: int = 50):
        return self.store.list_jobs(limit)

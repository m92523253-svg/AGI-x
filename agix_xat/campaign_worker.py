"""Lease-fenced worker for explicitly activated, bounded research campaigns.

A journal entry left in 'started' after a crash is treated as uncertain. The
worker reconciles it against the durable campaign checkpoint; it never blindly
replays a possibly completed model/tool activity.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Callable

from .kernel import CognitiveKernel
from .research import (
    CampaignStatus, MilestoneStatus, ResearchCoordinator, ResearchCampaign,
)
from .storage import XATStore

logger = logging.getLogger("agix_xat.campaign_worker")


class CampaignActivityRecorder:
    """Context-local recorder for model/tool calls inside one campaign attempt."""

    def __init__(self, store, campaign_id: str, workspace: str, lease_token: str, fencing_token: int, parent_key: str):
        self.store = store
        self.campaign_id = campaign_id
        self.workspace = workspace
        self.lease_token = lease_token
        self.fencing_token = fencing_token
        self.parent_key = parent_key
        self.counter = 0
        self._replayed: dict[str, dict] = {}

    async def start(self, kind: str, name: str, intent: dict) -> str:
        self.counter += 1
        key = f"{self.parent_key}:op:{self.counter}:{kind}:{name}"
        current_intent = {"kind": kind, "name": name, **intent}
        entry = self.store.begin_campaign_activity(
            str(uuid.uuid4()), self.campaign_id, self.workspace, key,
            lease_token=self.lease_token, fencing_token=self.fencing_token,
            intent=current_intent,
        )
        if entry.get("reused") and entry.get("intent_json"):
            recorded_intent = __import__("json").loads(entry["intent_json"])
            if recorded_intent != current_intent:
                raise RuntimeError("activity replay intent does not match the recorded operation")
        if entry.get("status") == "completed":
            raw = entry.get("result_json")
            digest = entry.get("result_sha256")
            if not raw or not digest:
                raise RuntimeError("completed activity has no replayable result")
            actual_digest = __import__("hashlib").sha256(raw.encode("utf-8")).hexdigest()
            if actual_digest != digest:
                raise RuntimeError("activity replay result integrity check failed")
            self._replayed[key] = __import__("json").loads(raw)
        elif entry.get("status") != "started" or entry.get("reused"):
            raise RuntimeError("activity outcome is not safe to replay")
        return key

    async def replay(self, activity_key: str):
        return self._replayed.get(activity_key)

    async def finish(self, activity_key: str, status: str, result: dict) -> None:
        self.store.finish_campaign_activity(
            self.campaign_id, activity_key, lease_token=self.lease_token,
            status=status, result=result,
        )


def _next_attempt_key(campaign: ResearchCampaign) -> tuple[str, str] | None:
    completed_ids = {
        item.milestone_id for item in campaign.milestones
        if item.status == MilestoneStatus.COMPLETED
    }
    milestone = next(
        (item for item in campaign.milestones if item.status == MilestoneStatus.RUNNING),
        None,
    )
    if milestone is None:
        milestone = next(
            (item for item in campaign.milestones
             if item.status == MilestoneStatus.PENDING
             and set(item.depends_on).issubset(completed_ids)),
            None,
        )
    if milestone is None:
        return None
    if milestone.current_attempt_key:
        return milestone.milestone_id, milestone.current_attempt_key
    for repetition in range(1, milestone.repetitions + 1):
        for task_id in milestone.task_ids:
            for seed in milestone.seeds:
                key = f"{repetition}|{task_id}|{seed}"
                if key not in set(milestone.completed_attempt_keys):
                    return milestone.milestone_id, key
    return milestone.milestone_id, "milestone-finalization"


class ResearchCampaignWorker:
    """Single-host worker; SQLite leases fence stale writers and bound each advance."""

    def __init__(
        self, store: XATStore, adapter_getter: Callable[[], object | None],
        memory_manager_getter: Callable[[], object | None] | None = None,
        *, owner_id: str | None = None, poll_seconds: float = 1.0,
        lease_seconds: int = 60,
    ):
        self.store = store
        self.adapter_getter = adapter_getter
        self.memory_manager_getter = memory_manager_getter or (lambda: None)
        self.owner_id = owner_id or f"campaign-worker-{uuid.uuid4()}"
        self.poll_seconds = max(0.25, min(float(poll_seconds), 10.0))
        self.lease_seconds = max(10, min(int(lease_seconds), 300))
        self._task: asyncio.Task | None = None
        self._stopping = False
        self.store.initialize()

    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._stopping = False
        self._task = asyncio.create_task(self._loop(), name="agix-xat-campaign-worker")

    async def stop(self) -> None:
        self._stopping = True
        if self._task is not None:
            await self._task
        self._task = None

    async def _loop(self) -> None:
        while not self._stopping:
            worked = False
            for item in self.store.list_active_campaigns(limit=50):
                if self._stopping:
                    break
                try:
                    if await self._advance_one(item["campaign_id"], item["workspace"]):
                        worked = True
                except Exception as exc:
                    logger.error("Campaign worker step failed (%s)", type(exc).__name__)
            if not worked:
                try:
                    await asyncio.wait_for(asyncio.sleep(self.poll_seconds), timeout=self.poll_seconds + 1)
                except asyncio.TimeoutError:
                    pass

    async def _heartbeat(self, campaign_id: str, lease_token: str, lost: asyncio.Event) -> None:
        interval = max(3.0, self.lease_seconds / 3)
        while not lost.is_set():
            try:
                await asyncio.wait_for(lost.wait(), timeout=interval)
                return
            except asyncio.TimeoutError:
                if not self.store.renew_campaign_lease(
                    campaign_id, lease_token=lease_token, lease_seconds=self.lease_seconds
                ):
                    lost.set()
                    return

    async def _advance_one(self, campaign_id: str, workspace: str) -> bool:
        lease = self.store.claim_campaign_lease(
            campaign_id, workspace=workspace, owner_id=self.owner_id,
            lease_seconds=self.lease_seconds,
        )
        if lease is None:
            return False
        token = lease["lease_token"]
        fence = lease["fencing_token"]
        lost = asyncio.Event()
        heartbeat = asyncio.create_task(self._heartbeat(campaign_id, token, lost))
        coordinator = ResearchCoordinator(
            self.store, CognitiveKernel(self.store, memory_manager=self.memory_manager_getter()),
            lease_token=token,
        )
        try:
            campaign = coordinator.get(campaign_id, workspace=workspace)
            if campaign is None or campaign.status != CampaignStatus.ACTIVE:
                return True
            next_item = _next_attempt_key(campaign)
            if next_item is None:
                await coordinator.advance(campaign_id, self.adapter_getter(), workspace=workspace)
                return True
            milestone_id, attempt_key = next_item
            activity_key = f"{milestone_id}:{attempt_key}"
            activity_rows = self.store.list_campaign_activities(campaign_id, workspace=workspace)
            prior = next((entry for entry in activity_rows if entry["activity_key"] == activity_key), None)
            resume_existing = False
            if prior and prior["status"] == "started":
                completed = any(
                    m.milestone_id == milestone_id and attempt_key in m.completed_attempt_keys
                    for m in campaign.milestones
                )
                if completed:
                    self.store.finish_campaign_activity(
                        campaign_id, activity_key, lease_token=token, status="completed",
                        result={"reconciled_from_campaign_checkpoint": True},
                    )
                    return True
                nested = [
                    entry for entry in activity_rows
                    if entry["activity_key"].startswith(activity_key + ":op:")
                ]
                # Completed sub-operations can be replayed by their stable keys.
                # An unfinished/failed sub-operation has an ambiguous external outcome:
                # stop and require reconciliation rather than issue it again.
                if any(entry["status"] != "completed" for entry in nested):
                    for active in activity_rows:
                        if active["status"] == "started":
                            self.store.finish_campaign_activity(
                                campaign_id, active["activity_key"], lease_token=token,
                                status="uncertain",
                                result={"reason": "interrupted_suboperation_requires_reconciliation"},
                            )
                    coordinator.pause(campaign_id, workspace=workspace, actor="recovery-guard")
                    return True
                resume_existing = True
            if prior and prior["status"] in {"uncertain", "failed"}:
                coordinator.pause(campaign_id, workspace=workspace, actor="recovery-guard")
                return True
            if prior and prior["status"] == "completed":
                completed = any(
                    m.milestone_id == milestone_id and attempt_key in m.completed_attempt_keys
                    for m in campaign.milestones
                )
                if not completed:
                    coordinator.pause(campaign_id, workspace=workspace, actor="journal-reconciliation")
                    return True
                return True

            if not resume_existing:
                intent = {
                    "campaign_revision": campaign.revision,
                    "milestone_id": milestone_id,
                    "attempt_key": attempt_key,
                    "fencing_token": fence,
                    "operation": "one_bounded_research_coordinator_advance",
                }
                self.store.begin_campaign_activity(
                    str(uuid.uuid4()), campaign_id, workspace, activity_key,
                    lease_token=token, fencing_token=fence, intent=intent,
                )
            adapter = self.adapter_getter()
            if adapter is None:
                self.store.finish_campaign_activity(
                    campaign_id, activity_key, lease_token=token, status="failed",
                    result={"reason": "no_model_provider_configured"},
                )
                coordinator.pause(campaign_id, workspace=workspace, actor="provider-unavailable")
                return True
            from .runtime_adapter import _ACTIVE_ACTIVITY_RECORDER
            recorder = CampaignActivityRecorder(
                self.store, campaign_id, workspace, token, fence, activity_key
            )
            recorder_context = _ACTIVE_ACTIVITY_RECORDER.set(recorder)
            try:
                result = await coordinator.advance(campaign_id, adapter, workspace=workspace)
            finally:
                _ACTIVE_ACTIVITY_RECORDER.reset(recorder_context)
            if lost.is_set():
                raise RuntimeError("campaign lease lost during model execution")
            self.store.finish_campaign_activity(
                campaign_id, activity_key, lease_token=token, status="completed",
                result={
                    "action": result.action,
                    "executed_run_id": result.executed_run_id,
                    "campaign_revision": result.campaign.revision,
                },
            )
            return True
        except Exception as exc:
            logger.error("Campaign %s activity unresolved (%s)", campaign_id, type(exc).__name__)
            try:
                activities = self.store.list_campaign_activities(campaign_id, workspace=workspace)
                for active in activities:
                    if active["status"] == "started":
                        self.store.finish_campaign_activity(
                            campaign_id, active["activity_key"], lease_token=token,
                            status="uncertain", result={"reason": type(exc).__name__},
                        )
                coordinator.pause(campaign_id, workspace=workspace, actor="worker-error-guard")
            except Exception:
                pass
            return True
        finally:
            lost.set()
            heartbeat.cancel()
            try:
                await heartbeat
            except asyncio.CancelledError:
                pass
            self.store.release_campaign_lease(campaign_id, lease_token=token)

"""Bounded, resumable multi-stage research campaigns."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from enum import Enum
from statistics import mean
from typing import Sequence

from pydantic import BaseModel, Field

from .kernel import CognitiveKernel, CognitiveRunResult
from .models import AttemptResult, Budget, HypothesisStatus, utc_now
from .storage import XATStore
from .tasks import task_ids as frozen_task_ids


class CampaignStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class MilestoneStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    BLOCKED = "blocked"


def _safe_budget() -> Budget:
    return Budget(
        wall_time_seconds=180,
        max_tool_calls=8,
        max_model_calls=4,
        max_tokens=4096,
        max_output_chars=12000,
    )


class ResearchMilestoneSpec(BaseModel):
    milestone_id: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=500)
    objective: str = Field(min_length=1, max_length=4000)
    task_ids: list[str] = Field(min_length=1, max_length=5)
    seeds: list[int] = Field(min_length=1, max_length=5)
    repetitions: int = Field(default=2, ge=1, le=3)
    depends_on: list[str] = Field(default_factory=list)
    hypothesis_ids: list[str] = Field(default_factory=list)
    min_mean_score: float = Field(default=1.0, ge=0.0, le=1.0)
    min_success_rate: float = Field(default=1.0, ge=0.0, le=1.0)
    require_repeat_stability: bool = True
    budget: Budget = Field(default_factory=_safe_budget)


class ResearchMilestone(ResearchMilestoneSpec):
    status: MilestoneStatus = MilestoneStatus.PENDING
    completed_attempt_keys: list[str] = Field(default_factory=list)
    current_attempt_key: str | None = None
    current_run_id: str | None = None
    run_ids: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    next_action: str = "awaiting_dependencies"


class ResearchCampaignSpec(BaseModel):
    campaign_id: str = Field(min_length=1, max_length=200)
    workspace: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=500)
    objective: str = Field(min_length=1, max_length=10000)
    milestones: list[ResearchMilestoneSpec] = Field(min_length=1, max_length=10)
    max_total_attempts: int = Field(default=20, ge=1, le=200)
    max_total_wall_time_seconds: int = Field(default=3600, ge=1, le=86400)
    max_total_model_calls: int = Field(default=80, ge=1, le=500)
    max_total_tool_calls: int = Field(default=160, ge=1, le=1000)
    auto_update_hypotheses: bool = False


class ResearchCampaign(BaseModel):
    campaign_id: str
    workspace: str
    title: str
    objective: str
    milestones: list[ResearchMilestone]
    status: CampaignStatus = CampaignStatus.DRAFT
    max_total_attempts: int
    max_total_wall_time_seconds: int
    max_total_model_calls: int
    max_total_tool_calls: int
    auto_update_hypotheses: bool = False
    total_attempts: int = 0
    total_wall_time_seconds: float = 0.0
    total_model_calls: int = 0
    total_tool_calls: int = 0
    model_identities: list[str] = Field(default_factory=list)
    next_action: str = "ready_to_start"
    revision: int = 1
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class CampaignAdvanceResult(BaseModel):
    campaign: ResearchCampaign
    executed_run_id: str | None = None
    executed_attempt: AttemptResult | None = None
    action: str


class ResearchCoordinator:
    """Advance one bounded task attempt at a time; resume via stable run/checkpoint IDs."""

    def __init__(self, store: XATStore, kernel: CognitiveKernel, *, lease_token: str | None = None):
        self.store = store
        self.kernel = kernel
        self.lease_token = lease_token
        self.store.initialize()

    def activate(self, campaign_id: str, *, workspace: str, actor: str = "operator") -> ResearchCampaign:
        campaign = self._require(campaign_id, workspace)
        if campaign.status != CampaignStatus.DRAFT:
            raise ValueError("only a draft campaign can be explicitly activated")
        updated = campaign.model_copy(update={
            "status": CampaignStatus.ACTIVE,
            "next_action": "activated_by_operator",
        })
        return self._save(updated, campaign.revision, actor, "campaign_explicitly_activated")

    def create(self, spec: ResearchCampaignSpec, *, actor: str = "research-owner") -> ResearchCampaign:
        ids = [item.milestone_id for item in spec.milestones]
        if len(set(ids)) != len(ids):
            raise ValueError("milestone IDs must be unique")
        known_tasks = set(frozen_task_ids())
        total_attempts = 0
        planned_wall_time = 0
        planned_model_calls = 0
        planned_tool_calls = 0
        for milestone in spec.milestones:
            if len(set(milestone.task_ids)) != len(milestone.task_ids):
                raise ValueError(f"duplicate task ID in milestone {milestone.milestone_id}")
            if len(set(milestone.seeds)) != len(milestone.seeds):
                raise ValueError(f"duplicate seed in milestone {milestone.milestone_id}")
            if set(milestone.task_ids) - known_tasks:
                raise ValueError(f"unknown frozen task ID in milestone {milestone.milestone_id}")
            if set(milestone.depends_on) - set(ids) or milestone.milestone_id in milestone.depends_on:
                raise ValueError(f"invalid milestone dependency in {milestone.milestone_id}")
            budget = milestone.budget
            if (
                budget.wall_time_seconds > 180 or budget.max_model_calls > 4
                or budget.max_tool_calls > 8 or budget.max_tokens > 4096
                or budget.max_output_chars > 12000
            ):
                raise ValueError("milestone budget exceeds fixed per-attempt safety limits")
            planned = len(milestone.task_ids) * len(milestone.seeds) * milestone.repetitions
            if planned > 50:
                raise ValueError(f"milestone {milestone.milestone_id} exceeds 50 planned attempts")
            total_attempts += planned
            planned_wall_time += planned * budget.wall_time_seconds
            planned_model_calls += planned * budget.max_model_calls
            planned_tool_calls += planned * budget.max_tool_calls
        if total_attempts > spec.max_total_attempts:
            raise ValueError("campaign planned attempts exceed max_total_attempts")
        if planned_wall_time > spec.max_total_wall_time_seconds:
            raise ValueError("campaign planned wall-time budget exceeds max_total_wall_time_seconds")
        if planned_model_calls > spec.max_total_model_calls:
            raise ValueError("campaign planned model calls exceed max_total_model_calls")
        if planned_tool_calls > spec.max_total_tool_calls:
            raise ValueError("campaign planned tool calls exceed max_total_tool_calls")

        # Validate the dependency graph is acyclic before storing any work.
        graph = {item.milestone_id: set(item.depends_on) for item in spec.milestones}
        visited, active = set(), set()

        def visit(node):
            if node in active:
                raise ValueError("milestone dependency graph contains a cycle")
            if node in visited:
                return
            active.add(node)
            for dependency in graph[node]:
                visit(dependency)
            active.remove(node)
            visited.add(node)

        for node in graph:
            visit(node)

        campaign = ResearchCampaign(
            campaign_id=spec.campaign_id,
            workspace=spec.workspace,
            title=spec.title,
            objective=spec.objective,
            milestones=[ResearchMilestone(**item.model_dump()) for item in spec.milestones],
            max_total_attempts=spec.max_total_attempts,
            max_total_wall_time_seconds=spec.max_total_wall_time_seconds,
            max_total_model_calls=spec.max_total_model_calls,
            max_total_tool_calls=spec.max_total_tool_calls,
            auto_update_hypotheses=spec.auto_update_hypotheses,
        )
        self.store.create_campaign(campaign, actor=actor, note="campaign_created")
        return campaign

    def get(self, campaign_id: str, *, workspace: str) -> ResearchCampaign | None:
        record = self.store.get_campaign(campaign_id, workspace=workspace)
        return ResearchCampaign.model_validate(record) if record is not None else None

    def list(self, workspace: str, limit: int = 50) -> list[ResearchCampaign]:
        return [ResearchCampaign.model_validate(item) for item in self.store.list_campaigns(workspace, limit=limit)]

    def pause(self, campaign_id: str, *, workspace: str, actor: str = "user") -> ResearchCampaign:
        campaign = self._require(campaign_id, workspace)
        if self.lease_token is None:
            # An operator pause revokes the current worker lease. Its fencing token
            # can no longer commit after this point.
            self.store.revoke_campaign_lease(campaign_id)
        if campaign.status in {CampaignStatus.COMPLETED, CampaignStatus.BLOCKED}:
            raise ValueError(f"campaign cannot be paused from status {campaign.status}")
        updated = campaign.model_copy(update={
            "status": CampaignStatus.PAUSED,
            "next_action": "paused_by_operator",
        })
        return self._save(updated, campaign.revision, actor, "campaign_paused")

    def resume(self, campaign_id: str, *, workspace: str, actor: str = "user") -> ResearchCampaign:
        campaign = self._require(campaign_id, workspace)
        if campaign.status != CampaignStatus.PAUSED:
            raise ValueError("only a paused campaign can be resumed")
        updated = campaign.model_copy(update={
            "status": CampaignStatus.ACTIVE,
            "next_action": "resume_from_persisted_checkpoint",
        })
        return self._save(updated, campaign.revision, actor, "campaign_resumed")

    async def advance(
        self, campaign_id: str, adapter, *, workspace: str,
    ) -> CampaignAdvanceResult:
        campaign = self._require(campaign_id, workspace)
        if campaign.status == CampaignStatus.DRAFT:
            return CampaignAdvanceResult(campaign=campaign, action="campaign_requires_explicit_activation")
        if campaign.status in {CampaignStatus.PAUSED, CampaignStatus.COMPLETED, CampaignStatus.BLOCKED}:
            return CampaignAdvanceResult(campaign=campaign, action=f"campaign_{campaign.status.value}")

        if (
            campaign.total_attempts >= campaign.max_total_attempts
            or campaign.total_wall_time_seconds >= campaign.max_total_wall_time_seconds
            or campaign.total_model_calls >= campaign.max_total_model_calls
            or campaign.total_tool_calls >= campaign.max_total_tool_calls
        ):
            updated = campaign.model_copy(update={
                "status": CampaignStatus.PAUSED,
                "next_action": "campaign_resource_budget_exhausted",
            })
            updated = self._save(updated, campaign.revision, "research-coordinator", "campaign_budget_exhausted")
            return CampaignAdvanceResult(campaign=updated, action="budget_exhausted")

        milestone_index = next(
            (i for i, item in enumerate(campaign.milestones) if item.status == MilestoneStatus.RUNNING),
            None,
        )
        if milestone_index is None:
            completed_ids = {
                item.milestone_id for item in campaign.milestones
                if item.status == MilestoneStatus.COMPLETED
            }
            milestone_index = next((
                i for i, item in enumerate(campaign.milestones)
                if item.status == MilestoneStatus.PENDING
                and set(item.depends_on).issubset(completed_ids)
            ), None)
        if milestone_index is None:
            all_completed = all(
                item.status == MilestoneStatus.COMPLETED for item in campaign.milestones
            )
            updated = campaign.model_copy(update={
                "status": CampaignStatus.COMPLETED if all_completed else CampaignStatus.BLOCKED,
                "next_action": "all_milestones_completed" if all_completed else "blocked_by_dependencies_or_failed_milestone",
            })
            updated = self._save(updated, campaign.revision, "research-coordinator", "campaign_terminal_state")
            return CampaignAdvanceResult(campaign=updated, action=updated.status.value)

        milestones = list(campaign.milestones)
        milestone = milestones[milestone_index]
        if milestone.status == MilestoneStatus.PENDING:
            milestone = milestone.model_copy(update={
                "status": MilestoneStatus.RUNNING,
                "next_action": "executing_first_attempt",
            })
            milestones[milestone_index] = milestone
            campaign = self._save(
                campaign.model_copy(update={"milestones": milestones, "status": CampaignStatus.ACTIVE}),
                campaign.revision, "research-coordinator", "milestone_started",
            )
            milestones = list(campaign.milestones)
            milestone = milestones[milestone_index]

        if milestone.current_run_id is None:
            budget = milestone.budget
            if (
                campaign.total_attempts + 1 > campaign.max_total_attempts
                or campaign.total_wall_time_seconds + budget.wall_time_seconds > campaign.max_total_wall_time_seconds
                or campaign.total_model_calls + budget.max_model_calls > campaign.max_total_model_calls
                or campaign.total_tool_calls + budget.max_tool_calls > campaign.max_total_tool_calls
            ):
                updated = campaign.model_copy(update={
                    "status": CampaignStatus.PAUSED,
                    "next_action": "next_attempt_would_exceed_campaign_budget",
                })
                updated = self._save(
                    updated, campaign.revision, "research-coordinator",
                    "campaign_budget_reserve_rejected",
                )
                return CampaignAdvanceResult(campaign=updated, action="budget_reserve_rejected")

        planned = [
            (repetition, task_id, seed)
            for repetition in range(1, milestone.repetitions + 1)
            for task_id in milestone.task_ids
            for seed in milestone.seeds
        ]
        completed = set(milestone.completed_attempt_keys)
        current = None
        if milestone.current_attempt_key:
            current = next((item for item in planned if self._attempt_key(*item) == milestone.current_attempt_key), None)
        if current is None:
            current = next((item for item in planned if self._attempt_key(*item) not in completed), None)
        if current is None:
            updated = self._finalize_milestone(campaign, milestone_index)
            return CampaignAdvanceResult(campaign=updated, action="milestone_finalized")

        repetition, task_id, seed = current
        attempt_key = self._attempt_key(repetition, task_id, seed)
        run_id = milestone.current_run_id or (
            f"{campaign.campaign_id}:{milestone.milestone_id}:rep-{repetition}:{task_id}:{seed}"
        )
        if milestone.current_attempt_key is None or milestone.current_run_id is None:
            milestone = milestone.model_copy(update={
                "current_attempt_key": attempt_key,
                "current_run_id": run_id,
                "next_action": f"resume_or_execute:{attempt_key}",
            })
            milestones[milestone_index] = milestone
            campaign = self._save(
                campaign.model_copy(update={"milestones": milestones}),
                campaign.revision, "research-coordinator", "attempt_checkpoint_reserved",
            )

        existing = self.store.get(run_id)
        if existing is not None:
            report = self.store.get_metacognitive_report(run_id)
            if report is None and existing.attempts:
                self.kernel.assess_existing(existing)
            run = existing
        else:
            cognitive_result = await self.kernel.run(
                adapter,
                seeds=[seed],
                selected_task_ids=[task_id],
                budget=milestone.budget,
                run_id=run_id,
            )
            run = cognitive_result.run

        latest = self._require(campaign_id, workspace)
        latest_milestones = list(latest.milestones)
        current_milestone = latest_milestones[milestone_index]
        if run_id not in current_milestone.run_ids:
            current_milestone = current_milestone.model_copy(update={
                "completed_attempt_keys": current_milestone.completed_attempt_keys + [attempt_key],
                "current_attempt_key": None,
                "current_run_id": None,
                "run_ids": current_milestone.run_ids + [run_id],
                "evidence_refs": current_milestone.evidence_refs + [f"agix-xat://runs/{run_id}"],
                "next_action": "continue_remaining_attempts",
            })
            latest_milestones[milestone_index] = current_milestone
            attempts = run.attempts
            duration = sum(max(0.0, (x.completed_at - x.started_at).total_seconds()) for x in attempts)
            model_calls = sum(int(x.evidence.get("attempted_turns", 0)) for x in attempts)
            tool_calls = sum(x.tool_calls for x in attempts)
            identities = set(latest.model_identities) | set(run.config.get("model_identities", []))
            latest = latest.model_copy(update={
                "milestones": latest_milestones,
                "total_attempts": latest.total_attempts + len(attempts),
                "total_wall_time_seconds": latest.total_wall_time_seconds + duration,
                "total_model_calls": latest.total_model_calls + model_calls,
                "total_tool_calls": latest.total_tool_calls + tool_calls,
                "model_identities": sorted(identities),
            })

        planned_keys = {self._attempt_key(*item) for item in planned}
        completed_keys = set(latest.milestones[milestone_index].completed_attempt_keys)
        if planned_keys.issubset(completed_keys):
            latest = self._finalize_milestone(latest, milestone_index, persist=False)
        else:
            latest = latest.model_copy(update={
                "next_action": f"advance_milestone:{milestone.milestone_id}",
            })
        if all(item.status == MilestoneStatus.COMPLETED for item in latest.milestones):
            latest = latest.model_copy(update={
                "status": CampaignStatus.COMPLETED,
                "next_action": "all_milestones_completed",
            })
        elif any(item.status == MilestoneStatus.BLOCKED for item in latest.milestones):
            latest = latest.model_copy(update={
                "status": CampaignStatus.BLOCKED,
                "next_action": "review_blocked_milestone",
            })
        else:
            latest = latest.model_copy(update={"status": CampaignStatus.ACTIVE})
        latest = self._save(
            latest, latest.revision, "research-coordinator",
            f"attempt_completed:{attempt_key}",
        )
        return CampaignAdvanceResult(
            campaign=latest,
            executed_run_id=run_id,
            executed_attempt=run.attempts[0] if run.attempts else None,
            action="attempt_completed",
        )

    async def run_bounded(
        self, campaign_id: str, adapter, *, workspace: str, max_advances: int = 3,
    ) -> list[CampaignAdvanceResult]:
        max_advances = max(1, min(int(max_advances), 5))
        results = []
        for _ in range(max_advances):
            result = await self.advance(campaign_id, adapter, workspace=workspace)
            results.append(result)
            if result.campaign.status in {
                CampaignStatus.PAUSED, CampaignStatus.COMPLETED, CampaignStatus.BLOCKED,
            }:
                break
        return results

    def _finalize_milestone(
        self, campaign: ResearchCampaign, milestone_index: int, *, persist: bool = True,
    ) -> ResearchCampaign:
        milestone = campaign.milestones[milestone_index]
        runs = [self.store.get(run_id) for run_id in milestone.run_ids]
        attempts = [
            attempt for run in runs if run is not None for attempt in run.attempts
        ]
        if not attempts:
            status = MilestoneStatus.BLOCKED
            mean_score = success_rate = 0.0
            stable = False
        else:
            mean_score = mean(item.score for item in attempts)
            success_rate = sum(item.status.value == "success" for item in attempts) / len(attempts)
            repeated = defaultdict(set)
            for item in attempts:
                repeated[(item.task_id, item.seed)].add((item.status.value, item.score))
            stable = all(len(values) == 1 for values in repeated.values())
            passed = (
                mean_score >= milestone.min_mean_score
                and success_rate >= milestone.min_success_rate
                and (stable or not milestone.require_repeat_stability)
            )
            status = MilestoneStatus.COMPLETED if passed else MilestoneStatus.BLOCKED
        evidence_refs = list(milestone.evidence_refs)
        if status == MilestoneStatus.COMPLETED:
            next_action = "milestone_acceptance_passed"
        else:
            next_action = "review_evidence_and_revise_hypothesis"
        updated_milestone = milestone.model_copy(update={
            "status": status,
            "evidence_refs": evidence_refs,
            "next_action": next_action,
        })
        milestones = list(campaign.milestones)
        milestones[milestone_index] = updated_milestone
        updated = campaign.model_copy(update={"milestones": milestones})
        if campaign.auto_update_hypotheses:
            for hypothesis_id in milestone.hypothesis_ids:
                hypothesis = self.store.get_hypothesis(
                    hypothesis_id, workspace=campaign.workspace
                )
                if hypothesis is None or hypothesis.status in {
                    HypothesisStatus.SUPPORTED, HypothesisStatus.REFUTED,
                    HypothesisStatus.INCONCLUSIVE,
                }:
                    continue
                final_status = (
                    HypothesisStatus.SUPPORTED if status == MilestoneStatus.COMPLETED
                    else HypothesisStatus.INCONCLUSIVE
                )
                self.store.update_hypothesis(
                    hypothesis_id, campaign.workspace,
                    expected_revision=hypothesis.revision,
                    status=final_status,
                    confidence=mean_score,
                    evidence_refs=evidence_refs,
                    related_run_ids=milestone.run_ids,
                    related_task_ids=milestone.task_ids,
                    actor="research-coordinator",
                    note=f"campaign_milestone_{status}",
                )
        if persist:
            return self._save(updated, campaign.revision, "research-coordinator", f"milestone_{status}")
        return updated

    def _require(self, campaign_id: str, workspace: str) -> ResearchCampaign:
        campaign = self.store.get_campaign(campaign_id, workspace=workspace)
        if campaign is None:
            raise KeyError(campaign_id)
        return ResearchCampaign.model_validate(campaign)

    def _save(
        self, campaign: ResearchCampaign, expected_revision: int,
        actor: str, note: str,
    ) -> ResearchCampaign:
        updated = campaign.model_copy(update={
            "revision": expected_revision + 1,
            "updated_at": utc_now(),
        })
        self.store.update_campaign(
            updated, expected_revision=expected_revision, actor=actor, note=note,
            lease_token=self.lease_token,
        )
        return updated

    @staticmethod
    def _attempt_key(repetition: int, task_id: str, seed: int) -> str:
        return f"{repetition}|{task_id}|{seed}"

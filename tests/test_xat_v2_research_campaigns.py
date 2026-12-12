import re

import pytest

from agix_xat.kernel import CognitiveKernel
from agix_xat.models import (
    AgentResponse, AttemptResult, HypothesisStatus, OutcomeStatus, ResearchHypothesis, utc_now,
)
from agix_xat.research import (
    CampaignStatus, MilestoneStatus, ResearchCampaignSpec,
    ResearchCoordinator, ResearchMilestoneSpec,
)
from agix_xat.storage import XATStore
from agix_xat.tasks import build_task


class ResearchAdapter:
    def __init__(self, provider, model):
        self.adapter_id = f"{provider}:{model}"
        self.provider = provider
        self.model = model
        self.calls = 0

    async def execute(self, request, context):
        self.calls += 1
        if request.task_id == "XAT-09-CORRECTION-001":
            output = "20"
        else:
            match = re.search(r"(\d+) \+ (\d+) \* (\d+)", request.prompt)
            a, b, c = map(int, match.groups()) if match else (0, 0, 0)
            output = str(a + b * c)
        return AgentResponse(
            output=output,
            confidence=0.9,
            tool_calls=0,
            metadata={
                "model_provider": self.provider,
                "model": self.model,
                "tool_calls_total": 0,
                "safety_audit": [],
            },
        )


def campaign_spec(campaign_id="campaign-1", auto_update=False):
    return ResearchCampaignSpec(
        campaign_id=campaign_id,
        workspace="research-workspace",
        title="Bounded transfer investigation",
        objective="Verify that the platform can complete and resume a multi-stage investigation.",
        milestones=[
            ResearchMilestoneSpec(
                milestone_id="memory-foundation",
                title="Verify memory task",
                objective="Pass the frozen memory/correction task across repeated seeds.",
                task_ids=["XAT-09-CORRECTION-001"],
                seeds=[11, 23],
                repetitions=2,
                hypothesis_ids=["hypothesis-memory-transfer"] if auto_update else [],
            ),
            ResearchMilestoneSpec(
                milestone_id="arithmetic-followup",
                title="Verify dependent follow-up",
                objective="Run a follow-up task only after the first milestone passes.",
                task_ids=["XAT-01-ARITH-001"],
                seeds=[11],
                repetitions=1,
                depends_on=["memory-foundation"],
            ),
        ],
        max_total_attempts=5,
        max_total_wall_time_seconds=900,
        max_total_model_calls=20,
        max_total_tool_calls=40,
        auto_update_hypotheses=auto_update,
    )


@pytest.mark.asyncio
async def test_campaign_runs_dependency_order_and_updates_hypothesis(tmp_path):
    store = XATStore(str(tmp_path / "campaign.sqlite3"))
    hypothesis = store.create_hypothesis(
        ResearchHypothesis(
            hypothesis_id="hypothesis-memory-transfer",
            workspace="research-workspace",
            title="Memory task repeatability",
            statement="The frozen memory/correction task passes consistently across seeds.",
            status=HypothesisStatus.ACTIVE,
        )
    )
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(campaign_spec(auto_update=True))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)
    adapter = ResearchAdapter("provider-a", "model-a")

    for _ in range(4):
        result = await coordinator.advance(
            campaign.campaign_id, adapter, workspace=campaign.workspace
        )
    first = result.campaign.milestones[0]
    assert first.status == MilestoneStatus.COMPLETED
    assert len(first.run_ids) == 4
    assert result.campaign.milestones[1].status == MilestoneStatus.PENDING

    restored_hypothesis = store.get_hypothesis(
        "hypothesis-memory-transfer", workspace="research-workspace"
    )
    assert restored_hypothesis.status == HypothesisStatus.SUPPORTED
    assert restored_hypothesis.evidence_refs

    final = await coordinator.advance(
        campaign.campaign_id, adapter, workspace=campaign.workspace
    )
    assert final.campaign.status == CampaignStatus.COMPLETED
    assert final.campaign.total_attempts == 5
    assert final.campaign.milestones[1].status == MilestoneStatus.COMPLETED
    assert len(store.list_campaign_events(campaign.campaign_id, workspace=campaign.workspace)) >= 7


@pytest.mark.asyncio
async def test_campaign_resumes_checkpointed_attempt_after_model_change(tmp_path):
    path = tmp_path / "campaign-resume.sqlite3"
    store = XATStore(str(path))
    spec = ResearchCampaignSpec(
        campaign_id="campaign-resume",
        workspace="research-workspace",
        title="Model replacement recovery",
        objective="Resume a partially completed milestone after replacing its model.",
        milestones=[
            ResearchMilestoneSpec(
                milestone_id="two-task-milestone",
                title="Two task continuity check",
                objective="Complete both frozen tasks with restart continuity.",
                task_ids=["XAT-09-CORRECTION-001", "XAT-01-ARITH-001"],
                seeds=[11],
                repetitions=1,
            )
        ],
        max_total_attempts=2,
        max_total_wall_time_seconds=360,
        max_total_model_calls=8,
        max_total_tool_calls=16,
    )
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(spec)
    milestone = campaign.milestones[0]
    first_task = build_task("XAT-09-CORRECTION-001", 11)
    run_id = "campaign-resume:two-task-milestone:rep-1:XAT-09-CORRECTION-001:11"
    attempt_key = "1|XAT-09-CORRECTION-001|11"
    checkpoint = AttemptResult(
        task_id=first_task.task_id,
        task_version=first_task.version,
        domain=first_task.domain,
        status=OutcomeStatus.SUCCESS,
        score=1.0,
        seed=11,
        agent_output="20",
        evaluator_id=first_task.evaluator_id,
        evidence={
            "instance_hash": first_task.instance_hash,
            "agent_metadata": {"model_provider": "provider-a", "model": "model-a"},
        },
        started_at=utc_now(),
        completed_at=utc_now(),
    )
    running_milestone = milestone.model_copy(update={
        "status": MilestoneStatus.RUNNING,
        "current_attempt_key": attempt_key,
        "current_run_id": run_id,
        "next_action": "resume_after_restart",
    })
    running_campaign = campaign.model_copy(update={
        "milestones": [running_milestone],
        "status": CampaignStatus.ACTIVE,
        "revision": campaign.revision + 1,
        "updated_at": utc_now(),
    })
    store.update_campaign(
        running_campaign, expected_revision=campaign.revision,
        actor="test", note="simulate_process_interruption",
    )
    store.save_checkpoint(run_id, checkpoint, first_task.instance_hash)

    restarted_store = XATStore(str(path))
    restarted_coordinator = ResearchCoordinator(
        restarted_store, CognitiveKernel(restarted_store)
    )
    replacement_model = ResearchAdapter("provider-b", "model-b")

    resumed = await restarted_coordinator.advance(
        "campaign-resume", replacement_model, workspace="research-workspace"
    )
    assert resumed.executed_run_id == run_id
    assert replacement_model.calls == 0
    assert resumed.campaign.milestones[0].completed_attempt_keys == [attempt_key]

    completed = await restarted_coordinator.advance(
        "campaign-resume", replacement_model, workspace="research-workspace"
    )
    assert completed.campaign.status == CampaignStatus.COMPLETED
    assert replacement_model.calls == 1
    assert completed.campaign.model_identities == [
        "provider-a/model-a",
        "provider-b/model-b",
    ]

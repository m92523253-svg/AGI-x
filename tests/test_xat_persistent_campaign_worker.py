import re
import sqlite3

import pytest

from agix_xat.campaign_worker import ResearchCampaignWorker
from agix_xat.kernel import CognitiveKernel
from agix_xat.models import AgentResponse
from agix_xat.research import ResearchCampaignSpec, ResearchCoordinator, ResearchMilestoneSpec
from agix_xat.storage import XATStore
from agix_xat.runtime_adapter import BudgetedFoundationModel, _ACTIVE_ACTIVITY_RECORDER


class DeterministicAdapter:
    adapter_id = "test:deterministic"

    def __init__(self):
        self.calls = 0

    async def execute(self, request, context):
        self.calls += 1
        match = re.search(r"(\d+) \+ (\d+) \* (\d+)", request.prompt)
        a, b, c = map(int, match.groups()) if match else (0, 0, 0)
        return AgentResponse(
            output=str(a + b * c), confidence=1.0, tool_calls=0,
            metadata={"model_provider": "test", "model": "deterministic",
                      "tool_calls_total": 0, "safety_audit": []},
        )


def one_attempt_campaign(campaign_id="worker-test"):
    return ResearchCampaignSpec(
        campaign_id=campaign_id,
        workspace="worker-tests",
        title="One bounded worker step",
        objective="Verify explicit activation and durable campaign execution.",
        milestones=[ResearchMilestoneSpec(
            milestone_id="single",
            title="Single frozen task",
            objective="Run one unchanged arithmetic task.",
            task_ids=["XAT-01-ARITH-001"],
            seeds=[11],
            repetitions=1,
        )],
        max_total_attempts=1,
        max_total_wall_time_seconds=180,
        max_total_model_calls=4,
        max_total_tool_calls=8,
    )


def test_campaign_lease_fences_stale_worker_writes(tmp_path):
    store = XATStore(str(tmp_path / "leases.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("lease-campaign"))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)

    first = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="worker-a", lease_seconds=10,
    )
    assert first is not None
    assert store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="worker-b", lease_seconds=10,
    ) is None

    with sqlite3.connect(store.db_path) as db:
        db.execute(
            "UPDATE xat_campaign_leases SET expires_at='2000-01-01T00:00:00+00:00' WHERE campaign_id=?",
            (campaign.campaign_id,),
        )

    second = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="worker-b", lease_seconds=10,
    )
    assert second is not None
    assert second["fencing_token"] == first["fencing_token"] + 1

    stale_update = campaign.model_copy(update={
        "revision": campaign.revision + 1,
        "next_action": "stale_worker_write",
    })
    with pytest.raises(ValueError, match="fenced"):
        store.update_campaign(
            stale_update, expected_revision=campaign.revision,
            actor="worker-a", lease_token=first["lease_token"],
        )

    assert store.renew_campaign_lease(
        campaign.campaign_id, lease_token=second["lease_token"], lease_seconds=10
    )
    assert store.release_campaign_lease(
        campaign.campaign_id, lease_token=second["lease_token"]
    )


def test_activity_journal_is_idempotent_and_integrity_checked(tmp_path):
    store = XATStore(str(tmp_path / "activities.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("activity-campaign"))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)
    lease = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace, owner_id="worker", lease_seconds=10
    )
    intent = {"task_id": "XAT-01-ARITH-001", "seed": 11}
    first = store.begin_campaign_activity(
        "activity-1", campaign.campaign_id, campaign.workspace, "single:1|XAT-01-ARITH-001|11",
        lease_token=lease["lease_token"], fencing_token=lease["fencing_token"], intent=intent,
    )
    assert first["status"] == "started"
    duplicate = store.begin_campaign_activity(
        "activity-2", campaign.campaign_id, campaign.workspace, "single:1|XAT-01-ARITH-001|11",
        lease_token=lease["lease_token"], fencing_token=lease["fencing_token"], intent=intent,
    )
    assert duplicate["reused"] is True
    assert duplicate["status"] == "started"

    store.finish_campaign_activity(
        campaign.campaign_id, "single:1|XAT-01-ARITH-001|11",
        lease_token=lease["lease_token"], status="completed",
        result={"run_id": "run-1", "attempts": 1},
    )
    listed = store.list_campaign_activities(campaign.campaign_id, workspace=campaign.workspace)
    assert listed[0]["status"] == "completed"
    assert listed[0]["result"]["run_id"] == "run-1"


@pytest.mark.asyncio
async def test_campaign_worker_advances_only_explicitly_activated_campaign(tmp_path):
    store = XATStore(str(tmp_path / "worker.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("auto-campaign"))
    adapter = DeterministicAdapter()
    worker = ResearchCampaignWorker(
        store, lambda: adapter, owner_id="test-worker", poll_seconds=0.25, lease_seconds=10,
    )

    assert await worker._advance_one(campaign.campaign_id, campaign.workspace) is False
    assert adapter.calls == 0

    coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)
    assert await worker._advance_one(campaign.campaign_id, campaign.workspace) is True
    restored = coordinator.get(campaign.campaign_id, workspace=campaign.workspace)
    assert restored.status.value == "completed"
    assert adapter.calls == 1
    journal = store.list_campaign_activities(campaign.campaign_id, workspace=campaign.workspace)
    assert len(journal) == 1
    assert journal[0]["status"] == "completed"
    assert journal[0]["result"]["executed_run_id"]


@pytest.mark.asyncio
async def test_completed_model_activity_replays_without_second_provider_call():
    from types import SimpleNamespace

    class Delegate:
        provider = "provider-a"
        model = "model-a"
        def __init__(self):
            self.calls = 0
        async def generate(self, prompt, **kwargs):
            self.calls += 1
            return SimpleNamespace(text="new-live-response", provider="provider-a", model="model-a", usage=None)

    class ReplayRecorder:
        async def start(self, kind, name, intent):
            assert kind == "model_call"
            return "campaign:attempt:model:1"
        async def replay(self, activity_key):
            return {
                "response_text": "durably-recorded-response",
                "provider": "provider-a",
                "model": "model-a",
                "model_digest": "sha256:model-a",
                "usage": None,
            }
        async def finish(self, activity_key, status, result):
            raise AssertionError("replayed calls must not be executed or re-recorded")

    delegate = Delegate()
    model = BudgetedFoundationModel(delegate)
    token = _ACTIVE_ACTIVITY_RECORDER.set(ReplayRecorder())
    try:
        response = await model.generate("same deterministic prompt", max_tokens=128)
    finally:
        _ACTIVE_ACTIVITY_RECORDER.reset(token)
    assert response.text == "durably-recorded-response"
    assert model.model_digest == "sha256:model-a"
    assert delegate.calls == 0

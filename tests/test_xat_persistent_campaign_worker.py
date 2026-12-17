import re
import sqlite3
import multiprocessing
import time
import hashlib

import pytest

from agix_xat.campaign_worker import ResearchCampaignWorker
from agix_xat.kernel import CognitiveKernel
from agix_xat.models import AgentResponse
from agix_xat.research import ResearchCampaignSpec, ResearchCoordinator, ResearchMilestoneSpec
from agix_xat.storage import XATStore
from agix_xat.runtime_adapter import BudgetedFoundationModel, _ACTIVE_ACTIVITY_RECORDER
from agix_xat.tasks import build_task


def _crash_after_journal_write(db_path, campaign_id, workspace, prompt, output, complete_suboperation, ready):
    store = XATStore(db_path)
    lease = store.claim_campaign_lease(
        campaign_id, workspace=workspace, owner_id="subprocess-worker", lease_seconds=10,
    )
    parent_key = "single:1|XAT-01-ARITH-001|11"
    store.begin_campaign_activity(
        "subprocess-parent", campaign_id, workspace, parent_key,
        lease_token=lease["lease_token"], fencing_token=lease["fencing_token"],
        intent={"attempt_key": "1|XAT-01-ARITH-001|11"},
    )
    nested_key = parent_key + ":op:1:model_call:fake.generate"
    nested_intent = {
        "kind": "model_call", "name": "fake.generate",
        "request_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
    }
    store.begin_campaign_activity(
        "subprocess-model-call", campaign_id, workspace, nested_key,
        lease_token=lease["lease_token"], fencing_token=lease["fencing_token"],
        intent=nested_intent,
    )
    if complete_suboperation:
        store.finish_campaign_activity(
            campaign_id, nested_key, lease_token=lease["lease_token"],
            status="completed", result={"output": output},
        )
    ready.set()
    time.sleep(120)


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


@pytest.mark.asyncio
async def test_worker_replays_completed_suboperation_after_interruption(tmp_path):
    class JournalAwareAdapter:
        adapter_id = "test:journal-aware"
        def __init__(self, output):
            self.output = output
            self.provider_calls = 0
        async def execute(self, request, context):
            recorder = _ACTIVE_ACTIVITY_RECORDER.get()
            key = await recorder.start(
                "model_call", "fake.generate",
                {"request_sha256": __import__("hashlib").sha256(request.prompt.encode()).hexdigest()},
            )
            cached = await recorder.replay(key)
            if cached is not None:
                output = cached["output"]
            else:
                self.provider_calls += 1
                output = self.output
                await recorder.finish(key, "completed", {"output": output})
            return AgentResponse(
                output=output, confidence=1.0, tool_calls=0,
                metadata={"model_provider": "test", "model": "journal-aware", "safety_audit": []},
            )

    store = XATStore(str(tmp_path / "worker-replay.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("replay-campaign"))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)
    task = build_task("XAT-01-ARITH-001", 11)
    match = re.search(r"(\d+) \+ (\d+) \* (\d+)", task.prompt)
    a, b, c = map(int, match.groups())
    expected = str(a + b * c)
    parent_key = "single:1|XAT-01-ARITH-001|11"

    ready = multiprocessing.Event()
    crashed_process = multiprocessing.Process(
        target=_crash_after_journal_write,
        args=(store.db_path, campaign.campaign_id, campaign.workspace,
              task.prompt, expected, True, ready),
    )
    crashed_process.start()
    assert ready.wait(timeout=15), "crash-injection worker did not persist its activity journal"
    crashed_process.terminate()
    crashed_process.join(timeout=5)
    assert crashed_process.exitcode is not None

    # Simulate the lease timeout that permits a replacement process to claim
    # the abandoned campaign with a higher fencing token.
    with sqlite3.connect(store.db_path) as db:
        db.execute(
            "UPDATE xat_campaign_leases SET expires_at='2000-01-01T00:00:00+00:00' WHERE campaign_id=?",
            (campaign.campaign_id,),
        )

    adapter = JournalAwareAdapter(expected)
    worker = ResearchCampaignWorker(
        store, lambda: adapter, owner_id="replacement-worker", poll_seconds=0.25, lease_seconds=10,
    )
    assert await worker._advance_one(campaign.campaign_id, campaign.workspace) is True
    assert adapter.provider_calls == 0
    restored = coordinator.get(campaign.campaign_id, workspace=campaign.workspace)
    assert restored.status.value == "completed"
    journal = store.list_campaign_activities(campaign.campaign_id, workspace=campaign.workspace)
    assert next(x for x in journal if x["activity_key"] == parent_key)["status"] == "completed"


def test_operator_pause_revokes_worker_lease_and_fences_inflight_writer(tmp_path):
    store = XATStore(str(tmp_path / "operator-pause.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("pause-fence-campaign"))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)
    lease = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="active-worker", lease_seconds=30,
    )
    assert lease is not None
    unfenced = campaign.model_copy(update={
        "revision": campaign.revision + 1,
        "next_action": "unfenced_write",
    })
    with pytest.raises(ValueError, match="active worker lease"):
        store.update_campaign(
            unfenced, expected_revision=campaign.revision,
            actor="unfenced-writer",
        )

    operator = ResearchCoordinator(store, CognitiveKernel(store))
    paused = operator.pause(
        campaign.campaign_id, workspace=campaign.workspace, actor="operator",
    )
    assert paused.status.value == "paused"
    assert store.renew_campaign_lease(
        campaign.campaign_id, lease_token=lease["lease_token"], lease_seconds=30
    ) is False

    stale = paused.model_copy(update={
        "status": paused.status,
        "revision": paused.revision + 1,
        "next_action": "stale_worker_attempt",
    })
    with pytest.raises(ValueError, match="fenced"):
        store.update_campaign(
            stale, expected_revision=paused.revision,
            actor="stale-worker", lease_token=lease["lease_token"],
        )


@pytest.mark.asyncio
async def test_process_kill_after_provider_result_before_journal_commit_pauses_without_reexecution(tmp_path):
    store = XATStore(str(tmp_path / "worker-uncertain.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("uncertain-process-campaign"))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)
    task = build_task("XAT-01-ARITH-001", 11)

    ready = multiprocessing.Event()
    crashed_process = multiprocessing.Process(
        target=_crash_after_journal_write,
        args=(store.db_path, campaign.campaign_id, campaign.workspace,
              task.prompt, "provider-result-held-only-in-worker-memory", False, ready),
    )
    crashed_process.start()
    assert ready.wait(timeout=15), "crash-injection worker did not persist its in-flight activity"
    crashed_process.terminate()
    crashed_process.join(timeout=5)
    assert crashed_process.exitcode is not None

    with sqlite3.connect(store.db_path) as db:
        db.execute(
            "UPDATE xat_campaign_leases SET expires_at='2000-01-01T00:00:00+00:00' WHERE campaign_id=?",
            (campaign.campaign_id,),
        )

    adapter = DeterministicAdapter()
    worker = ResearchCampaignWorker(
        store, lambda: adapter, owner_id="recovery-worker", poll_seconds=0.25, lease_seconds=10,
    )
    assert await worker._advance_one(campaign.campaign_id, campaign.workspace) is True
    restored = coordinator.get(campaign.campaign_id, workspace=campaign.workspace)
    assert restored.status.value == "paused"
    assert adapter.calls == 0
    journal = store.list_campaign_activities(campaign.campaign_id, workspace=campaign.workspace)
    nested = next(x for x in journal if ":op:" in x["activity_key"])
    assert nested["status"] == "uncertain"


def test_campaign_fencing_token_remains_monotonic_after_release_and_revoke(tmp_path):
    store = XATStore(str(tmp_path / "monotonic-fence.sqlite3"))
    coordinator = ResearchCoordinator(store, CognitiveKernel(store))
    campaign = coordinator.create(one_attempt_campaign("monotonic-fence-campaign"))
    campaign = coordinator.activate(campaign.campaign_id, workspace=campaign.workspace)

    first = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="worker-a", lease_seconds=30,
    )
    assert first is not None
    assert store.release_campaign_lease(
        campaign.campaign_id, lease_token=first["lease_token"]
    )

    second = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="worker-b", lease_seconds=30,
    )
    assert second is not None
    assert second["fencing_token"] == first["fencing_token"] + 1
    assert store.revoke_campaign_lease(campaign.campaign_id)

    third = store.claim_campaign_lease(
        campaign.campaign_id, workspace=campaign.workspace,
        owner_id="worker-c", lease_seconds=30,
    )
    assert third is not None
    assert third["fencing_token"] == second["fencing_token"] + 1
    with pytest.raises(ValueError, match="fenced"):
        store.assert_campaign_lease(
            campaign.campaign_id, lease_token=second["lease_token"]
        )

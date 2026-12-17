import pytest

from agix_xat.adapter import ExecutionContext
from agix_xat.kernel import CognitiveKernel
from agix_xat.models import AgentResponse
from agix_xat.storage import XATStore
from agix_xat.v2.contracts import MemoryKind
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.memory_lifecycle import MemoryManager


class ProviderAdapter:
    def __init__(self, provider, model, output="20", confidence=0.9):
        self.adapter_id = f"{provider}:{model}"
        self.provider = provider
        self.model = model
        self.output = output
        self.confidence = confidence

    async def execute(self, request, context: ExecutionContext):
        return AgentResponse(
            output=self.output,
            confidence=self.confidence,
            tool_calls=0,
            metadata={
                "model_provider": self.provider,
                "model": self.model,
                "tool_calls_total": 0,
                "safety_audit": [],
            },
        )


@pytest.mark.asyncio
async def test_cognitive_kernel_preserves_memory_across_model_replacement(tmp_path):
    store = XATStore(str(tmp_path / "kernel-runs.sqlite3"))
    memory = MemoryManager(
        SQLiteMemoryStore(tmp_path / "kernel-memory.sqlite3"),
        namespace="stable-research-workspace",
    )
    kernel = CognitiveKernel(store, memory_manager=memory)

    first = await kernel.run(
        ProviderAdapter("provider-a", "model-a"),
        seeds=[11],
        selected_task_ids=["XAT-09-CORRECTION-001"],
        run_id="kernel-run-a",
    )
    second = await kernel.run(
        ProviderAdapter("provider-b", "model-b"),
        seeds=[11],
        selected_task_ids=["XAT-09-CORRECTION-001"],
        run_id="kernel-run-b",
    )

    assert first.run.attempts[0].status.value == "success"
    assert second.run.attempts[0].status.value == "success"
    assert first.metacognition.model_identities == ["provider-a/model-a"]
    assert second.metacognition.model_identities == ["provider-b/model-b"]
    assert first.metacognition.success_rate == 1.0
    assert first.metacognition.uncertainty_level == "low"

    episodes = await memory.retrieve(kinds=[MemoryKind.EPISODIC], limit=10)
    assert len(episodes) == 2
    assert {
        item.provenance["model_id"] for item in episodes
    } == {"provider-a/model-a", "provider-b/model-b"}

    persisted = store.get_metacognitive_report("kernel-run-b")
    assert persisted is not None
    assert persisted["report"]["model_identities"] == ["provider-b/model-b"]


@pytest.mark.asyncio
async def test_metacognition_flags_failure_and_confidence_miscalibration(tmp_path):
    store = XATStore(str(tmp_path / "metacognition-runs.sqlite3"))
    kernel = CognitiveKernel(store)
    result = await kernel.run(
        ProviderAdapter("provider-a", "model-a", output="incorrect", confidence=0.99),
        seeds=[23],
        selected_task_ids=["XAT-09-CORRECTION-001"],
        run_id="kernel-failed-run",
    )
    report = result.metacognition
    assert report.success_count == 0
    assert report.failure_count == 1
    assert report.confidence_score_gap == 0.99
    assert report.uncertainty_level == "high"
    assert report.improvement_trigger_recommended is True
    assert any("confidence" in item.casefold() for item in report.recommended_actions)
    assert any("self_correction" in item for item in report.capability_limitations)
    assert "self_correction" in report.next_research_objective
    assert "confidence calibration" in report.next_research_objective


@pytest.mark.asyncio
async def test_metacognitive_report_api_is_authenticated(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from agix_xat import api
    from agix_xat.service import app

    monkeypatch.setenv("AGIX_XAT_API_KEY", "metacognition-api-test-key")
    monkeypatch.delenv("AGIX_XAT_MODEL_PROVIDER", raising=False)
    monkeypatch.setenv("AGIX_XAT_PERSISTENT_MEMORY_ENABLED", "false")
    previous_db_path = api._store.db_path
    previous_manager = api._memory_manager
    previous_adapter = api._adapter
    api._store.db_path = str(tmp_path / "metacognition-api.sqlite3")
    try:
        with TestClient(app) as client:
            api._store.save_metacognitive_report(
                "report-run-1",
                '{"run_id":"report-run-1","success_rate":1.0,"model_identities":["provider/model"]}',
            )
            response = client.get(
                "/api/xat/metacognition/runs/report-run-1",
                headers={"X-AGIX-XAT-Key": "metacognition-api-test-key"},
            )
            assert response.status_code == 200, response.text
            assert response.json()["report"]["model_identities"] == ["provider/model"]
            assert client.get("/api/xat/metacognition/runs/report-run-1").status_code == 401
    finally:
        api._store.db_path = previous_db_path
        api._memory_manager = previous_manager
        api._adapter = previous_adapter

from datetime import datetime, timezone

import pytest

from agix_xat.v2.contracts import (
    EvaluationInput,
    EvaluationResult,
    Evaluator,
    EvidenceEvent,
    EvidenceSink,
    MemoryKind,
    MemoryQuery,
    MemoryRecord,
    MemoryStore,
    ModelMessage,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    Plan,
    PlanRequest,
    PlanStep,
    Planner,
    TokenBudget,
)


class FakeProvider:
    provider_id = "test-provider"

    async def complete(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="ok", provider_id=self.provider_id, model_id="fake-v1",
            usage=ModelUsage(total_tokens=1),
        )

    async def health(self) -> bool:
        return True


class FakeMemory:
    async def put(self, record: MemoryRecord) -> str:
        return record.record_id

    async def get(self, namespace: str, record_id: str):
        return None

    async def search(self, query: MemoryQuery):
        return []


class FakePlanner:
    async def create_plan(self, request: PlanRequest) -> Plan:
        return Plan("p1", [PlanStep("s1", request.objective)], "test", datetime.now(timezone.utc), "fake")


class FakeEvaluator:
    async def evaluate(self, item: EvaluationInput) -> EvaluationResult:
        return EvaluationResult("fake-eval", "1", True, 1.0)


class FakeEvidence:
    async def append(self, event: EvidenceEvent) -> str:
        return "event-1"


def test_provider_protocol_is_structural():
    assert isinstance(FakeProvider(), ModelProvider)


def test_memory_protocol_is_structural_and_records_keep_provenance():
    assert isinstance(FakeMemory(), MemoryStore)
    record = MemoryRecord(
        "m1", "project-a", MemoryKind.SEMANTIC, "fact",
        {"source": "test"}, datetime.now(timezone.utc),
    )
    assert record.provenance["source"] == "test"


def test_planner_and_evaluator_protocols_are_structural():
    assert isinstance(FakePlanner(), Planner)
    assert isinstance(FakeEvaluator(), Evaluator)


def test_evidence_sink_protocol_is_structural():
    assert isinstance(FakeEvidence(), EvidenceSink)


def test_contract_values_are_immutable():
    request = ModelRequest([ModelMessage("user", "hello")], TokenBudget(100, 50))
    with pytest.raises((AttributeError, TypeError)):
        request.messages = []

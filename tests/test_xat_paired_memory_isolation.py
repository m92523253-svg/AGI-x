from types import SimpleNamespace

import pytest

from agix_xat.adapter import ExecutionContext
from agix_xat.learning import ImprovementEngine, StrategyProposal
from agix_xat.models import AgentResponse, Budget
from agix_xat.storage import XATStore
from agix_xat.v2.contracts import MemoryKind, MemoryQuery
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.memory_lifecycle import MemoryManager


class FakeFoundationModel:
    provider = "test-provider"
    model = "pair-isolation-model"
    model_digest = "sha256:pair-isolation"


class FakePersistentAdapter:
    adapter_id = "fake-persistent-adapter"

    def __init__(
        self, model, *, max_plan_nodes=12, memory_store=None,
        memory_namespace_prefix="pair-source", memory_namespace_scope="shared",
    ):
        self.model = SimpleNamespace(
            delegate=model,
            provider=model.provider,
            model=model.model,
            model_digest=model.model_digest,
        )
        self.max_plan_nodes = max_plan_nodes
        self._memory_store = memory_store
        self._memory_namespace_prefix = memory_namespace_prefix
        self._memory_namespace_scope = memory_namespace_scope

    async def execute(self, request, context: ExecutionContext):
        return AgentResponse(
            output="0",
            confidence=0.5,
            metadata={
                "model_provider": self.model.provider,
                "model": self.model.model,
                "model_digest": self.model.model_digest,
                "safety_audit": [],
                "tool_calls_total": 0,
            },
        )


@pytest.mark.asyncio
async def test_paired_strategy_arms_write_and_retrieve_only_their_own_experience(tmp_path, monkeypatch):
    import agix_xat.runtime_adapter as runtime_module

    monkeypatch.setattr(runtime_module, "AGIXRuntimeAdapter", FakePersistentAdapter, raising=False)
    memory_store = SQLiteMemoryStore(tmp_path / "paired-memory.sqlite3")
    manager = MemoryManager(memory_store, namespace="pair-source")
    await manager.record_fact(
        record_id="source-experience",
        claim_key="prior-task-pattern",
        claim_value="verified arithmetic workflow",
        content="A prior verified arithmetic workflow exists.",
        source="paired-memory-test",
        confidence=0.8,
        evidence_refs=["test://prior-run"],
    )
    adapter = FakePersistentAdapter(FakeFoundationModel(), memory_store=memory_store)
    engine = ImprovementEngine(XATStore(str(tmp_path / "paired-runs.sqlite3")), memory_manager=manager)
    proposal = StrategyProposal(
        proposal_id="paired-isolation",
        task_ids=["XAT-01-ARITH-001"],
        hypothesis="A task strategy can improve exact arithmetic.",
        instruction="Check the requested arithmetic operation.",
    )

    result = await engine.run(
        adapter,
        proposal,
        seeds=[11],
        repetitions=2,
        budget=Budget(wall_time_seconds=10, max_model_calls=2, max_tool_calls=2, max_tokens=512),
        experiment_id="paired-memory-isolation",
    )

    assert len(result.baseline_run_ids) == 2
    assert len(result.candidate_run_ids) == 2
    for repetition in (1, 2):
        pair_key = f"paired-memory-isolation:r{repetition}:XAT-01-ARITH-001:11"
        baseline_namespace = f"pair-source:experiment:{pair_key}:baseline"
        candidate_namespace = f"pair-source:experiment:{pair_key}:candidate"
        baseline_records = await memory_store.search(MemoryQuery(
            namespace=baseline_namespace, text="", kinds=[MemoryKind.EPISODIC], limit=10,
        ))
        candidate_records = await memory_store.search(MemoryQuery(
            namespace=candidate_namespace, text="", kinds=[MemoryKind.EPISODIC], limit=10,
        ))
        assert len(baseline_records) == 1
        assert len(candidate_records) == 1
        assert ":baseline:" in baseline_records[0].metadata["run_id"]
        assert ":candidate:" in candidate_records[0].metadata["run_id"]
        assert baseline_records[0].namespace != candidate_records[0].namespace
        baseline_semantic = await memory_store.search(MemoryQuery(
            namespace=baseline_namespace, text="", kinds=[MemoryKind.SEMANTIC], limit=10,
        ))
        candidate_semantic = await memory_store.search(MemoryQuery(
            namespace=candidate_namespace, text="", kinds=[MemoryKind.SEMANTIC], limit=10,
        ))
        assert [record.record_id for record in baseline_semantic] == ["source-experience"]
        assert [record.record_id for record in candidate_semantic] == ["source-experience"]

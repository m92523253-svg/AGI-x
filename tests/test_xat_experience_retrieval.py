from __future__ import annotations

import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from agix_xat.adapter import ExecutionContext
from agix_xat.models import AgentResponse, Budget, Domain
from agix_xat.runner import XATRunner
from agix_xat.v2.contracts import MemoryKind, MemoryRecord


class FakeMemoryStore:
    def __init__(self, records):
        self.records = list(records)
        self.queries = []

    async def search(self, query):
        self.queries.append(query)
        return [record for record in self.records if record.namespace == query.namespace]

    async def put(self, record):
        self.records.append(record)
        return record.record_id

    async def get(self, namespace, record_id):
        return next((r for r in self.records if r.namespace == namespace and r.record_id == record_id), None)


class FakeMemoryManager:
    def __init__(self, store):
        self.store = store
        self.namespace = "xat-test"
        self.episodes = []

    async def record_episode(self, **kwargs):
        self.episodes.append(kwargs)
        return kwargs["record_id"]


class CapturingAdapter:
    adapter_id = "experience-test-adapter"

    def __init__(self):
        self.requests = []

    async def execute(self, request, context: ExecutionContext):
        self.requests.append(request)
        return AgentResponse(output="0", confidence=0.2, metadata={"test_adapter": True})


def episode(*, record_id, domain, task_id, transfer_scope, strategy):
    return MemoryRecord(
        record_id=record_id,
        namespace="xat-test",
        kind=MemoryKind.EPISODIC,
        content="PRIVATE_RAW_ANSWER_MUST_NOT_BE_INJECTED",
        provenance={"source": "test"},
        created_at=datetime.now(timezone.utc),
        confidence=0.5,
        metadata={
            "domain": domain,
            "task_id": task_id,
            "status": "failure",
            "score": 0.0,
            "failure_category": "evaluator_mismatch",
            "improvement_hypothesis": "Check the requested operation before answering.",
            "learning_strategy": strategy,
            "transfer_scope": transfer_scope,
        },
    )


class ExperienceRetrievalTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_domain_experience_is_injected_and_audited_without_old_answer(self):
        record = episode(
            record_id="episode:prior",
            domain=Domain.REASONING.value,
            task_id="XAT-01-ARITH-001",
            transfer_scope="within_domain",
            strategy="Use order of operations and independently check the arithmetic.",
        )
        store = FakeMemoryStore([record])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()

        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11],
            selected_task_ids=["XAT-01-ARITH-001"],
            budget=Budget(max_memory_reads=1),
            run_id="experience-same-domain",
        )

        self.assertEqual(len(store.queries), 1)
        self.assertEqual(store.queries[0].namespace, manager.namespace)
        self.assertIn("independently check the arithmetic", adapter.requests[0].prompt)
        self.assertNotIn("PRIVATE_RAW_ANSWER_MUST_NOT_BE_INJECTED", adapter.requests[0].prompt)
        self.assertEqual(run.attempts[0].evidence["experience_retrieval"]["record_ids"], ["episode:prior"])
        self.assertEqual(run.attempts[0].evidence["experience_retrieval"]["records_used"], 1)
        self.assertEqual(manager.episodes[0]["metadata"]["domain"], Domain.REASONING.value)
        self.assertIn("learning_strategy", manager.episodes[0]["metadata"])

    async def test_explicitly_scoped_general_strategy_can_be_tested_cross_domain(self):
        record = episode(
            record_id="episode:transfer-candidate",
            domain=Domain.REASONING.value,
            task_id="XAT-01-ARITH-001",
            transfer_scope="cross_domain_candidate",
            strategy="Inspect the registered tool schema before constructing tool arguments.",
        )
        store = FakeMemoryStore([record])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()

        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11],
            selected_task_ids=["XAT-02-FEEDBACK-001"],
            budget=Budget(max_memory_reads=1),
            run_id="experience-cross-domain-candidate",
        )

        self.assertIn("Inspect the registered tool schema", adapter.requests[0].prompt)
        retrieval = run.attempts[0].evidence["experience_retrieval"]
        self.assertEqual(retrieval["records_used"], 1)
        self.assertEqual(retrieval["record_ids"], ["episode:transfer-candidate"])

    async def test_zero_memory_read_budget_fails_closed_without_search(self):
        store = FakeMemoryStore([])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()

        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11],
            selected_task_ids=["XAT-01-ARITH-001"],
            budget=Budget(max_memory_reads=0),
            run_id="experience-zero-budget",
        )

        self.assertEqual(store.queries, [])
        self.assertNotIn("RETRIEVED AGI-XAT EXPERIENCE", adapter.requests[0].prompt)
        retrieval = run.attempts[0].evidence["experience_retrieval"]
        self.assertEqual(retrieval["reason"], "memory_disabled_or_zero_read_budget")


if __name__ == "__main__":
    unittest.main()

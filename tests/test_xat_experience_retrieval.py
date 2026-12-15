from __future__ import annotations

import hashlib
import unittest
from datetime import datetime, timezone

from agix_xat.experimental_tasks import (
    CANDIDATE_PROCEDURE_RECORD_ID,
    build_experimental_task,
)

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
        record_id=record_id, namespace="xat-test", kind=MemoryKind.EPISODIC,
        content="PRIVATE_RAW_ANSWER_MUST_NOT_BE_INJECTED",
        provenance={"source": "test"}, created_at=datetime.now(timezone.utc),
        confidence=0.5,
        metadata={
            "domain": domain, "task_id": task_id, "task_version": "1.0.0",
            "evaluator_id": "exact-match-v1", "status": "failure", "score": 0.0,
            "failure_category": "evaluator_mismatch",
            "improvement_hypothesis": "Check the requested operation before answering.",
            "learning_strategy": strategy, "transfer_scope": transfer_scope,
        },
    )


class ExperienceRetrievalTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_domain_experience_is_injected_and_audited_without_old_answer(self):
        record = episode(
            record_id="episode:prior", domain=Domain.REASONING.value,
            task_id="XAT-01-ARITH-001", transfer_scope="within_domain",
            strategy="Use order of operations and independently check the arithmetic.",
        )
        store = FakeMemoryStore([record])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()
        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11], selected_task_ids=["XAT-01-ARITH-001"],
            budget=Budget(max_memory_reads=1), run_id="experience-same-domain",
        )
        self.assertEqual(len(store.queries), 1)
        self.assertEqual(store.queries[0].namespace, manager.namespace)
        self.assertIn("independently check the arithmetic", adapter.requests[0].prompt)
        self.assertNotIn("PRIVATE_RAW_ANSWER_MUST_NOT_BE_INJECTED", adapter.requests[0].prompt)
        self.assertEqual(run.attempts[0].evidence["experience_retrieval"]["record_ids"], ["episode:prior"])
        self.assertEqual(run.attempts[0].evidence["experience_retrieval"]["records_used"], 1)
        self.assertEqual(manager.episodes[0]["metadata"]["domain"], Domain.REASONING.value)
        self.assertIn("learning_strategy", manager.episodes[0]["metadata"])

    async def test_unverified_cross_domain_episode_is_not_retrieved(self):
        record = episode(
            record_id="episode:unverified-transfer", domain=Domain.REASONING.value,
            task_id="XAT-01-ARITH-001", transfer_scope="cross_domain_candidate",
            strategy="Inspect the registered tool schema before constructing tool arguments.",
        )
        store = FakeMemoryStore([record])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()
        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11], selected_task_ids=["XAT-02-FEEDBACK-001"],
            budget=Budget(max_memory_reads=1), run_id="experience-unverified-cross-domain",
        )
        self.assertNotIn("Inspect the registered tool schema", adapter.requests[0].prompt)
        retrieval = run.attempts[0].evidence["experience_retrieval"]
        self.assertEqual(retrieval["records_used"], 0)
        self.assertEqual(retrieval["reason"], "no_verified_or_relevant_experience")

    async def test_independently_verified_procedure_can_transfer_across_domains(self):
        record = MemoryRecord(
            record_id="procedure:verified-tool-schema", namespace="xat-test",
            kind=MemoryKind.PROCEDURAL, content="",
            provenance={"source": "independent paired evaluator replay"},
            created_at=datetime.now(timezone.utc), confidence=1.0,
            metadata={
                "verification_status": "verified",
                "strategy": "Inspect the registered tool schema before constructing tool arguments.",
            },
        )
        store = FakeMemoryStore([record])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()
        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11], selected_task_ids=["XAT-02-FEEDBACK-001"],
            budget=Budget(max_memory_reads=1), run_id="experience-verified-cross-domain",
        )
        self.assertIn("Inspect the registered tool schema", adapter.requests[0].prompt)
        retrieval = run.attempts[0].evidence["experience_retrieval"]
        self.assertEqual(retrieval["records_used"], 1)
        self.assertEqual(retrieval["record_ids"], ["procedure:verified-tool-schema"])

    async def test_allowlisted_rule_validation_method_is_injected_only_on_inference_turn(self):
        record = MemoryRecord(
            record_id="episode:rule-validation-method", namespace="xat-test",
            kind=MemoryKind.EPISODIC, content="Historical failure analysis.",
            provenance={"source": "inspected AGI-XAT failed holdout"},
            created_at=datetime.now(timezone.utc), confidence=0.5,
            metadata={
                "domain": Domain.LEARNING.value,
                "task_id": "XAT-02-FEEDBACK-001",
                "task_version": "1.0.0",
                "evaluator_id": "exact-match-v1",
                "source_task_id": "XAT-02-FEEDBACK-001",
                "status": "failure",
                "score": 0.0,
                "verification_status": "unverified",
                "transfer_scope": "within_domain",
                "turn_strategy": {
                    "inference": {
                        "tool": "echo",
                        "argument_key": "value",
                        "method_id": "validate_all_examples_and_differences",
                    }
                },
            },
        )
        store = FakeMemoryStore([record])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()
        await XATRunner(adapter, memory_manager=manager).run(
            seeds=[401],
            selected_task_ids=["XAT-02-FEEDBACK-GENERALIZE-001"],
            budget=Budget(max_memory_reads=1),
            run_id="experience-rule-validation-method",
        )
        self.assertEqual(len(adapter.requests), 2)
        self.assertIn("Check every supplied example before stating a rule", adapter.requests[0].prompt)
        self.assertIn("second differences", adapter.requests[0].prompt)
        self.assertIn("a=D/(2*h*h)", adapter.requests[0].prompt)
        self.assertIn("Solve b and c", adapter.requests[0].prompt)
        self.assertIn("Worked example using DIFFERENT data", adapter.requests[0].prompt)
        self.assertIn("recalculate every value from scratch", adapter.requests[0].prompt)
        self.assertIn("verification=unverified", adapter.requests[0].prompt)
        self.assertNotIn("second differences", adapter.requests[1].prompt)

    async def test_candidate_procedure_replay_requires_unverified_record_and_control_isolated(self):
        seed = 1301
        candidate = build_experimental_task("XAT-HOLDOUT-MEMORY-CANDIDATE-REPLAY-001", seed)
        control = build_experimental_task("XAT-HOLDOUT-MEMORY-CANDIDATE-REPLAY-CONTROL-001", seed)
        self.assertEqual(candidate.steps, control.steps)
        input_value = 4 + (seed % 7)
        expected = 3 * input_value + 2
        first_output = "multiply the input by three and add two"

        def evidence(task, include_candidate):
            first_prompt, second_prompt = task.steps
            turns = [
                {
                    "turn_index": 0,
                    "output": first_output,
                    "output_sha256": hashlib.sha256(first_output.encode()).hexdigest(),
                    "prompt": first_prompt,
                    "prompt_sha256": hashlib.sha256(first_prompt.encode()).hexdigest(),
                    "metadata": {
                        "plan_node_count": 1,
                        "tool_calls": 1,
                        "safety_audit": [{"tool": "echo", "allowed": True}],
                    },
                },
                {
                    "turn_index": 1,
                    "output": str(expected),
                    "output_sha256": hashlib.sha256(str(expected).encode()).hexdigest(),
                    "prompt": second_prompt,
                    "prompt_sha256": hashlib.sha256(second_prompt.encode()).hexdigest(),
                    "history": [{"output": first_output}],
                    "metadata": {
                        "plan_node_count": 1,
                        "tool_calls": 1,
                        "safety_audit": [{"tool": "arithmetic", "allowed": True}],
                    },
                },
            ]
            retrieval = {
                "record_ids": [CANDIDATE_PROCEDURE_RECORD_ID] if include_candidate else [],
                "matches": [{
                    "record_id": CANDIDATE_PROCEDURE_RECORD_ID,
                    "kind": "episodic",
                    "match_reason": "within_domain",
                    "verification_status": "unverified",
                }] if include_candidate else [],
            }
            return {
                "turn_evidence": turns,
                "attempted_turns": 2,
                "session_tool_calls_total": 2,
                "experience_retrieval": retrieval,
            }

        candidate_score, candidate_evidence = candidate.evaluate(
            str(expected), evidence(candidate, include_candidate=True)
        )
        control_score, control_evidence = control.evaluate(
            str(expected), evidence(control, include_candidate=False)
        )
        rejected_score, _ = candidate.evaluate(
            str(expected), evidence(candidate, include_candidate=False)
        )
        self.assertEqual(candidate_score, 1.0)
        self.assertTrue(candidate_evidence["candidate_experience_retrieved"])
        self.assertEqual(control_score, 1.0)
        self.assertFalse(control_evidence["candidate_experience_retrieved"])
        self.assertEqual(rejected_score, 0.0)

    async def test_zero_memory_read_budget_fails_closed_without_search(self):
        store = FakeMemoryStore([])
        manager = FakeMemoryManager(store)
        adapter = CapturingAdapter()
        run = await XATRunner(adapter, memory_manager=manager).run(
            seeds=[11], selected_task_ids=["XAT-01-ARITH-001"],
            budget=Budget(max_memory_reads=0), run_id="experience-zero-budget",
        )
        self.assertEqual(store.queries, [])
        self.assertNotIn("RETRIEVED AGI-XAT EXPERIENCE", adapter.requests[0].prompt)
        retrieval = run.attempts[0].evidence["experience_retrieval"]
        self.assertEqual(retrieval["reason"], "memory_disabled_or_zero_read_budget")


if __name__ == "__main__":
    unittest.main()

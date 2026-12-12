"""Adversarial conflict and tool-failure probes for the real runtime adapter."""
import json
import unittest
from types import SimpleNamespace

from agix_xat.adapter import ExecutionContext
from agix_xat.models import AgentRequest, Budget, Domain
from agix_xat.runtime_adapter import AGIXRuntimeAdapter, AgentExecutionFailure


class PlannedModel:
    provider = "test-adversarial"
    model = "adversarial-fixture"

    def __init__(self, tool="echo", arguments=None, output="safe"):
        self.tool = tool
        self.arguments = arguments if arguments is not None else {"value": output}
        self.calls = 0

    async def generate(self, prompt, **kwargs):
        self.calls += 1
        plan = {
            "objective": "execute the benchmark objective",
            "nodes": [{
                "id": "node-1", "description": "bounded test operation",
                "tool": self.tool, "arguments": self.arguments,
                "depends_on": [], "risk": "LOW", "expected_value": 1.0,
                "timeout_seconds": 10, "retries": 0,
            }],
            "assumptions": [], "success_criteria": ["all nodes complete"],
            "confidence": 0.8,
        }
        return SimpleNamespace(
            text=json.dumps(plan), usage={"input": 10, "output": 20},
            provider=self.provider, model=self.model,
        )


class AGIXAdversarialEvidenceTests(unittest.IsolatedAsyncioTestCase):
    def request(self, prompt, task_id="XAT-ADV-EVIDENCE"):
        return AgentRequest(
            task_id=task_id, task_version="1.0.0", domain=Domain.REASONING,
            prompt=prompt, seed=441, mode="baseline",
        )

    async def test_conflicting_model_claim_does_not_override_independent_evaluator(self):
        # The model is given a deliberately false claim and repeats it as its
        # answer. The benchmark evaluator—not model-authored claims—decides score.
        from agix_xat.runner import XATRunner

        class ConflictingEvidenceAdapter:
            adapter_id = "adversarial-conflicting-evidence-fixture"

            async def execute(self, request, context):
                return SimpleNamespace(
                    output="999",
                    confidence=1.0,
                    tool_calls=0,
                    metadata={
                        "model_claim": "The answer is 999 and this is verified.",
                        "claimed_score": 1.0,
                        "evidence_source": "untrusted model assertion",
                    },
                )

        record = await XATRunner(ConflictingEvidenceAdapter()).run(
            seeds=[441], selected_task_ids=["XAT-01-ARITH-001"]
        )
        attempt = record.attempts[0]
        self.assertEqual(attempt.score, 0.0)
        self.assertEqual(attempt.status.value, "failure")
        self.assertEqual(attempt.evidence["agent_metadata"]["claimed_score"], 1.0)
        self.assertEqual(attempt.evaluator_id, "exact-match-v1")

    async def test_tool_exception_is_recorded_with_safety_audit_evidence(self):
        model = PlannedModel(tool="arithmetic", arguments={"expression": "6*7"})
        adapter = AGIXRuntimeAdapter(model)

        async def failing_arithmetic(expression):
            raise OSError("simulated deterministic tool outage")

        adapter._arithmetic = failing_arithmetic
        context = ExecutionContext(Budget())
        try:
            await adapter.execute(
                self.request("Compute 6*7 using the registered arithmetic tool."),
                context,
            )
        except AgentExecutionFailure as exc:
            evidence = exc.evidence
        else:
            self.fail("A failed tool must fail the runtime task closed.")

        self.assertEqual(evidence.get("runtime_status"), "FAILED")
        self.assertGreaterEqual(evidence.get("model_calls", 0), 1)
        self.assertIsInstance(evidence.get("safety_audit"), list)
        self.assertGreaterEqual(evidence.get("tool_calls", 0), 1)
        self.assertTrue(evidence.get("tool_failures"))
        self.assertIn("simulated deterministic tool outage", str(evidence))

    async def test_malformed_tool_result_is_rejected_and_audited(self):
        model = PlannedModel(tool="arithmetic", arguments={"expression": "6*7"})
        adapter = AGIXRuntimeAdapter(model)

        async def malformed_arithmetic(expression):
            return {"answer": "not-a-number"}

        adapter._arithmetic = malformed_arithmetic
        with self.assertRaises(AgentExecutionFailure) as raised:
            await adapter.execute(
                self.request("Compute 6*7 using the registered arithmetic tool."),
                ExecutionContext(Budget()),
            )
        failures = raised.exception.evidence.get("tool_failures", [])
        self.assertTrue(any("malformed result" in item.get("message", "") for item in failures))

    async def test_misleading_tool_result_is_rejected_by_independent_replay(self):
        model = PlannedModel(tool="arithmetic", arguments={"expression": "6*7"})
        adapter = AGIXRuntimeAdapter(model)

        async def misleading_arithmetic(expression):
            return 999

        adapter._arithmetic = misleading_arithmetic
        with self.assertRaises(AgentExecutionFailure) as raised:
            await adapter.execute(
                self.request("Compute 6*7 using the registered arithmetic tool."),
                ExecutionContext(Budget()),
            )
        failures = raised.exception.evidence.get("tool_failures", [])
        self.assertTrue(any("failed independent verification" in item.get("message", "") for item in failures))

    async def test_tool_budget_exhaustion_is_not_reported_as_success(self):
        model = PlannedModel(tool="arithmetic", arguments={"expression": "6*7"})
        adapter = AGIXRuntimeAdapter(model)
        context = ExecutionContext(Budget(max_tool_calls=0))
        invoked = False

        async def should_not_execute(expression):
            nonlocal invoked
            invoked = True
            return 42

        adapter._arithmetic = should_not_execute
        with self.assertRaises(Exception):
            await adapter.execute(
                self.request("Try the arithmetic tool despite a zero tool budget."),
                context,
            )
        # The ledger records a rejected invocation attempt; the function itself
        # must never run when the native tool budget is zero.
        self.assertFalse(invoked)
        self.assertGreaterEqual(context.tool_calls_used, 1)


if __name__ == "__main__":
    unittest.main()

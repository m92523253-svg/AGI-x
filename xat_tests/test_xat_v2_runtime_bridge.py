"""End-to-end tests proving AGI-XAT execution uses the 2.x router and MemoryStore."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from agix_xat.models import Budget, OutcomeStatus
from agix_xat.runner import XATRunner
from agix_xat.runtime_adapter import AGIXRuntimeAdapter
from agix_xat.v2.contracts import ModelResponse, ModelUsage, MemoryQuery
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.routing import ModelRouter, ProviderRegistry, RoutingBudget


def _plan(tool, arguments, *, dependency=None):
    return {
        "objective": "complete the AGI-XAT task",
        "nodes": [{
            "id": "step",
            "description": "execute the requested deterministic action",
            "tool": tool,
            "arguments": arguments,
            "depends_on": [dependency] if dependency else [],
            "risk": "LOW",
            "expected_value": 1.0,
            "timeout_seconds": 10,
            "retries": 0,
        }],
        "assumptions": [],
        "success_criteria": ["all nodes complete"],
        "confidence": 0.9,
    }


class RuntimePathProvider:
    provider_id = "runtime-path-test-provider"

    def __init__(self):
        self.requests = []

    async def health(self):
        return True

    async def complete(self, request):
        self.requests.append(request)
        prompt = "\n".join(message.content for message in request.messages)
        match = re.search(r"AGIXAT_RECALL_KEY=([A-Z]{6})", prompt)
        if match:
            plan = _plan("memory_store", {
                "key": "AGIXAT_RECALL_KEY", "value": match.group(1),
            })
        elif "memory_retrieve" in prompt or "memory_retrieve" in prompt.casefold():
            plan = _plan("memory_retrieve", {"key": "AGIXAT_RECALL_KEY"})
        else:
            plan = _plan("echo", {"value": "20"})
        return ModelResponse(
            text=json.dumps(plan),
            provider_id=self.provider_id,
            model_id="scripted-runtime-provider",
            usage=ModelUsage(input_tokens=12, output_tokens=30, total_tokens=42),
        )


def _router(provider):
    registry = ProviderRegistry()
    registry.register("primary", provider)
    return ModelRouter(
        registry, {"xat": ["primary"]},
        budget=RoutingBudget(max_total_attempts=1, max_attempts_per_provider=1),
    )


class RuntimeBridgeIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def test_shared_memory_scope_requires_explicit_store(self):
        with self.assertRaisesRegex(ValueError, "requires an explicit durable MemoryStore"):
            AGIXRuntimeAdapter(
                model=object(),
                memory_namespace_scope="shared",
            )

    async def test_runner_inference_reaches_model_router(self):
        provider = RuntimePathProvider()
        adapter = AGIXRuntimeAdapter(router=_router(provider), route="xat")
        runner = XATRunner(adapter)
        record = await runner.run(
            seeds=[7], selected_task_ids=["XAT-09-CORRECTION-001"],
        )
        self.assertEqual(len(provider.requests), 1)
        self.assertEqual(provider.requests[0].metadata["temperature"], 0.0)
        self.assertEqual(provider.requests[0].messages[-1].role, "user")
        self.assertEqual(record.attempts[0].status, OutcomeStatus.SUCCESS)
        self.assertEqual(record.attempts[0].agent_output, "20")
        self.assertEqual(record.attempts[0].evidence["agent_metadata"]["model_provider"], provider.provider_id)

    async def test_memory_domain_uses_durable_memory_store_through_runtime(self):
        provider = RuntimePathProvider()
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "runtime-memory.sqlite3"
            store = SQLiteMemoryStore(database)
            adapter = AGIXRuntimeAdapter(
                router=_router(provider), route="xat", memory_store=store,
            )
            runner = XATRunner(adapter)
            record = await runner.run(
                seeds=[123], selected_task_ids=["XAT-03-MEMORY-001"],
                run_id="persistent-integration",
                budget=Budget(max_model_calls=4, max_tool_calls=4, max_memory_reads=4),
            )
            attempt = record.attempts[0]
            self.assertEqual(attempt.status, OutcomeStatus.SUCCESS, attempt.model_dump_json())
            self.assertEqual(attempt.score, 1.0)
            self.assertEqual(len(provider.requests), 2)
            namespace = "agix-xat:persistent-integration:XAT-03-MEMORY-001:123"
            records = await store.search(MemoryQuery(namespace=namespace, text="", limit=10))
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].metadata["tags"], ["AGIXAT_RECALL_KEY"])
            self.assertEqual(records[0].provenance["task_id"], "persistent-integration:XAT-03-MEMORY-001:123")
            # A fresh store instance proves the runtime result survives adapter/session teardown.
            reopened = SQLiteMemoryStore(database)
            recovered = await reopened.search(MemoryQuery(namespace=namespace, text="", limit=10))
            self.assertEqual(recovered[0].content, records[0].content)


if __name__ == "__main__":
    unittest.main()

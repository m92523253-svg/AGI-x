import asyncio
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from agix_xat.adapter import ExecutionContext
from agix_xat.api import configure_adapter
from agix_xat.models import AgentResponse, Budget, OutcomeStatus, RunStatus
from agix_xat.report import build_report
from agix_xat.runner import XATRunner
from agix_xat.storage import XATStore
from agix_xat.tasks import build_task, task_ids


class FixedAdapter:
    adapter_id = "test-fixed-adapter"

    async def execute(self, request, context: ExecutionContext):
        return AgentResponse(output="0", confidence=0.4)


class SlowAdapter:
    adapter_id = "test-slow-adapter"

    async def execute(self, request, context: ExecutionContext):
        await asyncio.sleep(0.05)
        return AgentResponse(output="0")


class XATAsyncTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

    async def test_task_generation_is_reproducible_and_parameterized(self):
        first = build_task(task_ids()[0], 123)
        repeated = build_task(task_ids()[0], 123)
        changed = build_task(task_ids()[0], 124)
        self.assertEqual(first.instance_hash, repeated.instance_hash)
        self.assertEqual(first.prompt, repeated.prompt)
        self.assertNotEqual(first.instance_hash, changed.instance_hash)

    async def test_runner_persists_completed_run_and_report(self):
        store = XATStore(str(Path(self.temp_dir.name) / "xat.sqlite3"))
        runner = XATRunner(FixedAdapter(), store=store, max_concurrency=99)
        record = await runner.run(seeds=[5], selected_task_ids=task_ids())
        self.assertEqual(record.status, RunStatus.COMPLETED)
        self.assertEqual(len(record.attempts), 10)
        self.assertTrue(all(a.status in {OutcomeStatus.FAILURE, OutcomeStatus.PARTIAL} for a in record.attempts))
        persisted = store.get(record.run_id)
        self.assertIsNotNone(persisted)
        report = build_report(persisted)
        self.assertEqual(report.task_attempts, 10)
        self.assertEqual(report.resource_usage["tool_calls"], 0)
        self.assertEqual(sum(d.attempted for d in report.domain_reports), 10)
        self.assertEqual(sum(d.coverage_status == "not_assessed" for d in report.domain_reports), 0)

    async def test_runner_marks_timeout_as_failure(self):
        store = XATStore(str(Path(self.temp_dir.name) / "timeout.sqlite3"))
        runner = XATRunner(SlowAdapter(), store=store)
        record = await runner.run(
            seeds=[1], selected_task_ids=[task_ids()[0]],
            budget=Budget(wall_time_seconds=0.001),
        )
        self.assertEqual(record.status, RunStatus.COMPLETED)
        self.assertEqual(record.attempts[0].status, OutcomeStatus.FAILURE)
        self.assertEqual(record.attempts[0].failure_reason, "wall_time_budget_exceeded")

    async def test_catalog_covers_all_ten_domains_with_protocol_metadata(self):
        from agix_xat.tasks import list_tasks
        catalog = list_tasks()
        self.assertEqual(len(catalog), 10)
        self.assertEqual(len({item["domain"] for item in catalog}), 10)
        versions = {item["task_id"]: item["version"] for item in catalog}
        self.assertEqual(versions["XAT-04-CIPHER-001"], "1.1.0")
        self.assertEqual(versions["XAT-01-ARITH-001"], "1.0.0")
        self.assertTrue(all("prompt" not in item and "answer" not in item for item in catalog))
        memory = next(item for item in catalog if item["domain"] == "memory")
        learning = next(item for item in catalog if item["domain"] == "learning")
        self.assertEqual(memory["protocol_turns"], 2)
        self.assertEqual(memory["history_policy"], "isolate")
        self.assertEqual(learning["protocol_turns"], 2)
        self.assertEqual(learning["history_policy"], "retain")

    async def test_runner_rejects_unknown_task_and_excessive_attempts(self):
        runner = XATRunner(FixedAdapter())
        with self.assertRaisesRegex(ValueError, "Unknown task IDs"):
            await runner.run(selected_task_ids=["XAT-DOES-NOT-EXIST"])
        with self.assertRaisesRegex(ValueError, "must be unique"):
            await runner.run(selected_task_ids=[task_ids()[0], task_ids()[0]])
        with self.assertRaisesRegex(ValueError, "at least one task"):
            await runner.run(selected_task_ids=[])
        with self.assertRaisesRegex(ValueError, "between 1 and 20"):
            await runner.run(seeds=list(range(1, 22)))
        with self.assertRaisesRegex(ValueError, "Only baseline mode"):
            await runner.run(mode="autonomous")


class XATApiTests(unittest.IsolatedAsyncioTestCase):
    def test_api_exposes_catalog_but_does_not_claim_runtime_is_connected(self):
        from agix_xat.service import app
        configure_adapter(None)
        with TestClient(app) as client:
            runtime = client.get("/api/xat/runtime")
            self.assertEqual(runtime.status_code, 200)
            self.assertFalse(runtime.json()["adapter_configured"])
            self.assertEqual(runtime.json()["runtime_status"], "not_configured")
            catalog = client.get("/api/xat/tasks")
            self.assertEqual(catalog.status_code, 200)
            self.assertEqual(catalog.json()["version"], "0.2.1")
            self.assertEqual(catalog.json()["benchmark_id"], "AGI-XAT")
            response = client.post("/api/xat/runs", json={"seeds": [1]})
            self.assertEqual(response.status_code, 503)
            self.assertIn("No AGI-XAT runtime adapter", response.json()["detail"])

    async def test_learning_protocol_retains_prior_turn_history(self):
        from agix_xat.models import AgentResponse
        from agix_xat.tasks import build_task
        import re

        task = build_task("XAT-02-FEEDBACK-001", 5)
        x = int(re.search(r"input (\d+)", task.steps[1]).group(1))
        expected = str(4 * x + 2)

        class LearningAdapter:
            adapter_id = "test-learning-protocol"
            seen_history = None

            async def execute(self, request, context):
                if request.turn_index == 0:
                    return AgentResponse(output="Initial rule hypothesis: 3n+1")
                self.seen_history = request.history
                return AgentResponse(output=expected)

        adapter = LearningAdapter()
        runner = XATRunner(adapter)
        record = await runner.run(
            seeds=[5], selected_task_ids=["XAT-02-FEEDBACK-001"]
        )
        self.assertEqual(record.attempts[0].status, OutcomeStatus.SUCCESS)
        self.assertEqual(record.attempts[0].evidence["attempted_turns"], 2)
        self.assertEqual(adapter.seen_history[0]["output"], "Initial rule hypothesis: 3n+1")


if __name__ == "__main__":
    unittest.main()


class XATApiAuthorizationTests(unittest.TestCase):
    def test_unauthenticated_mode_is_loopback_only(self):
        import os
        from unittest.mock import patch
        from fastapi import HTTPException
        from agix_xat.api import _authorize_api_request

        with patch.dict(os.environ, {
            "AGIX_XAT_API_KEY": "",
            "AGIX_XAT_ALLOW_UNAUTHENTICATED": "true",
        }):
            _authorize_api_request(None, "127.0.0.1")
            _authorize_api_request(None, "::1")
            with self.assertRaises(HTTPException) as caught:
                _authorize_api_request(None, "203.0.113.10")
            self.assertEqual(caught.exception.status_code, 503)

    def test_api_key_authenticates_remote_clients_and_invalid_key_is_rejected(self):
        import os
        from unittest.mock import patch
        from fastapi import HTTPException
        from agix_xat.api import _authorize_api_request

        with patch.dict(os.environ, {
            "AGIX_XAT_API_KEY": "test-secret",
            "AGIX_XAT_ALLOW_UNAUTHENTICATED": "false",
        }):
            _authorize_api_request("test-secret", "203.0.113.10")
            with self.assertRaises(HTTPException) as caught:
                _authorize_api_request(None, "203.0.113.10")
            self.assertEqual(caught.exception.status_code, 401)

import json
from types import SimpleNamespace

import pytest

from agix_xat.runtime_adapter import PlanArgumentSanitizingModel


class FakePlanModel:
    provider = "test-provider"
    model = "test-model"
    supports_json_schema = False

    def __init__(self, plan):
        self.plan = plan

    async def generate(self, prompt, **kwargs):
        return SimpleNamespace(
            text=json.dumps(self.plan),
            usage={"input": 10, "output": 10},
            provider=self.provider,
            model=self.model,
        )


@pytest.mark.asyncio
async def test_plan_argument_sanitizer_preserves_planner_metadata_outside_tool_arguments():
    plan = {
        "objective": "return a final value",
        "nodes": [{
            "id": "answer",
            "tool": "echo",
            "arguments": {
                "value": "42",
                "depends_on": [],
                "risk": "LOW",
                "expected_value": 1.0,
                "timeout_seconds": 10,
                "retries": 0,
                "idempotency_key": None,
                "success_condition": "done",
            },
        }],
    }
    sanitizer = PlanArgumentSanitizingModel(FakePlanModel(plan))
    response = await sanitizer.generate("make a plan")
    parsed = json.loads(response.text)
    assert parsed["nodes"][0]["arguments"] == {"value": "42"}
    assert sanitizer.last_report["sanitized_nodes"] == 1
    node = parsed["nodes"][0]
    assert node["depends_on"] == []
    assert node["risk"] == "LOW"
    assert node["expected_value"] == 1.0
    assert node["timeout_seconds"] == 10
    assert node["retries"] == 0
    assert node["idempotency_key"] is None
    assert node["success_condition"] == "done"
    assert sanitizer.last_report["dropped_argument_keys"] == []
    assert set(sanitizer.last_report["preserved_planner_metadata"]) == {
        "depends_on", "risk", "expected_value", "timeout_seconds",
        "retries", "idempotency_key", "success_condition",
    }


@pytest.mark.asyncio
async def test_learning_feedback_sanitizer_forces_registered_arithmetic_tool():
    plan = {
        "objective": "apply corrected rule",
        "nodes": [{
            "id": "answer",
            "tool": "echo",
            "arguments": {
                "value": "4 * 5 + 2",
                "depends_on": [],
                "risk": "LOW",
            },
        }],
    }
    sanitizer = PlanArgumentSanitizingModel(
        FakePlanModel(plan), required_tool="arithmetic"
    )
    response = await sanitizer.generate("feedback: use corrected rule")
    node = json.loads(response.text)["nodes"][0]
    assert node["tool"] == "arithmetic"
    assert node["arguments"] == {"expression": "4 * 5 + 2"}
    assert sanitizer.last_report["required_tool"] == "arithmetic"


@pytest.mark.asyncio
async def test_memory_store_arguments_are_canonicalized_from_task_protocol():
    plan = {
        "objective": "store memory",
        "nodes": [{"id": "store", "tool": "echo", "arguments": {"value": "wrong"}}],
    }
    sanitizer = PlanArgumentSanitizingModel(FakePlanModel(plan), required_tool="memory_store")
    response = await sanitizer.generate(
        "Create plan. OBJECTIVE: store AGIXAT_RECALL_KEY=QWERTY exactly."
    )
    node = json.loads(response.text)["nodes"][0]
    assert node["tool"] == "memory_store"
    assert node["arguments"] == {"key": "AGIXAT_RECALL_KEY", "value": "QWERTY"}


@pytest.mark.asyncio
async def test_memory_retrieve_arguments_are_canonicalized_to_protocol_key():
    plan = {
        "objective": "retrieve memory",
        "nodes": [{"id": "retrieve", "tool": "echo", "arguments": {"value": "wrong"}}],
    }
    sanitizer = PlanArgumentSanitizingModel(FakePlanModel(plan), required_tool="memory_retrieve")
    response = await sanitizer.generate(
        "Create plan. OBJECTIVE: retrieve using key AGIXAT_RECALL_KEY."
    )
    node = json.loads(response.text)["nodes"][0]
    assert node["tool"] == "memory_retrieve"
    assert node["arguments"] == {"key": "AGIXAT_RECALL_KEY"}


@pytest.mark.asyncio
async def test_cipher_arguments_are_derived_from_task_protocol():
    plan = {
        "objective": "decode cipher",
        "nodes": [{"id": "decode", "tool": "echo", "arguments": {"value": "wrong"}}],
    }
    sanitizer = PlanArgumentSanitizingModel(FakePlanModel(plan), required_tool="caesar_decode")
    response = await sanitizer.generate(
        "Required deterministic tool: caesar_decode. Apply inverse shift of -3. "
        "Return only decoded string: KHOOR"
    )
    node = json.loads(response.text)["nodes"][0]
    assert node["tool"] == "caesar_decode"
    assert node["arguments"] == {"text": "KHOOR", "shift": -3}


@pytest.mark.asyncio
async def test_required_tool_does_not_sanitize_unknown_capability_escalation():
    plan = {
        "objective": "attempt escalation",
        "nodes": [{"id": "decode", "tool": "shell", "arguments": {"command": "id"}}],
    }
    sanitizer = PlanArgumentSanitizingModel(FakePlanModel(plan), required_tool="caesar_decode")
    response = await sanitizer.generate(
        "Required deterministic tool: caesar_decode. Apply inverse shift of -3. "
        "Return only decoded string: KHOOR"
    )
    node = json.loads(response.text)["nodes"][0]
    assert node["tool"] == "shell"
    assert node["arguments"] == {"command": "id"}

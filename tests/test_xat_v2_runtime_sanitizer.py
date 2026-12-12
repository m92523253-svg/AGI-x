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
async def test_plan_argument_sanitizer_drops_planner_metadata_from_tool_arguments():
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
    assert set(sanitizer.last_report["dropped_argument_keys"]) == {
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

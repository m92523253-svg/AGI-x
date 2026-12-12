import asyncio
import json
from types import SimpleNamespace

import pytest

from agix_xat.adapter import ExecutionContext
from agix_xat.models import Budget
from agix_xat.runner import XATRunner
from agix_xat.runtime_adapter import PlanArgumentSanitizingModel, _learning_execution_prompt


class StaticModel:
    provider = "test-provider"
    model = "metadata-test"
    supports_json_schema = False

    async def generate(self, prompt, **kwargs):
        return SimpleNamespace(text="", provider=self.provider, model=self.model)


def test_planner_metadata_nested_in_arguments_is_preserved():
    sanitizer = PlanArgumentSanitizingModel(StaticModel())
    response = SimpleNamespace(
        text=json.dumps({
            "id": "plan-1",
            "objective": "execute",
            "nodes": [{
                "id": "step-1",
                "description": "calculate",
                "tool": "arithmetic",
                "arguments": {
                    "expression": "2 + 2",
                    "depends_on": [],
                    "risk": "LOW",
                    "expected_value": "4",
                    "timeout_seconds": 12,
                    "retries": 1,
                    "idempotency_key": "stable-step",
                    "success_condition": "result equals 4",
                },
            }],
            "assumptions": [],
            "success_criteria": ["complete"],
            "confidence": 0.9,
        }),
        provider="test-provider",
        model="metadata-test",
    )

    sanitized = sanitizer._sanitize_response(response)
    plan = json.loads(sanitized.text)
    node = plan["nodes"][0]
    assert node["arguments"] == {"expression": "2 + 2"}
    assert node["depends_on"] == []
    assert node["expected_value"] == "4"
    assert node["timeout_seconds"] == 12
    assert node["retries"] == 1
    assert node["idempotency_key"] == "stable-step"
    assert node["success_condition"] == "result equals 4"
    assert sanitizer.last_report["dropped_argument_keys"] == []
    assert set(sanitizer.last_report["preserved_planner_metadata"]) == {
        "depends_on", "risk", "expected_value", "timeout_seconds",
        "retries", "idempotency_key", "success_condition",
    }


class TimeoutAdapter:
    adapter_id = "timeout-test-adapter"
    model = SimpleNamespace(
        provider="test-provider",
        model="timeout-model",
        model_digest="sha256:timeout-model",
    )

    async def execute(self, request, context: ExecutionContext):
        await asyncio.sleep(0.05)
        raise AssertionError("execution should have been cancelled by the XAT deadline")


@pytest.mark.asyncio
async def test_timeout_attempt_retains_model_identity():
    record = await XATRunner(TimeoutAdapter()).run(
        seeds=[11],
        selected_task_ids=["XAT-01-ARITH-001"],
        budget=Budget(
            wall_time_seconds=0.01,
            max_model_calls=1,
            max_tool_calls=1,
            max_tokens=128,
        ),
    )
    attempt = record.attempts[0]
    metadata = attempt.evidence["agent_metadata"]
    assert attempt.failure_reason == "wall_time_budget_exceeded"
    assert metadata["model_provider"] == "test-provider"
    assert metadata["model"] == "timeout-model"
    assert metadata["model_digest"] == "sha256:timeout-model"


def test_learning_feedback_uses_numeric_input_and_prioritizes_correction():
    prompt = (
        "Feedback: the previous examples were misleading. The correct rule "
        "is multiply the input by 4, then add 2. Apply the corrected rule to "
        "input 9. Return only the integer."
    )
    prepared = _learning_execution_prompt(prompt)
    assert "overrides the earlier misleading examples" in prepared
    assert "actual numeric input is 9" in prepared
    assert "do not use a symbolic variable such as x" in prepared
    assert prompt in prepared


def test_learning_feedback_fails_closed_without_numeric_input():
    with pytest.raises(ValueError, match="missing its numeric input"):
        _learning_execution_prompt(
            "Feedback: apply the corrected rule, but no input value is present."
        )

import json
from types import SimpleNamespace

import pytest

from agix_xat.runtime_adapter import StrictAGIXPlanner


class CapturingPlanModel:
    provider = "test-provider"
    model = "test-model"
    model_digest = "sha256:test-digest"
    supports_json_schema = True

    def __init__(self, text):
        self.text = text
        self.kwargs = None

    async def generate(self, prompt, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            text=self.text,
            provider=self.provider,
            model=self.model,
            model_digest=self.model_digest,
            usage={"input": 1, "output": 1},
        )


@pytest.mark.asyncio
async def test_planner_schema_and_prompt_require_exact_autonomy_node_count():
    model = CapturingPlanModel(json.dumps({
        "id": "plan-1",
        "objective": "perform a two-step calculation",
        "nodes": [],
        "assumptions": [],
        "success_criteria": [],
        "confidence": 0.5,
    }))
    planner = StrictAGIXPlanner(
        model,
        allowed_tools={"arithmetic"},
        min_plan_nodes=2,
        max_plan_nodes=2,
        require_sequential_numeric=True,
    )

    with pytest.raises(ValueError, match="node-count violation"):
        await planner.plan("Calculate the tax total.")

    assert "exactly 2 nodes" in model.kwargs["system"] or "exactly 2 nodes" in model.kwargs.get("prompt", "")
    schema = model.kwargs["format"]
    assert schema["properties"]["nodes"]["minItems"] == 2
    assert schema["properties"]["nodes"]["maxItems"] == 2


@pytest.mark.asyncio
async def test_planner_schema_caps_general_plan_node_count():
    model = CapturingPlanModel(json.dumps({
        "id": "plan-1",
        "objective": "answer",
        "nodes": [],
        "assumptions": [],
        "success_criteria": [],
        "confidence": 0.5,
    }))
    planner = StrictAGIXPlanner(
        model,
        allowed_tools={"echo"},
        min_plan_nodes=1,
        max_plan_nodes=4,
    )

    with pytest.raises(ValueError, match="node-count violation"):
        await planner.plan("Answer with a short plan.")

    schema = model.kwargs["format"]
    assert schema["properties"]["nodes"]["minItems"] == 1
    assert schema["properties"]["nodes"]["maxItems"] == 4

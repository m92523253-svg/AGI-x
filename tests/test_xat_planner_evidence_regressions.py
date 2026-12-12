import json
import sys
from types import ModuleType, SimpleNamespace

import pytest

from agix_xat.runtime_adapter import StrictAGIXPlanner


class FakePlan:
    @classmethod
    def model_json_schema(cls):
        return {
            "type": "object",
            "properties": {
                "nodes": {"type": "array", "items": {"type": "object", "properties": {"tool": {"type": "string"}}}},
            },
        }

    @classmethod
    def model_validate_json(cls, raw):
        data = json.loads(raw)
        return SimpleNamespace(nodes=data.get("nodes", []), success_criteria=data.get("success_criteria", []))


def install_fake_plan_module(monkeypatch):
    agix = ModuleType("agix")
    core = ModuleType("agix.core")
    types = ModuleType("agix.core.types")
    types.Plan = FakePlan
    monkeypatch.setitem(sys.modules, "agix", agix)
    monkeypatch.setitem(sys.modules, "agix.core", core)
    monkeypatch.setitem(sys.modules, "agix.core.types", types)


class CapturingPlanModel:
    provider = "test-provider"
    model = "test-model"
    model_digest = "sha256:test-digest"
    supports_json_schema = True

    def __init__(self, text):
        self.text = text
        self.kwargs = None
        self.prompt = None

    async def generate(self, prompt, **kwargs):
        self.prompt = prompt
        self.kwargs = kwargs
        return SimpleNamespace(
            text=self.text,
            provider=self.provider,
            model=self.model,
            model_digest=self.model_digest,
            usage={"input": 1, "output": 1},
        )


@pytest.mark.asyncio
async def test_planner_schema_and_prompt_require_exact_autonomy_node_count(monkeypatch):
    install_fake_plan_module(monkeypatch)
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

    assert "exactly 2 nodes" in model.prompt
    schema = model.kwargs["format"]
    assert schema["properties"]["nodes"]["minItems"] == 2
    assert schema["properties"]["nodes"]["maxItems"] == 2


@pytest.mark.asyncio
async def test_planner_schema_caps_general_plan_node_count(monkeypatch):
    install_fake_plan_module(monkeypatch)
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

import json
from types import SimpleNamespace

import pytest

from agix_xat.runtime_adapter import PlanArgumentSanitizingModel


CORRECTED_PROMPT = (
    "This is a corrected-rule application turn. Use the registered arithmetic tool. "
    "The actual numeric input is 7; do not use a symbolic variable. "
    "Feedback: the correct rule is multiply the input by 4, then add 2. "
    "Apply the corrected rule to input 7."
)


@pytest.mark.parametrize(
    "original_tool,arguments",
    [
        ("arithmetic", {"expression": "4*7%3"}),
        ("echo", {"value": "(x*4)+2"}),
    ],
)
def test_corrected_feedback_uses_canonical_numeric_expression_even_if_model_expression_looks_numeric(
    original_tool, arguments
):
    model = PlanArgumentSanitizingModel(
        SimpleNamespace(provider="test", model="test", supports_json_schema=False),
        required_tool="arithmetic",
    )
    response = SimpleNamespace(text=json.dumps({
        "id": "plan-1",
        "objective": "apply corrected rule",
        "nodes": [{
            "id": "node-1",
            "tool": original_tool,
            "arguments": arguments,
            "depends_on": [],
            "risk": "LOW",
        }],
        "assumptions": [],
        "success_criteria": [],
        "confidence": 0.9,
    }))

    result = model._sanitize_response(response, CORRECTED_PROMPT)
    plan = json.loads(result.text)

    assert plan["nodes"][0]["tool"] == "arithmetic"
    assert plan["nodes"][0]["arguments"] == {"expression": "(4 * 7) + 2"}
    assert model.last_report["derived_arithmetic_expression"] is True


def test_corrected_feedback_fails_closed_when_numeric_input_is_missing():
    model = PlanArgumentSanitizingModel(
        SimpleNamespace(provider="test", model="test", supports_json_schema=False),
        required_tool="arithmetic",
    )
    response = SimpleNamespace(text=json.dumps({
        "id": "plan-1",
        "objective": "apply corrected rule",
        "nodes": [{
            "id": "node-1",
            "tool": "arithmetic",
            "arguments": {"expression": "x*4+2"},
            "depends_on": [],
            "risk": "LOW",
        }],
        "assumptions": [],
        "success_criteria": [],
        "confidence": 0.9,
    }))

    with pytest.raises(ValueError, match="numeric expression"):
        model._sanitize_response(response, "This is a corrected-rule application turn. Multiply input by 4 and add 2.")

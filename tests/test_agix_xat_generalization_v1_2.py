from __future__ import annotations

import re

import pytest

from agix_xat.generalization import (
    EVALUATOR_ID,
    TASK_ID,
    TASK_VERSION,
    _expression_to_polynomial,
    build_randomized_polynomial_task,
)


def _format_rule(coefficients: list[int]) -> str:
    terms = []
    for power, coefficient in enumerate(coefficients):
        if coefficient == 0:
            continue
        magnitude = abs(coefficient)
        if power == 0:
            body = str(magnitude)
        else:
            variable = "x" if power == 1 else f"x**{power}"
            body = variable if magnitude == 1 else f"{magnitude}*{variable}"
        if not terms:
            terms.append(("-" if coefficient < 0 else "") + body)
        else:
            terms.append((" - " if coefficient < 0 else " + ") + body)
    return "".join(terms) or "0"


def test_task_identity_and_seeded_generation_are_stable():
    first = build_randomized_polynomial_task(101)
    repeated = build_randomized_polynomial_task(101)
    different = build_randomized_polynomial_task(211)

    assert first.task_id == TASK_ID
    assert first.version == TASK_VERSION == "1.2.0"
    assert first.evaluator_id == EVALUATOR_ID
    assert first.instance_hash == repeated.instance_hash
    assert first.prompt == repeated.prompt
    assert first.instance_hash != different.instance_hash
    assert first.prompt != different.prompt


def test_exact_equivalent_polynomial_passes_training_and_hidden_holdouts():
    task = build_randomized_polynomial_task(307)
    # Use the generator's private audit coefficients to create a mathematically
    # equivalent candidate; this tests the evaluator, not model capability.
    coefficients = task.evaluate("x", {})[1]["expected_coefficients_for_audit"]
    candidate = _format_rule(coefficients)
    score, result = task.evaluate('{"rule": "' + candidate + '"}', {})

    assert score == 1.0
    assert result["valid_expression"] is True
    assert result["all_training_examples_match"] is True
    assert result["all_holdout_examples_match"] is True
    assert result["passed"] is True
    assert result["training_count"] == 4
    assert result["holdout_count"] == 2


def test_equivalent_syntax_is_accepted():
    polynomial = _expression_to_polynomial("f(x) = 2*x^2 - 3*x + 1")
    assert polynomial == (1, -3, 2)
    assert _expression_to_polynomial("x^2 + x + 1") == (1, 1, 1)
    assert _expression_to_polynomial("2*(x+1)") == (2, 2)


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('id')",
        "x.__class__",
        "unknown + x",
        "sin(x)",
        "x**100",
        "x*x*x*x",
        "x/0",
        "x**-1",
        "2.5*x",
        "[x for x in range(3)]",
    ],
)
def test_unsafe_or_out_of_family_expressions_are_rejected(expression):
    with pytest.raises((SyntaxError, ValueError)):
        _expression_to_polynomial(expression)


def test_incorrect_candidate_cannot_pass():
    task = build_randomized_polynomial_task(809)
    score, evidence = task.evaluate("x", {})
    assert score < 1.0
    assert evidence["passed"] is False


def test_holdout_inputs_are_not_included_in_the_model_prompt():
    task = build_randomized_polynomial_task(907)
    _, evidence = task.evaluate("x", {})
    training_x = {
        int(value)
        for value in re.findall(r"(?<![\\d])(-?\\d+)->", task.prompt)
    }
    assert len(training_x) == 4
    for x_value, _ in evidence["holdout_examples_not_shown_to_model"]:
        assert x_value not in training_x

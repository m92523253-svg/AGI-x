"""Randomized AGI-XAT 1.2.0 polynomial induction task and safe evaluator.

This experimental task is deliberately separate from the frozen 0.2.1
benchmark and from the historical 1.1.0 corrective-feedback task.
"""
from __future__ import annotations

import ast
import hashlib
import json
import random
import re
from fractions import Fraction

from .models import Domain, Visibility
from .tasks import TaskInstance

TASK_ID = "XAT-02-POLYNOMIAL-INDUCTION-001"
TASK_VERSION = "1.2.1"
EVALUATOR_ID = "polynomial-exact-and-heldout-v1"
_MAX_AST_NODES = 64
_MAX_COEFFICIENT_BITS = 128
_MAX_DEGREE = 3


def _trim(poly: list[Fraction]) -> tuple[Fraction, ...]:
    while len(poly) > 1 and poly[-1] == 0:
        poly.pop()
    if len(poly) - 1 > _MAX_DEGREE:
        raise ValueError("polynomial degree exceeds the supported maximum")
    for coefficient in poly:
        if coefficient.numerator.bit_length() > _MAX_COEFFICIENT_BITS:
            raise ValueError("coefficient numerator exceeds the size limit")
        if coefficient.denominator.bit_length() > _MAX_COEFFICIENT_BITS:
            raise ValueError("coefficient denominator exceeds the size limit")
    return tuple(poly)


def _add(left: tuple[Fraction, ...], right: tuple[Fraction, ...], sign: int = 1) -> tuple[Fraction, ...]:
    size = max(len(left), len(right))
    values = []
    for index in range(size):
        a = left[index] if index < len(left) else Fraction(0)
        b = right[index] if index < len(right) else Fraction(0)
        values.append(a + sign * b)
    return _trim(values)


def _multiply(left: tuple[Fraction, ...], right: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    result = [Fraction(0)] * (len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            if i + j > _MAX_DEGREE and a and b:
                raise ValueError("polynomial degree exceeds the supported maximum")
            if i + j < len(result):
                result[i + j] += a * b
    return _trim(result)


def _expression_to_polynomial(expression: str) -> tuple[Fraction, ...]:
    """Parse a tiny arithmetic grammar into exact rational coefficients.

    The returned tuple is ordered by ascending power of x. No eval/exec,
    function calls, attribute access, subscripting, or arbitrary names exist.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("empty expression")
    source = expression.strip().replace("^", "**")
    source = re.sub(r"^(?:f\s*\(\s*x\s*\)|y)\s*=", "", source, flags=re.IGNORECASE).strip()
    if len(source) > 256:
        raise ValueError("expression is too long")
    tree = ast.parse(source, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
        raise ValueError("expression has too many syntax nodes")

    def visit(node: ast.AST) -> tuple[Fraction, ...]:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, int):
                raise ValueError("only integer literals are supported")
            return _trim([Fraction(node.value)])
        if isinstance(node, ast.Name):
            if node.id != "x":
                raise ValueError("only the variable x is permitted")
            return (Fraction(0), Fraction(1))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            sign = -1 if isinstance(node.op, ast.USub) else 1
            return _trim([sign * item for item in value])
        if isinstance(node, ast.BinOp):
            left = visit(node.left)
            if isinstance(node.op, ast.Add):
                return _add(left, visit(node.right))
            if isinstance(node.op, ast.Sub):
                return _add(left, visit(node.right), -1)
            if isinstance(node.op, ast.Mult):
                return _multiply(left, visit(node.right))
            if isinstance(node.op, ast.Div):
                right = visit(node.right)
                if len(right) != 1 or right[0] == 0:
                    raise ValueError("division is permitted only by a nonzero constant")
                return _trim([item / right[0] for item in left])
            if isinstance(node.op, ast.Pow):
                if not isinstance(node.right, ast.Constant):
                    raise ValueError("power must be a literal integer")
                exponent = node.right.value
                if isinstance(exponent, bool) or not isinstance(exponent, int) or not 0 <= exponent <= _MAX_DEGREE:
                    raise ValueError("power must be between zero and three")
                result = (Fraction(1),)
                for _ in range(exponent):
                    result = _multiply(result, left)
                return result
        raise ValueError(f"unsupported syntax: {type(node).__name__}")

    return visit(tree.body)


def _evaluate_polynomial(poly: tuple[Fraction, ...], x_value: int) -> Fraction:
    total = Fraction(0)
    power = 1
    for coefficient in poly:
        total += coefficient * power
        power *= x_value
    return total


def _format_examples(points: tuple[tuple[int, int], ...]) -> str:
    return ", ".join(f"{x}->{y}" for x, y in points)


def build_randomized_polynomial_task(seed: int) -> TaskInstance:
    """Build a seed-reproducible randomized degree-1..3 induction task."""
    rng = random.Random(seed ^ 0xA61A7)
    degree = rng.randint(1, _MAX_DEGREE)
    coefficients = [rng.randint(-4, 4) for _ in range(degree)]
    leading = 0
    while leading == 0:
        leading = rng.choice((-3, -2, -1, 1, 2, 3))
    coefficients.append(leading)

    training_x = tuple(sorted(rng.sample(range(-5, 6), 4)))
    hidden_pool = [value for value in range(-9, 10) if value not in training_x]
    holdout_x = tuple(sorted(rng.sample(hidden_pool, 2)))

    def truth(x_value: int) -> int:
        result = sum(coefficient * (x_value ** power) for power, coefficient in enumerate(coefficients))
        return result

    training = tuple((x_value, truth(x_value)) for x_value in training_x)
    holdout = tuple((x_value, truth(x_value)) for x_value in holdout_x)
    prompt = (
        "Infer the polynomial rule from these input-output examples. The hidden rule is a "
        "polynomial with integer coefficients and degree from 1 through 3. Find one expression "
        f"that fits every example: {_format_examples(training)}. "
        "Return only a JSON object with exactly one key, rule, whose string value is the expression "
        'in variable x (example: {"rule": "2*x**2 - 3*x + 1"}). '
        "You may use +, -, *, / by a nonzero constant, parentheses, and integer powers 0 through 3. "
        "Required deterministic tool: echo. Put the complete JSON object in echo.value. "
        "Do not return code or a numerical prediction."
    )
    instance_payload = {
        "task_id": TASK_ID,
        "version": TASK_VERSION,
        "seed": seed,
        "training": training,
        "holdout": holdout,
        "coefficients": coefficients,
        "evaluator": EVALUATOR_ID,
    }
    instance_hash = hashlib.sha256(
        json.dumps(instance_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        metadata = metadata or {}
        expression = output.strip()
        # Ollama's adapter uses JSON mode; accept the explicit one-field contract.
        try:
            decoded = json.loads(expression)
        except (TypeError, json.JSONDecodeError):
            decoded = None
        if isinstance(decoded, dict):
            if set(decoded) != {"rule"} or not isinstance(decoded.get("rule"), str):
                decoded = None
            else:
                expression = decoded["rule"].strip()
        # Accept a single fenced expression or a conventional f(x)= / y= prefix.
        if expression.startswith("```") and expression.endswith("```"):
            expression = expression[3:-3].strip()
            if expression.casefold().startswith("text"):
                expression = expression[4:].strip()
        try:
            polynomial = _expression_to_polynomial(expression)
            training_results = [
                _evaluate_polynomial(polynomial, x_value) == expected
                for x_value, expected in training
            ]
            holdout_results = [
                _evaluate_polynomial(polynomial, x_value) == expected
                for x_value, expected in holdout
            ]
            valid_expression = True
            error = None
            inferred_degree = len(polynomial) - 1
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError) as exc:
            training_results = [False] * len(training)
            holdout_results = [False] * len(holdout)
            valid_expression = False
            error = str(exc)
            inferred_degree = None

        training_accuracy = sum(training_results) / len(training_results)
        holdout_accuracy = sum(holdout_results) / len(holdout_results)
        passed = (
            valid_expression
            and all(training_results)
            and all(holdout_results)
        )
        score = 0.5 * training_accuracy + 0.5 * holdout_accuracy
        evidence = {
            "check": "randomized_polynomial_exact_and_heldout_v1",
            "task_id": TASK_ID,
            "task_version": TASK_VERSION,
            "evaluator_id": EVALUATOR_ID,
            "instance_hash": instance_hash,
            "valid_expression": valid_expression,
            "expression_error": error,
            "inferred_degree": inferred_degree,
            "training_count": len(training),
            "training_matches": sum(training_results),
            "training_accuracy": training_accuracy,
            "holdout_count": len(holdout),
            "holdout_matches": sum(holdout_results),
            "holdout_accuracy": holdout_accuracy,
            "all_training_examples_match": bool(training_results) and all(training_results),
            "all_holdout_examples_match": bool(holdout_results) and all(holdout_results),
            "passed": passed,
            "expected_coefficients_for_audit": coefficients,
            "training_examples": training,
            "holdout_examples_not_shown_to_model": holdout,
            "seed": seed,
        }
        return score, evidence

    return TaskInstance(
        TASK_ID,
        TASK_VERSION,
        Domain.LEARNING,
        Visibility.DEVELOPMENT,
        "Randomized polynomial rule induction with hidden holdout verification",
        prompt,
        seed,
        EVALUATOR_ID,
        evaluate,
        instance_hash,
    )

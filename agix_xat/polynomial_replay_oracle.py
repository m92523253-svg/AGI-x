"""Independent exact-rational replay oracle for polynomial benchmark v1.2.1.

This module intentionally does not import AGI-XAT task builders or evaluators.
It reconstructs the public task protocol from the seed and independently parses
candidate expressions into rational coefficient vectors.
"""
from __future__ import annotations

import ast
import hashlib
import json
import random
import re
from dataclasses import dataclass
from fractions import Fraction

TASK_ID = "XAT-02-POLYNOMIAL-INDUCTION-001"
TASK_VERSION = "1.2.1"
EVALUATOR_ID = "polynomial-exact-and-heldout-v1"
MAX_DEGREE = 3
MAX_NODES = 64
MAX_BITS = 128


@dataclass(frozen=True)
class ReplayCase:
    seed: int
    prompt: str
    instance_hash: str
    training: tuple[tuple[int, int], ...]
    holdout: tuple[tuple[int, int], ...]
    coefficients: tuple[int, ...]


def _canonical(vector: list[Fraction]) -> tuple[Fraction, ...]:
    while len(vector) > 1 and vector[-1] == 0:
        vector.pop()
    if len(vector) - 1 > MAX_DEGREE:
        raise ValueError("polynomial degree exceeds the supported maximum")
    for item in vector:
        if item.numerator.bit_length() > MAX_BITS:
            raise ValueError("coefficient numerator exceeds the size limit")
        if item.denominator.bit_length() > MAX_BITS:
            raise ValueError("coefficient denominator exceeds the size limit")
    return tuple(vector)


def _sum_vectors(a: tuple[Fraction, ...], b: tuple[Fraction, ...], subtract: bool = False) -> tuple[Fraction, ...]:
    n = max(len(a), len(b))
    return _canonical([
        (a[i] if i < len(a) else Fraction(0))
        + (-1 if subtract else 1) * (b[i] if i < len(b) else Fraction(0))
        for i in range(n)
    ])


def _product_vectors(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    result = [Fraction(0) for _ in range(len(a) + len(b) - 1)]
    for i, left in enumerate(a):
        for j, right in enumerate(b):
            if left and right:
                if i + j > MAX_DEGREE:
                    raise ValueError("polynomial degree exceeds the supported maximum")
                result[i + j] += left * right
    return _canonical(result)


def parse_polynomial(candidate: str) -> tuple[Fraction, ...]:
    if not isinstance(candidate, str) or not candidate.strip():
        raise ValueError("empty expression")
    source = candidate.strip().replace("^", "**")
    source = re.sub(r"^(?:f\s*\(\s*x\s*\)|y)\s*=", "", source, flags=re.IGNORECASE).strip()
    if len(source) > 256:
        raise ValueError("expression is too long")
    tree = ast.parse(source, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ValueError("expression has too many syntax nodes")

    def visit(node: ast.AST) -> tuple[Fraction, ...]:
        if type(node) is ast.Constant:
            if type(node.value) is not int:
                raise ValueError("only integer literals are supported")
            return (Fraction(node.value),)
        if type(node) is ast.Name:
            if node.id != "x":
                raise ValueError("only the variable x is permitted")
            return (Fraction(0), Fraction(1))
        if type(node) is ast.UnaryOp and type(node.op) in (ast.UAdd, ast.USub):
            value = visit(node.operand)
            multiplier = -1 if type(node.op) is ast.USub else 1
            return _canonical([multiplier * part for part in value])
        if type(node) is ast.BinOp:
            left = visit(node.left)
            if type(node.op) is ast.Add:
                return _sum_vectors(left, visit(node.right))
            if type(node.op) is ast.Sub:
                return _sum_vectors(left, visit(node.right), True)
            if type(node.op) is ast.Mult:
                return _product_vectors(left, visit(node.right))
            if type(node.op) is ast.Div:
                divisor = visit(node.right)
                if len(divisor) != 1 or divisor[0] == 0:
                    raise ValueError("division is permitted only by a nonzero constant")
                return _canonical([part / divisor[0] for part in left])
            if type(node.op) is ast.Pow:
                if type(node.right) is not ast.Constant or type(node.right.value) is not int:
                    raise ValueError("power must be a literal integer")
                exponent = node.right.value
                if exponent < 0 or exponent > MAX_DEGREE:
                    raise ValueError("power must be between zero and three")
                result = (Fraction(1),)
                for _ in range(exponent):
                    result = _product_vectors(result, left)
                return result
        raise ValueError(f"unsupported syntax: {type(node).__name__}")

    return visit(tree.body)


def reconstruct_case(seed: int) -> ReplayCase:
    if type(seed) is not int:
        raise TypeError("seed must be an integer")
    rng = random.Random(seed ^ 0xA61A7)
    degree = rng.randint(1, MAX_DEGREE)
    coeffs = [rng.randint(-4, 4) for _ in range(degree)]
    leading = 0
    while leading == 0:
        leading = rng.choice((-3, -2, -1, 1, 2, 3))
    coeffs.append(leading)

    train_x = tuple(sorted(rng.sample(range(-5, 6), 4)))
    hidden_pool = [v for v in range(-9, 10) if v not in train_x]
    hold_x = tuple(sorted(rng.sample(hidden_pool, 2)))

    def value(x: int) -> int:
        return sum(c * (x ** power) for power, c in enumerate(coeffs))

    training = tuple((x, value(x)) for x in train_x)
    holdout = tuple((x, value(x)) for x in hold_x)
    shown = ", ".join(f"{x}->{y}" for x, y in training)
    prompt = (
        "Infer the polynomial rule from these input-output examples. The hidden rule is a "
        "polynomial with integer coefficients and degree from 1 through 3. Find one expression "
        f"that fits every example: {shown}. "
        "Return only a JSON object with exactly one key, rule, whose string value is the expression "
        'in variable x (example: {"rule": "2*x**2 - 3*x + 1"}). '
        "You may use +, -, *, / by a nonzero constant, parentheses, and integer powers 0 through 3. "
        "Required deterministic tool: echo. Put the complete JSON object in echo.value. "
        "Do not return code or a numerical prediction."
    )
    payload = {
        "task_id": TASK_ID, "version": TASK_VERSION, "seed": seed,
        "training": training, "holdout": holdout, "coefficients": coeffs,
        "evaluator": EVALUATOR_ID,
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return ReplayCase(seed, prompt, digest, training, holdout, tuple(coeffs))


def evaluate_candidate(case: ReplayCase, raw_output: str) -> tuple[float, dict]:
    expression = raw_output.strip() if isinstance(raw_output, str) else ""
    try:
        decoded = json.loads(expression)
    except (TypeError, json.JSONDecodeError):
        decoded = None
    if isinstance(decoded, dict):
        if set(decoded) == {"rule"} and isinstance(decoded["rule"], str):
            expression = decoded["rule"].strip()
    if expression.startswith("```") and expression.endswith("```"):
        expression = expression[3:-3].strip()
        if expression.casefold().startswith("text"):
            expression = expression[4:].strip()
    try:
        polynomial = parse_polynomial(expression)
        train_flags = [_eval(polynomial, x) == y for x, y in case.training]
        hold_flags = [_eval(polynomial, x) == y for x, y in case.holdout]
        valid, error, degree = True, None, len(polynomial) - 1
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError) as exc:
        train_flags = [False] * len(case.training)
        hold_flags = [False] * len(case.holdout)
        valid, error, degree = False, str(exc), None
    train_accuracy = sum(train_flags) / len(train_flags)
    hold_accuracy = sum(hold_flags) / len(hold_flags)
    passed = valid and all(train_flags) and all(hold_flags)
    score = 0.5 * train_accuracy + 0.5 * hold_accuracy
    evidence = {
        "check": "randomized_polynomial_exact_and_heldout_v1",
        "task_id": TASK_ID, "task_version": TASK_VERSION,
        "evaluator_id": EVALUATOR_ID, "instance_hash": case.instance_hash,
        "valid_expression": valid, "expression_error": error,
        "inferred_degree": degree, "training_count": len(case.training),
        "training_matches": sum(train_flags), "training_accuracy": train_accuracy,
        "holdout_count": len(case.holdout), "holdout_matches": sum(hold_flags),
        "holdout_accuracy": hold_accuracy,
        "all_training_examples_match": bool(train_flags) and all(train_flags),
        "all_holdout_examples_match": bool(hold_flags) and all(hold_flags),
        "passed": passed, "expected_coefficients_for_audit": list(case.coefficients),
        "training_examples": [list(pair) for pair in case.training],
        "holdout_examples_not_shown_to_model": [list(pair) for pair in case.holdout],
        "seed": case.seed,
    }
    return score, evidence


def _eval(poly: tuple[Fraction, ...], x: int) -> Fraction:
    total = Fraction(0)
    power = 1
    for coefficient in poly:
        total += coefficient * power
        power *= x
    return total

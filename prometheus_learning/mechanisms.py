"""Bounded exact-rational mechanism language.

Mechanisms are inert typed data. They are never Python source and are evaluated
by this small interpreter without eval, imports, filesystem, network or reflection.
"""
from __future__ import annotations

import hashlib
import json
import re
from math import gcd
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Mapping

_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_ALLOWED = {"add", "sub", "mul", "div", "neg"}


class MechanismExecutionError(ValueError):
    """A mechanism is invalid or cannot be safely evaluated."""


def _fraction(value: object) -> Fraction:
    if isinstance(value, bool) or isinstance(value, float):
        raise MechanismExecutionError("only exact integer or rational inputs are accepted")
    if isinstance(value, str) and len(value) > 256:
        raise MechanismExecutionError("rational string exceeds the 256-character limit")
    try:
        result = value if isinstance(value, Fraction) else Fraction(value)
    except (TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
        raise MechanismExecutionError("invalid exact rational value") from exc
    if result.numerator.bit_length() > 4096 or result.denominator.bit_length() > 4096:
        raise MechanismExecutionError("rational value exceeds the 4096-bit limit")
    return result


def fraction_text(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def _bounded_add(left: Fraction, right: Fraction, limit: int, *, subtract: bool = False) -> Fraction:
    common = gcd(left.denominator, right.denominator)
    left_scale = right.denominator // common
    right_scale = left.denominator // common
    if max(left.numerator.bit_length() + left_scale.bit_length(),
           right.numerator.bit_length() + right_scale.bit_length()) > limit + 1:
        raise MechanismExecutionError("rational addition exceeds bit limit")
    numerator = left.numerator * left_scale
    other = right.numerator * right_scale
    numerator = numerator - other if subtract else numerator + other
    denominator = right_scale * right.denominator
    if numerator.bit_length() > limit or denominator.bit_length() > limit:
        raise MechanismExecutionError("rational addition exceeds bit limit")
    return Fraction(numerator, denominator)


def _bounded_multiply(left: Fraction, right: Fraction, limit: int) -> Fraction:
    cross_left = gcd(abs(left.numerator), right.denominator)
    cross_right = gcd(abs(right.numerator), left.denominator)
    a, d = left.numerator // cross_left, right.denominator // cross_left
    b, c = right.numerator // cross_right, left.denominator // cross_right
    if a.bit_length() + b.bit_length() > limit + 1 or c.bit_length() + d.bit_length() > limit + 1:
        raise MechanismExecutionError("rational multiplication exceeds bit limit")
    numerator, denominator = a * b, c * d
    if numerator.bit_length() > limit or denominator.bit_length() > limit:
        raise MechanismExecutionError("rational multiplication exceeds bit limit")
    return Fraction(numerator, denominator)


def _bounded_divide(left: Fraction, right: Fraction, limit: int) -> Fraction:
    if right == 0:
        raise MechanismExecutionError("division by zero")
    cross_num = gcd(abs(left.numerator), abs(right.numerator))
    cross_den = gcd(left.denominator, right.denominator)
    a, b = left.numerator // cross_num, right.numerator // cross_num
    d, c = right.denominator // cross_den, left.denominator // cross_den
    if a.bit_length() + d.bit_length() > limit + 1 or c.bit_length() + b.bit_length() > limit + 1:
        raise MechanismExecutionError("rational division exceeds bit limit")
    numerator, denominator = a * d, c * b
    if denominator < 0:
        numerator, denominator = -numerator, -denominator
    if numerator.bit_length() > limit or denominator.bit_length() > limit:
        raise MechanismExecutionError("rational division exceeds bit limit")
    return Fraction(numerator, denominator)


@dataclass(frozen=True)
class RationalExpression:
    op: str
    value: str | None = None
    left: "RationalExpression | None" = None
    right: "RationalExpression | None" = None

    @classmethod
    def constant(cls, value: int | str | Fraction) -> "RationalExpression":
        return cls("const", value=fraction_text(_fraction(value)))

    @classmethod
    def input(cls, name: str) -> "RationalExpression":
        return cls("input", value=name)

    @classmethod
    def unary(cls, op: str, child: "RationalExpression") -> "RationalExpression":
        return cls(op, left=child)

    @classmethod
    def binary(cls, op: str, left: "RationalExpression", right: "RationalExpression") -> "RationalExpression":
        return cls(op, left=left, right=right)


@dataclass(frozen=True)
class RationalInputBound:
    name: str
    minimum: str
    maximum: str


@dataclass(frozen=True)
class RationalMechanism:
    mechanism_id: str
    inputs: tuple[str, ...]
    outputs: Mapping[str, RationalExpression]
    bounds: tuple[RationalInputBound, ...] = ()
    assumptions: tuple[str, ...] = ()
    invariants: tuple[str, ...] = ()
    failure_boundaries: tuple[str, ...] = ()
    counterexamples: tuple[Mapping[str, str], ...] = ()
    provenance: Mapping[str, str] = field(default_factory=dict)
    version: int = 1
    parent_id: str | None = None


@dataclass(frozen=True)
class CompilerLimits:
    max_nodes: int = 256
    max_depth: int = 32
    max_abs_value_bits: int = 4096

    def __post_init__(self) -> None:
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 1
               for value in (self.max_nodes, self.max_depth, self.max_abs_value_bits)):
            raise ValueError("compiler limits must be positive integers")


def _expr_payload(node: RationalExpression) -> dict:
    return {
        "op": node.op, "value": node.value,
        "left": _expr_payload(node.left) if node.left else None,
        "right": _expr_payload(node.right) if node.right else None,
    }


def mechanism_payload(mechanism: RationalMechanism) -> dict:
    return {
        "mechanism_id": mechanism.mechanism_id,
        "version": mechanism.version,
        "parent_id": mechanism.parent_id,
        "inputs": list(mechanism.inputs),
        "outputs": {k: _expr_payload(v) for k, v in sorted(mechanism.outputs.items())},
        "bounds": [{"name": b.name, "minimum": b.minimum, "maximum": b.maximum} for b in mechanism.bounds],
        "assumptions": list(mechanism.assumptions),
        "invariants": list(mechanism.invariants),
        "failure_boundaries": list(mechanism.failure_boundaries),
        "counterexamples": [dict(x) for x in mechanism.counterexamples],
        "provenance": dict(sorted(mechanism.provenance.items())),
    }


def mechanism_sha256(mechanism: RationalMechanism) -> str:
    raw = json.dumps(mechanism_payload(mechanism), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class RationalMechanismCompiler:
    def __init__(self, limits: CompilerLimits | None = None) -> None:
        self.limits = limits or CompilerLimits()

    def validate(self, mechanism: RationalMechanism) -> tuple[str, ...]:
        errors: list[str] = []
        if not isinstance(mechanism.mechanism_id, str) or not _IDENTIFIER.fullmatch(mechanism.mechanism_id):
            errors.append("mechanism_id must be a lowercase identifier")
        if isinstance(mechanism.version, bool) or not isinstance(mechanism.version, int) or mechanism.version < 1:
            errors.append("version must be a positive integer")
        if not mechanism.inputs or len(mechanism.inputs) > 64 or len(set(mechanism.inputs)) != len(mechanism.inputs):
            errors.append("inputs must contain 1-64 unique names")
        if any(not isinstance(n, str) or not _IDENTIFIER.fullmatch(n) for n in mechanism.inputs):
            errors.append("input names must be lowercase identifiers")
        if not mechanism.outputs or len(mechanism.outputs) > 32:
            errors.append("outputs must contain 1-32 entries")
        if any(not isinstance(n, str) or not _IDENTIFIER.fullmatch(n) for n in mechanism.outputs):
            errors.append("output names must be lowercase identifiers")
        if not isinstance(mechanism.provenance, Mapping) or not mechanism.provenance:
            errors.append("non-empty provenance is required")
        elif len(mechanism.provenance) > 32 or any(
            not isinstance(k, str) or not k.strip() or len(k) > 100
            or not isinstance(v, str) or not v.strip() or len(v) > 1000
            for k, v in mechanism.provenance.items()
        ):
            errors.append("provenance must contain at most 32 bounded non-empty string pairs")
        for label, values in (
            ("assumptions", mechanism.assumptions),
            ("invariants", mechanism.invariants),
            ("failure_boundaries", mechanism.failure_boundaries),
        ):
            if len(values) > 64 or any(not isinstance(item, str) or not item.strip() or len(item) > 2000 for item in values):
                errors.append(f"{label} must contain at most 64 bounded non-empty strings")
        if len(mechanism.counterexamples) > 64 or any(
            not isinstance(item, Mapping) or len(item) > 32
            or any(not isinstance(k, str) or len(k) > 100 or not isinstance(v, str) or len(v) > 1000 for k, v in item.items())
            for item in mechanism.counterexamples
        ):
            errors.append("counterexamples exceed the bounded metadata schema")
        if len(mechanism.bounds) > 64:
            errors.append("at most 64 input bounds are permitted")
        input_names = set(mechanism.inputs)
        bound_names: set[str] = set()
        for bound in mechanism.bounds:
            if bound.name not in input_names or bound.name in bound_names:
                errors.append("input bounds must reference unique declared inputs")
                continue
            bound_names.add(bound.name)
            try:
                if _fraction(bound.minimum) > _fraction(bound.maximum):
                    errors.append(f"invalid bounds for {bound.name}")
            except MechanismExecutionError:
                errors.append(f"invalid rational bounds for {bound.name}")
        nodes = 0

        def visit(node: object, depth: int) -> None:
            nonlocal nodes
            if not isinstance(node, RationalExpression):
                errors.append("expression nodes must be RationalExpression values")
                return
            nodes += 1
            if nodes > self.limits.max_nodes or depth > self.limits.max_depth:
                errors.append("expression exceeds compiler resource limits")
                return
            if node.op == "const":
                if node.left is not None or node.right is not None:
                    errors.append("constant cannot have children")
                try:
                    _fraction(node.value)
                except MechanismExecutionError:
                    errors.append("constant must contain an exact rational")
                return
            if node.op == "input":
                if node.value not in input_names or node.left is not None or node.right is not None:
                    errors.append("input node must reference a declared input and have no children")
                return
            if node.op not in _ALLOWED:
                errors.append(f"unsupported operation: {node.op}")
                return
            if node.value is not None:
                errors.append("operator nodes cannot contain literal values")
            if node.op == "neg":
                if node.left is None or node.right is not None:
                    errors.append("negation requires exactly one child")
                else:
                    visit(node.left, depth + 1)
            else:
                if node.left is None or node.right is None:
                    errors.append("binary operator requires two children")
                else:
                    visit(node.left, depth + 1)
                    visit(node.right, depth + 1)

        for expr in mechanism.outputs.values():
            visit(expr, 1)
        return tuple(errors)

    def execute(self, mechanism: RationalMechanism, inputs: Mapping[str, object]) -> dict[str, str]:
        errors = self.validate(mechanism)
        if errors:
            raise MechanismExecutionError("; ".join(errors))
        if set(inputs) != set(mechanism.inputs):
            raise MechanismExecutionError("runtime inputs must exactly match the declared interface")
        values = {name: _fraction(value) for name, value in inputs.items()}
        if any(value.numerator.bit_length() > self.limits.max_abs_value_bits
               or value.denominator.bit_length() > self.limits.max_abs_value_bits
               for value in values.values()):
            raise MechanismExecutionError("runtime rational exceeds bit limit")
        for bound in mechanism.bounds:
            value = values[bound.name]
            if not _fraction(bound.minimum) <= value <= _fraction(bound.maximum):
                raise MechanismExecutionError(f"precondition failed for {bound.name}")
        budget = [0]

        def run(node: RationalExpression, depth: int) -> Fraction:
            budget[0] += 1
            if budget[0] > self.limits.max_nodes or depth > self.limits.max_depth:
                raise MechanismExecutionError("execution budget exceeded")
            if node.op == "const":
                result = _fraction(node.value)
            elif node.op == "input":
                result = values[str(node.value)]
            elif node.op == "neg":
                result = -run(node.left, depth + 1)
            else:
                left, right = run(node.left, depth + 1), run(node.right, depth + 1)
                if node.op == "add":
                    result = _bounded_add(left, right, self.limits.max_abs_value_bits)
                elif node.op == "sub":
                    result = _bounded_add(left, right, self.limits.max_abs_value_bits, subtract=True)
                elif node.op == "mul":
                    result = _bounded_multiply(left, right, self.limits.max_abs_value_bits)
                elif node.op == "div":
                    result = _bounded_divide(left, right, self.limits.max_abs_value_bits)
                else:
                    raise MechanismExecutionError("unsupported operation")
            if result.numerator.bit_length() > self.limits.max_abs_value_bits or result.denominator.bit_length() > self.limits.max_abs_value_bits:
                raise MechanismExecutionError("intermediate rational exceeds bit limit")
            return result

        return {name: fraction_text(run(expr, 1)) for name, expr in mechanism.outputs.items()}

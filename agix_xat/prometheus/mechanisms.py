"""Restricted, typed, total expression interpreter for PROMETHEUS.

Model output is data, never executable Python. The interpreter supports a small
integer expression language with explicit input bounds and finite evaluation
limits. It has no filesystem, network, reflection, imports or host-code eval.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Mapping


_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_BINARY_OPS = {"add", "sub", "mul", "mod"}


@dataclass(frozen=True)
class Expression:
    op: str
    value: int | str | None = None
    left: "Expression | None" = None
    right: "Expression | None" = None

    @classmethod
    def constant(cls, value: int) -> "Expression":
        return cls("const", value=value)

    @classmethod
    def input(cls, name: str) -> "Expression":
        return cls("input", value=name)

    @classmethod
    def binary(cls, op: str, left: "Expression", right: "Expression") -> "Expression":
        return cls(op, left=left, right=right)


@dataclass(frozen=True)
class InputBound:
    name: str
    minimum: int
    maximum: int


@dataclass(frozen=True)
class MechanismProgram:
    program_id: str
    inputs: tuple[str, ...]
    outputs: Mapping[str, Expression]
    preconditions: tuple[InputBound, ...] = ()
    version: int = 1
    input_types: Mapping[str, str] = field(default_factory=dict)
    output_types: Mapping[str, str] = field(default_factory=dict)
    context_id: str = "unspecified"


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: tuple[str, ...] = ()
    node_count: int = 0
    max_depth: int = 0


class MechanismValidationError(ValueError):
    pass


@dataclass
class ExecutionBudget:
    remaining_nodes: int

    def __post_init__(self) -> None:
        if (
            isinstance(self.remaining_nodes, bool)
            or not isinstance(self.remaining_nodes, int)
            or self.remaining_nodes < 1
        ):
            raise ValueError("execution budget must be a positive integer")


@dataclass(frozen=True)
class ExecutionLimits:
    max_nodes: int = 128
    max_depth: int = 24
    max_abs_input: int = 1_000_000
    max_abs_output: int = 10**12

    def __post_init__(self) -> None:
        if min(self.max_nodes, self.max_depth, self.max_abs_input, self.max_abs_output) < 1:
            raise ValueError("execution limits must be positive")


def _expression_dict(expression: Expression) -> dict:
    return {
        "op": expression.op,
        "value": expression.value,
        "left": _expression_dict(expression.left) if expression.left else None,
        "right": _expression_dict(expression.right) if expression.right else None,
    }


def program_payload(program: MechanismProgram) -> dict:
    return {
        "program_id": program.program_id,
        "version": program.version,
        "inputs": list(program.inputs),
        "outputs": {
            name: _expression_dict(expression)
            for name, expression in sorted(program.outputs.items())
        },
        "preconditions": [
            {"name": item.name, "minimum": item.minimum, "maximum": item.maximum}
            for item in program.preconditions
        ],
        "input_types": dict(sorted(program.input_types.items())),
        "output_types": dict(sorted(program.output_types.items())),
        "context_id": program.context_id,
    }


def program_sha256(program: MechanismProgram) -> str:
    canonical = json.dumps(
        program_payload(program), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class MechanismCompiler:
    """Validate and execute bounded integer expression programs."""

    def __init__(self, limits: ExecutionLimits | None = None) -> None:
        self.limits = limits or ExecutionLimits()

    def validate(self, program: MechanismProgram) -> ValidationResult:
        errors: list[str] = []
        if not isinstance(program.program_id, str) or not _IDENTIFIER.fullmatch(program.program_id):
            errors.append("program_id must be a valid identifier")
        if isinstance(program.version, bool) or not isinstance(program.version, int) or program.version < 1:
            errors.append("program version must be a positive integer")
        if not program.inputs or len(set(program.inputs)) != len(program.inputs):
            errors.append("input names must be non-empty and unique")
        if any(not isinstance(name, str) or not _IDENTIFIER.fullmatch(name) for name in program.inputs):
            errors.append("input names must be valid identifiers")
        if not program.outputs:
            errors.append("program must declare at least one output")
        if any(not isinstance(name, str) or not _IDENTIFIER.fullmatch(name) for name in program.outputs):
            errors.append("output names must be valid identifiers")
        if set(program.input_types) - set(program.inputs):
            errors.append("input type declarations reference unknown inputs")
        if set(program.output_types) - set(program.outputs):
            errors.append("output type declarations reference unknown outputs")
        if any(not isinstance(value, str) or not value.strip() for value in program.input_types.values()):
            errors.append("input type names must be non-empty strings")
        if any(not isinstance(value, str) or not value.strip() for value in program.output_types.values()):
            errors.append("output type names must be non-empty strings")
        if not isinstance(program.context_id, str) or not program.context_id.strip():
            errors.append("program context_id must be a non-empty string")

        input_names = set(program.inputs)
        precondition_names: set[str] = set()
        for bound in program.preconditions:
            if bound.name in precondition_names:
                errors.append(f"duplicate precondition for input {bound.name}")
            precondition_names.add(bound.name)
            if bound.name not in input_names:
                errors.append(f"precondition references unknown input {bound.name}")
            if bound.minimum > bound.maximum:
                errors.append(f"invalid input bounds for {bound.name}")

        node_count = 0
        deepest = 0

        def visit(node: Expression | None, depth: int) -> None:
            nonlocal node_count, deepest
            if not isinstance(node, Expression):
                errors.append("expression node has an invalid type")
                return
            node_count += 1
            deepest = max(deepest, depth)
            if node_count > self.limits.max_nodes:
                errors.append("expression exceeds node limit")
                return
            if depth > self.limits.max_depth:
                errors.append("expression exceeds depth limit")
                return
            if not isinstance(node.op, str):
                errors.append("expression operation must be a string")
                return
            if node.op == "const":
                if isinstance(node.value, bool) or not isinstance(node.value, int):
                    errors.append("constant must be an integer")
                if node.left is not None or node.right is not None:
                    errors.append("constant cannot have child expressions")
                return
            if node.op == "input":
                if not isinstance(node.value, str) or node.value not in input_names:
                    errors.append("input expression references an undeclared input")
                if node.left is not None or node.right is not None:
                    errors.append("input reference cannot have child expressions")
                return
            if node.op not in _BINARY_OPS:
                errors.append(f"unsupported expression operation: {node.op}")
                return
            if node.value is not None:
                errors.append("binary expression cannot contain a literal value")
            visit(node.left, depth + 1)
            visit(node.right, depth + 1)

        for expression in program.outputs.values():
            visit(expression, 1)
        return ValidationResult(
            valid=not errors,
            errors=tuple(errors),
            node_count=node_count,
            max_depth=deepest,
        )

    def execute(
        self,
        program: MechanismProgram,
        inputs: Mapping[str, int],
        *,
        budget: ExecutionBudget | None = None,
    ) -> dict[str, int]:
        validation = self.validate(program)
        if not validation.valid:
            raise MechanismValidationError("; ".join(validation.errors))
        if set(inputs) != set(program.inputs):
            raise MechanismValidationError("runtime inputs do not match the program interface")
        normalized: dict[str, int] = {}
        for name, value in inputs.items():
            if isinstance(value, bool) or not isinstance(value, int):
                raise MechanismValidationError("runtime inputs must be integers")
            if abs(value) > self.limits.max_abs_input:
                raise MechanismValidationError("runtime input exceeds numeric limit")
            normalized[name] = value

        for bound in program.preconditions:
            value = normalized[bound.name]
            if not bound.minimum <= value <= bound.maximum:
                raise MechanismValidationError(
                    f"precondition failed for input {bound.name}"
                )

        visited = 0
        shared_budget = budget or ExecutionBudget(self.limits.max_nodes)

        def evaluate(node: Expression, depth: int) -> int:
            nonlocal visited
            visited += 1
            if visited > self.limits.max_nodes or depth > self.limits.max_depth:
                raise MechanismValidationError("execution budget exceeded")
            if shared_budget.remaining_nodes <= 0:
                raise MechanismValidationError("shared execution budget exhausted")
            shared_budget.remaining_nodes -= 1
            if node.op == "const":
                return int(node.value)
            if node.op == "input":
                return normalized[str(node.value)]
            left = evaluate(node.left, depth + 1)
            right = evaluate(node.right, depth + 1)
            if node.op == "add":
                result = left + right
            elif node.op == "sub":
                result = left - right
            elif node.op == "mul":
                result = left * right
            elif node.op == "mod":
                if right == 0:
                    raise MechanismValidationError("modulo by zero")
                result = left % right
            else:
                raise MechanismValidationError("unsupported operation")
            if abs(result) > self.limits.max_abs_output:
                raise MechanismValidationError("intermediate result exceeds numeric limit")
            return result

        outputs = {
            name: evaluate(expression, 1)
            for name, expression in program.outputs.items()
        }
        if any(abs(value) > self.limits.max_abs_output for value in outputs.values()):
            raise MechanismValidationError("output exceeds numeric limit")
        return outputs

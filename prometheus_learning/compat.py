"""Fail-closed adapter from the earlier integer CSG AST to rational mechanisms.

This adapter accepts the legacy typed objects structurally, avoiding a dependency on
the old package layout. Unsupported legacy operations (notably modulo over Q) fail
explicitly rather than being silently reinterpreted.
"""
from __future__ import annotations

from typing import Mapping

from .mechanisms import RationalExpression, RationalInputBound, RationalMechanism


def import_legacy_integer_program(
    program: object,
    *,
    provenance: Mapping[str, str],
    invariants: tuple[str, ...] = (),
    failure_boundaries: tuple[str, ...] = (),
) -> RationalMechanism:
    required = ("program_id", "inputs", "outputs", "preconditions", "context_id")
    if any(not hasattr(program, name) for name in required):
        raise TypeError("legacy CSG program is missing required typed fields")

    def convert(node: object) -> RationalExpression:
        if not hasattr(node, "op"):
            raise TypeError("legacy expression must expose a typed op field")
        op = node.op
        value = getattr(node, "value", None)
        left = getattr(node, "left", None)
        right = getattr(node, "right", None)
        if op == "const":
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("legacy constants must be integers")
            return RationalExpression.constant(value)
        if op == "input":
            if not isinstance(value, str):
                raise ValueError("legacy input reference must be a string")
            return RationalExpression.input(value)
        if op in {"add", "sub", "mul"}:
            if left is None or right is None:
                raise ValueError("legacy binary operation is missing an operand")
            return RationalExpression.binary(op, convert(left), convert(right))
        raise ValueError(f"legacy operation {op!r} has no exact-rational adapter")

    outputs = getattr(program, "outputs")
    if not isinstance(outputs, Mapping):
        raise TypeError("legacy outputs must be a mapping")
    bounds = tuple(
        RationalInputBound(item.name, str(item.minimum), str(item.maximum))
        for item in getattr(program, "preconditions")
    )
    merged_provenance = dict(provenance)
    merged_provenance.setdefault("source_format", "legacy_integer_csg_v1")
    merged_provenance.setdefault("source_program_id", str(program.program_id))
    merged_provenance.setdefault("source_context_id", str(program.context_id))
    merged_provenance.setdefault("source_input_types", repr(dict(getattr(program, "input_types", {}))))
    merged_provenance.setdefault("source_output_types", repr(dict(getattr(program, "output_types", {}))))
    return RationalMechanism(
        mechanism_id=str(program.program_id),
        inputs=tuple(program.inputs),
        outputs={name: convert(expr) for name, expr in outputs.items()},
        bounds=bounds,
        assumptions=(f"Imported from legacy CSG context: {program.context_id}",),
        invariants=tuple(invariants),
        failure_boundaries=tuple(failure_boundaries),
        provenance=merged_provenance,
    )

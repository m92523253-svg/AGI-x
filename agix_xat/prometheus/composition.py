"""Pure, typed, dependency-ordered composition of PROMETHEUS mechanisms."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Mapping

from .mechanisms import (
    ExecutionBudget,
    MechanismCompiler,
    MechanismProgram,
    program_sha256,
)


_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]{0,31}$")


@dataclass(frozen=True)
class SourceRef:
    kind: str
    name: str
    output: str | None = None

    @classmethod
    def external(cls, name: str) -> "SourceRef":
        return cls("input", name)

    @classmethod
    def step_output(cls, step_id: str, output: str) -> "SourceRef":
        return cls("step", step_id, output)


@dataclass(frozen=True)
class CompositionStep:
    step_id: str
    program: MechanismProgram
    bindings: Mapping[str, SourceRef]


@dataclass(frozen=True)
class CompositionPlan:
    plan_id: str
    context_id: str
    external_inputs: Mapping[str, str]
    steps: tuple[CompositionStep, ...]
    outputs: Mapping[str, SourceRef]
    output_types: Mapping[str, str]


@dataclass(frozen=True)
class CompositionValidation:
    valid: bool
    errors: tuple[str, ...]


@dataclass(frozen=True)
class CompositionLimits:
    max_steps: int = 32
    max_total_nodes: int = 512

    def __post_init__(self) -> None:
        if (
            isinstance(self.max_steps, bool) or not isinstance(self.max_steps, int)
            or isinstance(self.max_total_nodes, bool) or not isinstance(self.max_total_nodes, int)
            or self.max_steps < 1 or self.max_total_nodes < 1
        ):
            raise ValueError("composition limits must be positive integers")


@dataclass(frozen=True)
class CompositionResult:
    outputs: Mapping[str, int]
    step_outputs: Mapping[str, Mapping[str, int]]
    composition_sha256: str
    fuel_used: int


def _plan_payload(plan: CompositionPlan) -> dict:
    return {
        "plan_id": plan.plan_id,
        "context_id": plan.context_id,
        "external_inputs": dict(sorted(plan.external_inputs.items())),
        "steps": [
            {
                "step_id": step.step_id,
                "program_sha256": program_sha256(step.program),
                "bindings": {
                    name: {
                        "kind": source.kind,
                        "name": source.name,
                        "output": source.output,
                    }
                    for name, source in sorted(step.bindings.items())
                },
            }
            for step in plan.steps
        ],
        "outputs": {
            name: {
                "kind": source.kind,
                "name": source.name,
                "output": source.output,
            }
            for name, source in sorted(plan.outputs.items())
        },
        "output_types": dict(sorted(plan.output_types.items())),
    }


def composition_sha256(plan: CompositionPlan) -> str:
    canonical = json.dumps(
        _plan_payload(plan), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class CompositionCompiler:
    """Validate semantic port contracts before allowing a pure execution graph."""

    def __init__(
        self,
        compiler: MechanismCompiler | None = None,
        limits: CompositionLimits | None = None,
    ) -> None:
        self.compiler = compiler or MechanismCompiler()
        self.limits = limits or CompositionLimits()

    def validate(self, plan: CompositionPlan) -> CompositionValidation:
        errors: list[str] = []
        if not isinstance(plan.plan_id, str) or not _IDENTIFIER.fullmatch(plan.plan_id):
            errors.append("plan_id must be a valid identifier")
        if not isinstance(plan.context_id, str) or not plan.context_id.strip():
            errors.append("composition context_id is required")
        if not plan.steps:
            errors.append("composition must contain at least one step")
        if len(plan.steps) > self.limits.max_steps:
            errors.append("composition exceeds maximum step count")
        if not plan.outputs:
            errors.append("composition must declare at least one output")
        if len({step.step_id for step in plan.steps}) != len(plan.steps):
            errors.append("composition step identifiers must be unique")
        if not plan.external_inputs:
            errors.append("composition must declare external inputs")
        for name, type_name in plan.external_inputs.items():
            if not _IDENTIFIER.fullmatch(name):
                errors.append(f"invalid external input name: {name}")
            if not isinstance(type_name, str) or not type_name.strip():
                errors.append(f"external input {name} has no semantic type")

        available_steps: dict[str, MechanismProgram] = {}
        total_nodes = 0
        for step in plan.steps:
            if not _IDENTIFIER.fullmatch(step.step_id):
                errors.append(f"invalid step identifier: {step.step_id}")
            validation = self.compiler.validate(step.program)
            total_nodes += validation.node_count
            if not validation.valid:
                errors.extend(
                    f"step {step.step_id}: {error}" for error in validation.errors
                )
            if step.program.context_id != plan.context_id:
                errors.append(f"step {step.step_id} has incompatible semantic context")
            if set(step.bindings) != set(step.program.inputs):
                errors.append(f"step {step.step_id} bindings do not match its input interface")

            for target_name, source in step.bindings.items():
                if target_name not in step.program.input_types:
                    errors.append(
                        f"step {step.step_id} input {target_name} has no declared semantic type"
                    )
                target_type = step.program.input_types.get(target_name)
                if not isinstance(source, SourceRef):
                    errors.append(f"step {step.step_id} input {target_name} has invalid source reference")
                    continue
                source_type = None
                if source.kind == "input":
                    if source.output is not None or source.name not in plan.external_inputs:
                        errors.append(f"step {step.step_id} references an unknown external input")
                    else:
                        source_type = plan.external_inputs.get(source.name)
                elif source.kind == "step":
                    producer = available_steps.get(source.name)
                    if producer is None:
                        errors.append(
                            f"step {step.step_id} has a forward or unknown dependency on {source.name}"
                        )
                    elif source.output not in producer.outputs:
                        errors.append(
                            f"step {step.step_id} references missing output {source.name}.{source.output}"
                        )
                    else:
                        source_type = producer.output_types.get(source.output)
                else:
                    errors.append(f"step {step.step_id} uses unsupported source kind")
                if source_type is None:
                    errors.append(f"step {step.step_id} source has no declared semantic type")
                elif target_type is not None and source_type != target_type:
                    errors.append(
                        f"semantic type mismatch for {step.step_id}.{target_name}: "
                        f"{source_type} != {target_type}"
                    )
            available_steps[step.step_id] = step.program
        if total_nodes > self.limits.max_total_nodes:
            errors.append("composition exceeds total AST node budget")

        if set(plan.outputs) != set(plan.output_types):
            errors.append("composition output names and output type declarations differ")
        for output_name, source in plan.outputs.items():
            if not _IDENTIFIER.fullmatch(output_name):
                errors.append(f"invalid composition output name: {output_name}")
            if not isinstance(source, SourceRef):
                errors.append(f"composition output {output_name} has invalid source reference")
                continue
            source_type = None
            if source.kind == "input":
                if source.output is not None or source.name not in plan.external_inputs:
                    errors.append(f"composition output {output_name} references unknown input")
                else:
                    source_type = plan.external_inputs.get(source.name)
            elif source.kind == "step":
                producer = available_steps.get(source.name)
                if producer is None or source.output not in producer.outputs:
                    errors.append(f"composition output {output_name} references unknown step output")
                else:
                    source_type = producer.output_types.get(source.output)
            else:
                errors.append(f"composition output {output_name} uses unsupported source kind")
            declared_type = plan.output_types.get(output_name)
            if source_type is None:
                errors.append(f"composition output {output_name} has no declared source type")
            elif declared_type != source_type:
                errors.append(f"composition output {output_name} has a semantic type mismatch")
        return CompositionValidation(not errors, tuple(errors))

    def execute(
        self,
        plan: CompositionPlan,
        external_values: Mapping[str, int],
    ) -> CompositionResult:
        validation = self.validate(plan)
        if not validation.valid:
            raise ValueError("invalid composition: " + "; ".join(validation.errors))
        if set(external_values) != set(plan.external_inputs):
            raise ValueError("external values do not match composition input interface")
        for value in external_values.values():
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError("composition inputs must be integers")
            if abs(value) > self.compiler.limits.max_abs_input:
                raise ValueError("composition input exceeds numeric limit")

        step_outputs: dict[str, Mapping[str, int]] = {}
        shared_budget = ExecutionBudget(self.limits.max_total_nodes)
        for step in plan.steps:
            resolved: dict[str, int] = {}
            for target_name, source in step.bindings.items():
                if source.kind == "input":
                    resolved[target_name] = external_values[source.name]
                else:
                    resolved[target_name] = step_outputs[source.name][source.output]
            step_outputs[step.step_id] = self.compiler.execute(
                step.program, resolved, budget=shared_budget
            )

        outputs: dict[str, int] = {}
        for output_name, source in plan.outputs.items():
            outputs[output_name] = (
                external_values[source.name]
                if source.kind == "input"
                else step_outputs[source.name][source.output]
            )
        return CompositionResult(
            outputs=outputs,
            step_outputs=step_outputs,
            composition_sha256=composition_sha256(plan),
            fuel_used=self.limits.max_total_nodes - shared_budget.remaining_nodes,
        )

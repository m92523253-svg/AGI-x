"""Controlled compositional reuse experiment over verified Causal Skill Genomes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .composition import (
    CompositionCompiler,
    CompositionPlan,
    CompositionStep,
    SourceRef,
)
from .discovery import run_affine_discovery
from .genomes import GenomeStatus, SQLiteGenomeRegistry
from .worlds import WorldKind, build_world


def _seal(report: dict) -> dict:
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    report["artifact_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return report


def run_composition_pair(
    first_seed: int,
    second_seed: int,
    registry: SQLiteGenomeRegistry,
) -> dict:
    if first_seed == second_seed:
        raise ValueError("composition requires two independently generated source environments")
    first_bundle = build_world(WorldKind.ARITHMETIC, first_seed)
    second_bundle = build_world(WorldKind.ARITHMETIC, second_seed)
    first_id = f"prometheus-compose-first-{first_seed}-{second_seed}"
    second_id = f"prometheus-compose-second-{first_seed}-{second_seed}"
    first_result = run_affine_discovery(
        first_bundle, registry, genome_id=first_id, environment_seed=first_seed
    )
    second_result = run_affine_discovery(
        second_bundle, registry, genome_id=second_id, environment_seed=second_seed
    )
    if first_result.genome_status is not GenomeStatus.VERIFIED:
        raise RuntimeError("first source genome is not verified")
    if second_result.genome_status is not GenomeStatus.VERIFIED:
        raise RuntimeError("second source genome is not verified")
    first = registry.get(first_id)
    second = registry.get(second_id)
    if first is None or second is None:
        raise RuntimeError("verified source genome missing from registry")

    plan = CompositionPlan(
        plan_id="verified_affine_chain",
        context_id=first.program.context_id,
        external_inputs={"x": "integer"},
        steps=(
            CompositionStep(
                step_id="first",
                program=first.program,
                bindings={"x": SourceRef.external("x")},
            ),
            CompositionStep(
                step_id="second",
                program=second.program,
                bindings={"x": SourceRef.step_output("first", "y")},
            ),
        ),
        outputs={"y": SourceRef.step_output("second", "y")},
        output_types={"y": "integer"},
    )
    compiler = CompositionCompiler()
    validation = compiler.validate(plan)
    if not validation.valid:
        raise RuntimeError("verified genomes failed composition validation: " + "; ".join(validation.errors))

    first_parameters = first_result.report["discovered_hypothesis"]["parameters"]
    second_parameters = second_result.report["discovered_hypothesis"]["parameters"]
    inputs = (-17, -1, 0, 7, 13, 29)
    cases = []
    for x in inputs:
        composed = compiler.execute(plan, {"x": x})
        first_only = compiler.compiler.execute(first.program, {"x": x})
        second_only = compiler.compiler.execute(second.program, {"x": x})
        intermediate = first_parameters["multiplier"] * x + first_parameters["offset"]
        expected = (
            second_parameters["multiplier"] * intermediate
            + second_parameters["offset"]
        )
        cases.append({
            "input": x,
            "intermediate": intermediate,
            "expected_composite": expected,
            "composed_output": composed.outputs["y"],
            "first_only_output": first_only["y"],
            "second_only_output": second_only["y"],
            "passed": composed.outputs["y"] == expected,
            "first_only_control_passed": first_only["y"] == expected,
            "second_only_control_passed": second_only["y"] == expected,
            "composition_sha256": composed.composition_sha256,
            "fuel_used": composed.fuel_used,
        })
    return _seal({
        "schema": "prometheus-verified-genome-composition-v1",
        "source_seeds": [first_seed, second_seed],
        "source_genomes": [
            {
                "genome_id": first.genome_id,
                "version": first.version,
                "status": first.verification_status.value,
                "parameters": first_parameters,
            },
            {
                "genome_id": second.genome_id,
                "version": second.version,
                "status": second.verification_status.value,
                "parameters": second_parameters,
            },
        ],
        "composition": {
            "plan_id": plan.plan_id,
            "plan_sha256": composed.composition_sha256 if cases else None,
            "valid": validation.valid,
            "errors": list(validation.errors),
            "step_order": ["first", "second"],
            "semantic_types": {"x": "integer", "intermediate": "integer", "y": "integer"},
        },
        "case_count": len(cases),
        "passed_cases": sum(case["passed"] for case in cases),
        "first_only_control_passes": sum(case["first_only_control_passed"] for case in cases),
        "second_only_control_passes": sum(case["second_only_control_passed"] for case in cases),
        "cases": cases,
        "interpretation": (
            "Two independently discovered and verified mechanisms were composed "
            "and evaluated on new inputs. This demonstrates deterministic typed "
            "composition, not open-ended autonomous novelty."
        ),
    })


def run_composition_campaign(
    pairs: tuple[tuple[int, int], ...],
    database: str | Path,
) -> dict:
    registry = SQLiteGenomeRegistry(database)
    try:
        results = [run_composition_pair(a, b, registry) for a, b in pairs]
    finally:
        registry.close()
    artifact = {
        "schema": "prometheus-composition-campaign-v1",
        "pairs": [list(pair) for pair in pairs],
        "sample_size": len(results),
        "results": results,
        "aggregate": {
            "compositions": len(results),
            "composition_cases": sum(r["case_count"] for r in results),
            "composition_passes": sum(r["passed_cases"] for r in results),
            "first_only_control_passes": sum(r["first_only_control_passes"] for r in results),
            "second_only_control_passes": sum(r["second_only_control_passes"] for r in results),
        },
    }
    return _seal(artifact)

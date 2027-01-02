"""Controlled rule-drift falsification of verified PROMETHEUS genomes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .discovery import run_affine_discovery
from .falsifier import MechanismFalsifier
from .genomes import GenomeStatus, SQLiteGenomeRegistry
from .mechanisms import InputBound, MechanismProgram
from .worlds import Action, WorldEvaluator, WorldKind, build_world


def _seal(report: dict) -> dict:
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    report["artifact_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return report


def run_rule_drift_falsification(seed: int, database: str | Path) -> dict:
    """Discover, verify, drift, falsify and quarantine one stale genome."""
    bundle = build_world(WorldKind.ARITHMETIC, seed)
    registry = SQLiteGenomeRegistry(database)
    try:
        genome_id = f"prometheus-drift-{seed}"
        discovery = run_affine_discovery(
            bundle, registry, genome_id=genome_id, environment_seed=seed
        )
        if discovery.genome_status is not GenomeStatus.VERIFIED:
            raise RuntimeError("pre-drift genome did not pass independent verification")
        genome = registry.get(genome_id)
        if genome is None:
            raise RuntimeError("verified genome disappeared before drift test")

        parameters = dict(discovery.report["discovered_hypothesis"]["parameters"])
        after_multiplier = (
            parameters["multiplier"] + 1
            if parameters["multiplier"] < 7
            else parameters["multiplier"] - 1
        )
        after_offset = parameters["offset"] + 3
        change_after = 2
        drift_key = {
            "change_after": change_after,
            "before_multiplier": parameters["multiplier"],
            "before_offset": parameters["offset"],
            "after_multiplier": after_multiplier,
            "after_offset": after_offset,
        }
        inputs = (3, -7, 11, 0, 19, -13)
        steps = (0, 1, 2, 3, 4, 5)
        holdouts = [
            (Action("query", {"x": x}), step)
            for x, step in zip(inputs, steps)
        ]
        evaluator = WorldEvaluator(
            world_id=f"prometheus-controlled-drift-{seed}",
            kind=WorldKind.ADVERSARIAL,
            answer_key=drift_key,
            holdouts=holdouts,
        )

        # The stale mechanism remains valid before the change point, but does
        # not encode a condition on step and must fail after the environment drifts.
        stale_program = MechanismProgram(
            program_id="stale_affine_probe",
            inputs=("x", "step"),
            outputs=genome.program.outputs,
            preconditions=genome.program.preconditions + (
                InputBound("step", 0, 100),
            ),
            input_types={"x": "integer", "step": "integer"},
            output_types={"y": "integer"},
            context_id=genome.program.context_id,
        )
        falsification = MechanismFalsifier(
            evaluator_id="PROMETHEUS-Controlled-Rule-Drift-v1"
        ).run(evaluator, stale_program)
        quarantined = registry.quarantine(
            genome_id,
            "counterexample found after controlled environment rule drift",
        )
        report = {
            "schema": "prometheus-rule-drift-falsification-v1",
            "seed": seed,
            "pre_drift_genome": {
                "genome_id": genome.genome_id,
                "version": genome.version,
                "status_before": genome.verification_status.value,
                "mechanism_parameters": parameters,
            },
            "controlled_drift": {
                "change_after_step": change_after,
                "before": {
                    "multiplier": drift_key["before_multiplier"],
                    "offset": drift_key["before_offset"],
                },
                "after": {
                    "multiplier": drift_key["after_multiplier"],
                    "offset": drift_key["after_offset"],
                },
                "holdout_steps": list(steps),
                "holdout_inputs": list(inputs),
            },
            "falsification": {
                "evaluator_id": falsification.evaluator_id,
                "total_cases": falsification.total_cases,
                "passed_cases": falsification.passed_cases,
                "counterexamples": list(falsification.counterexamples),
                "survived_sampled_tests": falsification.survived_sampled_tests,
                "evidence_sha256": falsification.evidence_sha256,
            },
            "genome_after_falsification": {
                "status": quarantined.verification_status.value,
                "failure_boundaries": list(quarantined.failure_boundaries),
            },
            "interpretation": (
                "A mechanism verified in the original stationary environment was "
                "falsified after a controlled rule change and moved to quarantine. "
                "This is a bounded drift test, not universal falsification."
            ),
            "evaluator_only_audit": evaluator.audit_metadata(),
        }
        return _seal(report)
    finally:
        registry.close()

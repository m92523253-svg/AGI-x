"""Independent held-out falsification wrapper for compiled mechanisms.

This module reports counterexamples from sealed predictive/interventional
holdouts. It deliberately does not claim individual counterfactual
identification.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping

from .mechanisms import MechanismProgram, program_sha256
from .worlds import EvaluationReport, WorldEvaluator


@dataclass(frozen=True)
class FalsificationReport:
    evaluator_id: str
    world_id: str
    mechanism_sha256: str
    total_cases: int
    passed_cases: int
    counterexamples: tuple[Mapping[str, object], ...]
    survived_sampled_tests: bool
    evidence_sha256: str


class MechanismFalsifier:
    """Run an evaluator-owned holdout suite and extract reproducible witnesses."""

    def __init__(self, evaluator_id: str = "PROMETHEUS-Holdout-Falsifier-v1") -> None:
        if not evaluator_id.strip():
            raise ValueError("evaluator_id is required")
        self.evaluator_id = evaluator_id

    def run(
        self,
        evaluator: WorldEvaluator,
        program: MechanismProgram,
    ) -> FalsificationReport:
        result: EvaluationReport = evaluator.evaluate_program(program)
        counterexamples = tuple(
            {
                "case_index": item.case_index,
                "operation": item.operation,
                "inputs": dict(item.inputs),
                "expected": dict(item.expected),
                "predicted": dict(item.predicted),
            }
            for item in result.results
            if not item.passed
        )
        evidence = {
            "evaluator_id": self.evaluator_id,
            "world_id": result.world_id,
            "mechanism_sha256": program_sha256(program),
            "total_cases": result.case_count,
            "passed_cases": result.case_count - result.mismatch_count,
            "counterexamples": list(counterexamples),
            "survived_sampled_tests": result.passed,
        }
        canonical = json.dumps(
            evidence, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        return FalsificationReport(
            evaluator_id=self.evaluator_id,
            world_id=result.world_id,
            mechanism_sha256=program_sha256(program),
            total_cases=result.case_count,
            passed_cases=result.case_count - result.mismatch_count,
            counterexamples=counterexamples,
            survived_sampled_tests=result.passed,
            evidence_sha256=hashlib.sha256(canonical).hexdigest(),
        )

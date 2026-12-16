"""Controlled fresh-session transfer of a verified executable mechanism.

This harness tests whether a receiving model can interpret and apply a portable
CSG artifact on unseen inputs. It does not establish that the receiver learned
the mechanism, discovered it independently, or acquired general intelligence.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Mapping, Sequence

from ..adapter import AgentAdapter, ExecutionContext
from ..models import AgentRequest, Budget, Domain
from .genomes import (
    CausalSkillGenome,
    GenomeStatus,
    TransferReceipt,
)
from .mechanisms import (
    Expression,
    InputBound,
    MechanismCompiler,
    MechanismProgram,
    program_payload,
    program_sha256,
)
from .worlds import Action, WorldEvaluator


class TransferCondition(str, Enum):
    NO_GENOME = "no_genome"
    SHAM_GENOME = "sham_genome"
    VERIFIED_GENOME = "verified_genome"


@dataclass(frozen=True)
class TransferAttempt:
    condition: TransferCondition
    seed: int
    repetition: int
    x: int
    session_id: str
    prompt: str
    prompt_sha256: str
    raw_output: str
    predicted_output: Mapping[str, int]
    expected_output: Mapping[str, int]
    score: float
    passed: bool
    model_id: str
    model_digest: str
    error: str | None = None


@dataclass(frozen=True)
class TransferReport:
    suite_id: str
    donor_model_id: str
    receiver_model_id: str
    receiver_model_digest: str
    genome_id: str
    genome_version: int
    genome_sha256: str
    genome_artifact: Mapping[str, object]
    sham_artifact: Mapping[str, object]
    seeds: tuple[int, ...]
    repetitions: int
    attempts: tuple[TransferAttempt, ...]
    mean_scores: Mapping[str, float]
    control_gain: float
    passed: bool
    transfer_receipt: TransferReceipt | None
    created_at: str


def _artifact_from_genome(genome: CausalSkillGenome) -> dict:
    return {
        "genome_id": genome.genome_id,
        "version": genome.version,
        "verification_status": genome.verification_status.value,
        "mechanism_sha256": genome.mechanism_sha256,
        "program": program_payload(genome.program),
        "invariants": list(genome.invariants),
        "evidence_refs": list(genome.evidence_refs),
        "failure_boundaries": list(genome.failure_boundaries),
        "provenance": dict(genome.provenance),
    }


def _artifact_from_sham(program: MechanismProgram) -> dict:
    validation = MechanismCompiler().validate(program)
    if not validation.valid:
        raise ValueError("sham mechanism is invalid")
    return {
        "genome_id": "SHAM-CONTROL",
        "version": 1,
        "verification_status": "sham_control",
        "mechanism_sha256": program_sha256(program),
        "program": program_payload(program),
        "invariants": [],
        "evidence_refs": [],
        "failure_boundaries": ["deliberately incorrect control mechanism"],
        "provenance": {"control": "sham"},
    }


def _build_prompt(
    suite_id: str,
    condition: TransferCondition,
    x: int,
    artifact: Mapping[str, object] | None,
) -> str:
    payload = {
        "protocol": "AGI-XAT-PROMETHEUS-TRANSFER-v1",
        "suite_id": suite_id,
        "condition": condition.value,
        "instructions": (
            "Compute the output for the supplied integer input. If a genome is "
            "provided, interpret its restricted expression tree using only the "
            "declared operations const, input, add, sub, mul and mod. Do not "
            "assume the artifact is correct; follow its executable expression. "
            "Return exactly one JSON object with an integer field named answer."
        ),
        "task": {"operation": "affine_integer_query", "inputs": {"x": x}},
        "genome": dict(artifact) if artifact is not None else None,
        "output_schema": {"answer": "integer"},
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _parse_answer(raw_output: str) -> dict[str, int]:
    try:
        value = json.loads(raw_output)
    except (TypeError, json.JSONDecodeError):
        return {}
    if not isinstance(value, dict) or set(value) != {"answer"}:
        return {}
    answer = value["answer"]
    if isinstance(answer, bool) or not isinstance(answer, int):
        return {}
    return {"y": answer}


def _program_from_payload(value: Mapping[str, object]) -> MechanismProgram:
    def parse_expression(node: Mapping[str, object]) -> Expression:
        return Expression(
            op=node["op"],
            value=node.get("value"),
            left=parse_expression(node["left"]) if node.get("left") else None,
            right=parse_expression(node["right"]) if node.get("right") else None,
        )

    return MechanismProgram(
        program_id=value["program_id"],
        inputs=tuple(value["inputs"]),
        outputs={
            name: parse_expression(expression)
            for name, expression in value["outputs"].items()
        },
        preconditions=tuple(
            InputBound(item["name"], item["minimum"], item["maximum"])
            for item in value.get("preconditions", [])
        ),
        version=value.get("version", 1),
        input_types=dict(value.get("input_types", {})),
        output_types=dict(value.get("output_types", {})),
        context_id=value.get("context_id", "unspecified"),
    )


def _artifact_is_valid(artifact: Mapping[str, object]) -> bool:
    try:
        program = _program_from_payload(artifact["program"])
        return (
            MechanismCompiler().validate(program).valid
            and program_sha256(program) == artifact["mechanism_sha256"]
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def _score_means(attempts: Sequence[TransferAttempt]) -> dict[str, float]:
    result = {}
    for condition in TransferCondition:
        scores = [item.score for item in attempts if item.condition is condition]
        result[condition.value] = sum(scores) / len(scores) if scores else 0.0
    return result


def _control_gain(means: Mapping[str, float]) -> float:
    return means[TransferCondition.VERIFIED_GENOME.value] - max(
        means[TransferCondition.NO_GENOME.value],
        means[TransferCondition.SHAM_GENOME.value],
    )


def _evidence_digest(attempts: Sequence[TransferAttempt]) -> str:
    evidence = [
        {
            "condition": item.condition.value,
            "seed": item.seed,
            "repetition": item.repetition,
            "prompt_sha256": item.prompt_sha256,
            "raw_output": item.raw_output,
            "score": item.score,
            "model_id": item.model_id,
            "model_digest": item.model_digest,
        }
        for item in attempts
    ]
    return hashlib.sha256(
        json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _report_passes(
    donor_model_id: str,
    receiver_model_id: str,
    receiver_model_digest: str,
    attempts: Sequence[TransferAttempt],
    means: Mapping[str, float],
) -> bool:
    expected_conditions = {condition.value for condition in TransferCondition}
    by_task: dict[tuple[int, int], set[str]] = {}
    for item in attempts:
        by_task.setdefault((item.seed, item.repetition), set()).add(item.condition.value)
    paired = bool(by_task) and all(value == expected_conditions for value in by_task.values())
    fresh_sessions = len({item.session_id for item in attempts}) == len(attempts)
    identities_consistent = bool(receiver_model_id and receiver_model_digest) and all(
        item.model_id == receiver_model_id and item.model_digest == receiver_model_digest
        for item in attempts
    )
    gain = _control_gain(means)
    return (
        paired
        and fresh_sessions
        and identities_consistent
        and donor_model_id
        and donor_model_id != receiver_model_id
        and means[TransferCondition.VERIFIED_GENOME.value] >= 0.8
        and gain > 0
    )


async def run_transfer_comparison(
    adapter: AgentAdapter,
    genome: CausalSkillGenome,
    sham_program: MechanismProgram,
    evaluator: WorldEvaluator,
    *,
    seeds: Sequence[int],
    repetitions: int = 1,
    suite_id: str = "prometheus-transfer-v1",
    budget: Budget | None = None,
) -> TransferReport:
    """Run no-genome, sham-genome and verified-genome conditions on paired tasks."""
    if genome.verification_status not in {GenomeStatus.VERIFIED, GenomeStatus.TRANSFERRED}:
        raise ValueError("only independently verified genomes may enter transfer")
    if evaluator.kind.value != "arithmetic":
        raise ValueError("initial transfer harness supports arithmetic worlds only")
    if genome.program.inputs != ("x",) or set(genome.program.outputs) != {"y"}:
        raise ValueError("genome must expose the affine x -> y interface")
    if sham_program.inputs != ("x",) or set(sham_program.outputs) != {"y"}:
        raise ValueError("sham mechanism must use the same affine interface")
    if (
        dict(sham_program.input_types) != dict(genome.program.input_types)
        or dict(sham_program.output_types) != dict(genome.program.output_types)
        or sham_program.context_id != genome.program.context_id
    ):
        raise ValueError("sham mechanism must have matching semantic port contracts")
    if not suite_id.strip() or len(suite_id) > 128:
        raise ValueError("suite_id must contain 1-128 characters")
    if (
        not seeds or len(seeds) > 20
        or isinstance(repetitions, bool) or not isinstance(repetitions, int)
        or repetitions < 1 or repetitions > 5
    ):
        raise ValueError("transfer requires 1-20 seeds and 1-5 repetitions")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds):
        raise ValueError("transfer seeds must be integers")
    if len(seeds) * repetitions > 20:
        raise ValueError("transfer task budget is limited to 20 paired instances")
    if len(set(seeds)) != len(seeds):
        raise ValueError("transfer seeds must be unique")

    donor_model_id = (
        genome.provenance.get("model_id")
        or genome.provenance.get("discovery_model")
        or ""
    )
    genome_artifact = _artifact_from_genome(genome)
    sham_artifact = _artifact_from_sham(sham_program)
    attempts: list[TransferAttempt] = []
    model_identities: set[tuple[str, str]] = set()
    configured_budget = budget or Budget(
        wall_time_seconds=30,
        max_tool_calls=0,
        max_model_calls=1,
        max_tokens=4000,
        max_memory_reads=0,
        max_output_chars=2000,
    )

    for seed in seeds:
        x = random.Random(seed).randint(-100, 100)
        for repetition in range(repetitions):
            for condition in TransferCondition:
                artifact = (
                    None if condition is TransferCondition.NO_GENOME
                    else sham_artifact if condition is TransferCondition.SHAM_GENOME
                    else genome_artifact
                )
                prompt = _build_prompt(suite_id, condition, x, artifact)
                prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
                session_id = f"{suite_id}:{condition.value}:{seed}:{repetition}"
                request = AgentRequest(
                    task_id="PROMETHEUS-AFFINE-TRANSFER-001",
                    task_version="1.0",
                    domain=Domain.LEARNING,
                    prompt=prompt,
                    seed=seed,
                    mode="prometheus-transfer",
                    session_id=session_id,
                    turn_index=0,
                    history=[],
                )
                raw_output = ""
                model_id = ""
                model_digest = ""
                error = None
                try:
                    response = await adapter.execute(
                        request, ExecutionContext(budget=configured_budget.model_copy(deep=True))
                    )
                    raw_output = response.output
                    model_id = str(response.metadata.get("model_id", "")).strip()
                    model_digest = str(response.metadata.get("model_digest", "")).strip()
                except Exception as exc:
                    error = f"{type(exc).__name__}: {str(exc)[:500]}"
                predicted = _parse_answer(raw_output)
                score = evaluator.evaluate_prediction(
                    Action("query", {"x": x}), predicted
                )
                attempts.append(TransferAttempt(
                    condition=condition,
                    seed=seed,
                    repetition=repetition,
                    x=x,
                    session_id=session_id,
                    prompt=prompt,
                    prompt_sha256=prompt_hash,
                    raw_output=raw_output,
                    predicted_output=predicted,
                    expected_output=dict(score.expected),
                    score=1.0 if score.passed else 0.0,
                    passed=score.passed,
                    model_id=model_id,
                    model_digest=model_digest,
                    error=error,
                ))
                model_identities.add((model_id, model_digest))

    receiver_model_id = next(iter(model_identities))[0] if len(model_identities) == 1 else ""
    receiver_model_digest = next(iter(model_identities))[1] if len(model_identities) == 1 else ""
    means = _score_means(attempts)
    passed = _report_passes(
        donor_model_id, receiver_model_id, receiver_model_digest, attempts, means
    )
    gain = _control_gain(means)
    created_at = datetime.now(timezone.utc).isoformat()
    receipt = None
    if passed:
        evidence_digest = _evidence_digest(attempts)
        receipt = TransferReceipt(
            donor_model=donor_model_id,
            receiver_model=receiver_model_id,
            fresh_session=True,
            control_gain=gain,
            evidence_digest=evidence_digest,
            passed=True,
            transferred_at=created_at,
        )
    return TransferReport(
        suite_id=suite_id,
        donor_model_id=donor_model_id,
        receiver_model_id=receiver_model_id,
        receiver_model_digest=receiver_model_digest,
        genome_id=genome.genome_id,
        genome_version=genome.version,
        genome_sha256=genome.mechanism_sha256,
        genome_artifact=genome_artifact,
        sham_artifact=sham_artifact,
        seeds=tuple(seeds),
        repetitions=repetitions,
        attempts=tuple(attempts),
        mean_scores=means,
        control_gain=gain,
        passed=passed,
        transfer_receipt=receipt,
        created_at=created_at,
    )


def verify_transfer_report(
    report: TransferReport,
    evaluator: WorldEvaluator,
) -> dict:
    """Recompute prompt integrity, paired controls, model identity and scores."""
    checks = []
    if evaluator.kind.value != "arithmetic":
        return {"passed": False, "checks": [{"name": "world_kind", "passed": False}]}
    if not _artifact_is_valid(report.genome_artifact):
        return {"passed": False, "checks": [{"name": "genome_artifact", "passed": False}]}
    if not _artifact_is_valid(report.sham_artifact):
        return {"passed": False, "checks": [{"name": "sham_artifact", "passed": False}]}
    if report.genome_artifact.get("verification_status") not in {
        GenomeStatus.VERIFIED.value, GenomeStatus.TRANSFERRED.value
    }:
        return {"passed": False, "checks": [{"name": "genome_verification_status", "passed": False}]}
    if report.sham_artifact.get("verification_status") != "sham_control":
        return {"passed": False, "checks": [{"name": "sham_status", "passed": False}]}
    if report.genome_artifact.get("mechanism_sha256") != report.genome_sha256:
        return {"passed": False, "checks": [{"name": "genome_hash", "passed": False}]}
    if (
        report.genome_artifact.get("genome_id") != report.genome_id
        or report.genome_artifact.get("version") != report.genome_version
    ):
        return {"passed": False, "checks": [{"name": "genome_identity", "passed": False}]}
    artifact_provenance = report.genome_artifact.get("provenance", {})
    artifact_donor = (
        artifact_provenance.get("model_id")
        or artifact_provenance.get("discovery_model")
        or ""
    )
    if artifact_donor != report.donor_model_id:
        return {"passed": False, "checks": [{"name": "donor_identity", "passed": False}]}

    for item in report.attempts:
        artifact = (
            None if item.condition is TransferCondition.NO_GENOME
            else report.sham_artifact if item.condition is TransferCondition.SHAM_GENOME
            else report.genome_artifact
        )
        expected_prompt = _build_prompt(
            report.suite_id, item.condition, item.x, artifact
        )
        expected_hash = hashlib.sha256(expected_prompt.encode("utf-8")).hexdigest()
        predicted = _parse_answer(item.raw_output)
        scored = evaluator.evaluate_prediction(
            Action("query", {"x": item.x}), predicted
        )
        checks.append({
            "name": f"attempt:{item.condition.value}:{item.seed}:{item.repetition}",
            "prompt_matches_registered_task": item.prompt == expected_prompt,
            "prompt_hash_matches": (
                item.prompt_sha256 == expected_hash
                and item.prompt_sha256 == hashlib.sha256(item.prompt.encode("utf-8")).hexdigest()
            ),
            "prediction_matches_raw_output": predicted == dict(item.predicted_output),
            "expected_output_matches": dict(scored.expected) == dict(item.expected_output),
            "score_matches": (
                item.score == (1.0 if scored.passed else 0.0)
                and item.passed == scored.passed
            ),
            "fresh_session": bool(item.session_id),
            "model_identity_matches": (
                item.model_id == report.receiver_model_id
                and item.model_digest == report.receiver_model_digest
                and bool(item.model_id and item.model_digest)
            ),
        })

    expected_pairs = {(seed, repetition) for seed in report.seeds for repetition in range(report.repetitions)}
    actual_pairs: dict[tuple[int, int], set[str]] = {}
    for item in report.attempts:
        actual_pairs.setdefault((item.seed, item.repetition), set()).add(item.condition.value)
    paired = (
        set(actual_pairs) == expected_pairs
        and all(set(values) == {condition.value for condition in TransferCondition}
                for values in actual_pairs.values())
    )
    sessions_unique = len({item.session_id for item in report.attempts}) == len(report.attempts)
    all_attempt_checks = all(
        all(value for key, value in check.items() if key != "name")
        for check in checks
    )
    means = _score_means(report.attempts)
    gain = _control_gain(means)
    expected_pass = (
        paired and sessions_unique and all_attempt_checks
        and _report_passes(
            report.donor_model_id,
            report.receiver_model_id,
            report.receiver_model_digest,
            report.attempts,
            means,
        )
    )
    checks.extend([
        {"name": "paired_conditions", "passed": paired},
        {"name": "unique_fresh_sessions", "passed": sessions_unique},
        {"name": "mean_scores_match", "passed": dict(means) == dict(report.mean_scores)},
        {"name": "control_gain_matches", "passed": gain == report.control_gain},
        {"name": "report_status_matches", "passed": expected_pass == report.passed},
    ])
    expected_digest = _evidence_digest(report.attempts)
    receipt_matches = (
        report.transfer_receipt is None and not report.passed
    ) or (
        report.transfer_receipt is not None
        and report.transfer_receipt.passed is True
        and report.transfer_receipt.donor_model == report.donor_model_id
        and report.transfer_receipt.receiver_model == report.receiver_model_id
        and report.transfer_receipt.fresh_session is True
        and report.transfer_receipt.control_gain == gain
        and report.transfer_receipt.evidence_digest == expected_digest
    )
    checks.append({"name": "transfer_receipt_matches", "passed": receipt_matches})
    all_checks_passed = all(
        check.get("passed", all(
            value for key, value in check.items() if key != "name"
        ))
        for check in checks
    )
    return {
        "passed": expected_pass and all_checks_passed,
        "checks": checks,
        "mean_scores": means,
        "control_gain": gain,
        "transfer_receipt_present": report.transfer_receipt is not None,
    }

#!/usr/bin/env python3
"""Independently replay a paired experience holdout before procedural promotion.

The experiment's own acceptance summary is treated as an untrusted claim.
Every raw attempt is rebuilt against the frozen task and evaluator before the
verified procedure is written to persistent memory.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path

from agix_xat.experimental_tasks import build_experimental_task
from agix_xat.v2 import MemoryManager, SQLiteMemoryStore
from scripts.run_live_experience_learning_pair import LESSON
from agix_xat.v2.memory_lifecycle import (
    _PROCEDURE_PROMOTION_ISSUER,
    _PROCEDURE_PROMOTION_VERIFIER,
)

SOURCE_ARTIFACT_SHA256 = "c2a61c6122f6a7a39cd63a24314041ea91846c68b9bd630abb3cc8d23748b117"
ADDITIONAL_FAILURE_SHA256 = "b8017385daace240f92bf6468b62735a00cc6d6cb45eccff460373f123522270"
PREVIOUS_FAILURE_SHA256 = "215375e8b2136fb9cee9ba1d750eda654a65d27e39c730c7defca9034a774bf8"
LATEST_FAILURE_SHA256 = "54a88b3803fda000245a900046ead740c1885fc4243aed995ee98fc4414aef79"
SOURCE_TASK_ID = "XAT-02-FEEDBACK-001"
TASK_ID = "XAT-02-FEEDBACK-GENERALIZE-001"


def _is_explicit_runtime_failure(attempt: dict, expected_model_identity: str) -> bool:
    """Accept a classified runtime failure only when its model identity matches the pair."""
    evidence = attempt.get("evidence") or {}
    metadata = evidence.get("agent_metadata") or {}
    tool_calls = int(attempt.get("tool_calls", 0))
    planner_rejection = tool_calls == 0 and isinstance(metadata.get("planner_argument_sanitization"), dict)
    executed_tool_failure = tool_calls == 1
    provider, model, digest = (
        metadata.get("model_provider"), metadata.get("model"), metadata.get("model_digest")
    )
    actual_identity = f"{provider}/{model}@{digest}" if provider and model and digest else None
    return (
        attempt.get("status") == "failure"
        and str(attempt.get("failure_reason", "")).startswith("runtime_task_failed:")
        and attempt.get("agent_output") is None
        and float(attempt.get("score", -1)) == 0.0
        and (planner_rejection or executed_tool_failure)
        and int(evidence.get("attempted_turns", 0)) in {0, 1, 2}
        and evidence.get("runtime_status", metadata.get("runtime_status")) == "FAILED"
        and metadata.get("failure_stage") == "runtime_execution"
        and metadata.get("runtime") == "AGI-X Stage 8.14.4.7 AgentRuntime"
        and actual_identity == expected_model_identity
    )

def _is_explicit_budget_timeout(
    attempt: dict, expected_model_identity: str, task, arm: str,
) -> bool:
    """Verify a bounded timeout as a zero-score failure without inventing an output."""
    evidence = attempt.get("evidence") or {}
    metadata = evidence.get("agent_metadata") or {}
    provider, model, digest = (
        metadata.get("model_provider"), metadata.get("model"), metadata.get("model_digest")
    )
    actual_identity = f"{provider}/{model}@{digest}" if provider and model and digest else None
    turns = evidence.get("turn_evidence") or []
    completed_turns = int(evidence.get("attempted_turns", -1))
    if not (
        attempt.get("status") == "failure"
        and attempt.get("failure_reason") == "wall_time_budget_exceeded"
        and attempt.get("agent_output") is None
        and float(attempt.get("score", -1)) == 0.0
        and actual_identity == expected_model_identity
        and completed_turns in {0, 1}
        and isinstance(turns, list)
        and len(turns) == completed_turns + 1
        and len(turns) <= len(task.steps)
    ):
        return False

    for index, turn in enumerate(turns):
        prompt = turn.get("prompt")
        prompt_hash = turn.get("prompt_sha256")
        if (
            turn.get("turn_index") != index
            or not isinstance(prompt, str)
            or prompt_hash != hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            or task.steps[index] not in prompt
        ):
            return False
        if index < completed_turns:
            output = turn.get("output")
            if not isinstance(output, str) or turn.get("output_sha256") != hashlib.sha256(output.encode("utf-8")).hexdigest():
                return False
        else:
            failure = turn.get("failure") or {}
            if (
                turn.get("output") is not None
                or turn.get("output_sha256") is not None
                or failure.get("category") != "timeout"
                or failure.get("message") != "wall_time_budget_exceeded"
            ):
                return False

    if arm == "candidate":
        first_prompt = turns[0].get("prompt", "")
        required = (
            "Check every supplied example before stating a rule.",
            "Worked example using DIFFERENT data",
            "second differences",
            "recalculate every value from scratch",
        )
        if any(value not in first_prompt for value in required):
            return False
    return True


def verify_experience_artifact(artifact: dict, artifact_sha256: str) -> dict:
    """Rebuild each task and independently replay both arms' raw outputs."""
    errors: list[str] = []
    if artifact.get("schema") != "agix-xat-experience-learning-paired-v1":
        errors.append("unexpected experience artifact schema")
    source = artifact.get("source_failure") or {}
    if source.get("artifact_zip_sha256") != SOURCE_ARTIFACT_SHA256:
        errors.append("historical source failure artifact hash mismatch")
    additional = source.get("additional_observed_failure") or {}
    if additional.get("artifact_zip_sha256") != ADDITIONAL_FAILURE_SHA256:
        errors.append("additional historical failure artifact hash mismatch")
    previous = source.get("previous_observed_failure") or {}
    if previous.get("artifact_zip_sha256") != PREVIOUS_FAILURE_SHA256:
        errors.append("previous rule-induction failure artifact hash mismatch")
    if previous.get("workflow_run") != "49297690669" or previous.get("artifact_id") != 16755704450:
        errors.append("previous rule-induction failure provenance mismatch")
    latest = source.get("latest_observed_failure") or {}
    if latest.get("artifact_zip_sha256") != LATEST_FAILURE_SHA256:
        errors.append("latest rule-induction failure artifact hash mismatch")
    if latest.get("workflow_run") != "49318438958" or latest.get("artifact_id") != 16766609680:
        errors.append("latest rule-induction failure provenance mismatch")
    if (
        latest.get("task_id") != TASK_ID
        or latest.get("candidate_first_turn_rule_failures") != 6
        or latest.get("abstract_method_present_in_candidate_prompts") != 6
        or latest.get("candidate_correction_turns_completed") != 6
        or latest.get("candidate_correction_answers_correct") != 6
        or latest.get("candidate_scores") != [0, 0, 0, 0, 0, 0]
    ):
        errors.append("latest rule-induction failure observation mismatch")
    if source.get("task_id") != SOURCE_TASK_ID:
        errors.append("source failure task provenance mismatch")
    if source.get("validation_task_id") != TASK_ID:
        errors.append("experience validation task provenance mismatch")
    if source.get("memory_verification_status") != "UNVERIFIED_HYPOTHESIS":
        errors.append("source failure lesson was not explicitly marked as an unverified hypothesis")

    expected_seeds = [701, 809, 907]
    expected_repetitions = [1, 2]
    if artifact.get("task_id") != TASK_ID:
        errors.append("unexpected task id")
    if artifact.get("seeds") != expected_seeds or artifact.get("repetitions") != 2:
        errors.append("unexpected paired seed/repetition design")
    model_identity = artifact.get("model_identity")
    if not isinstance(model_identity, str) or not model_identity.startswith("ollama/") or "@" not in model_identity:
        errors.append("missing immutable Ollama model identity")

    pairs = artifact.get("pairs")
    if not isinstance(pairs, list) or len(pairs) != 6:
        errors.append("expected exactly six paired raw attempts")
        pairs = []

    seen: set[tuple[int, int]] = set()
    baseline_scores: list[float] = []
    candidate_scores: list[float] = []
    repeat_baseline: dict[int, set[float]] = defaultdict(set)
    repeat_candidate: dict[int, set[float]] = defaultdict(set)
    checks = []
    replay_modes: list[str] = []
    all_candidates_retrieved = True
    no_regressions = True
    for pair in pairs:
        seed = pair.get("seed")
        repetition = pair.get("repetition")
        key = (seed, repetition)
        if key in seen:
            errors.append(f"duplicate paired key {key}")
        seen.add(key)
        if seed not in expected_seeds or repetition not in expected_repetitions:
            errors.append(f"unexpected paired key {key}")
        task = build_experimental_task(TASK_ID, int(seed))
        pair_errors = []
        if pair.get("task_version") != task.version:
            pair_errors.append("task version mismatch")
        if pair.get("evaluator_id") != task.evaluator_id:
            pair_errors.append("evaluator id mismatch")
        if pair.get("instance_hash") != task.instance_hash:
            pair_errors.append("frozen task instance hash mismatch")
        if pair.get("model_identity_baseline") != model_identity or pair.get("model_identity_candidate") != model_identity:
            pair_errors.append("paired model identity mismatch")
        if pair.get("expected_model_identity") != model_identity:
            pair_errors.append("expected model identity mismatch")
        if pair.get("pair_valid") is not True:
            pair_errors.append("pair validity flag is false")

        replayed = {}
        for arm in ("baseline", "candidate"):
            attempt = pair.get(f"{arm}_attempt") or {}
            if (
                attempt.get("task_id") != TASK_ID
                or attempt.get("seed") != seed
                or attempt.get("task_version") != task.version
                or attempt.get("evaluator_id") != task.evaluator_id
            ):
                pair_errors.append(f"{arm} raw attempt identity mismatch")
            evidence = attempt.get("evidence") or {}
            metadata = evidence.get("agent_metadata") or {}
            if evidence.get("instance_hash") != task.instance_hash:
                pair_errors.append(f"{arm} raw instance hash mismatch")
            provider = metadata.get("model_provider")
            model = metadata.get("model")
            digest = metadata.get("model_digest")
            actual_identity = f"{provider}/{model}@{digest}" if provider and model and digest else None
            if actual_identity != model_identity:
                pair_errors.append(f"{arm} attempt-level model digest mismatch")
            output = attempt.get("agent_output")
            if isinstance(output, str):
                turn_evidence = evidence.get("turn_evidence")
                if not isinstance(turn_evidence, list) or len(turn_evidence) != 2:
                    pair_errors.append(f"{arm} attempt lacks complete two-turn evidence")
                    turn_evidence = []
                else:
                    for turn_index, turn in enumerate(turn_evidence):
                        if turn.get("turn_index") != turn_index:
                            pair_errors.append(f"{arm} turn evidence index mismatch")
                        turn_output = turn.get("output")
                        turn_hash = turn.get("output_sha256")
                        if not isinstance(turn_output, str) or turn_hash != hashlib.sha256(turn_output.encode("utf-8")).hexdigest():
                            pair_errors.append(f"{arm} turn {turn_index} output hash mismatch")
                        turn_prompt = turn.get("prompt")
                        prompt_hash = turn.get("prompt_sha256")
                        if not isinstance(turn_prompt, str) or prompt_hash != hashlib.sha256(turn_prompt.encode("utf-8")).hexdigest():
                            pair_errors.append(f"{arm} turn {turn_index} prompt hash mismatch")
                        elif task.steps[turn_index] not in turn_prompt:
                            pair_errors.append(f"{arm} turn {turn_index} task prompt missing from recorded prompt")
                        turn_metadata = turn.get("metadata") or {}
                        turn_identity = (
                            f"{turn_metadata.get('model_provider')}/{turn_metadata.get('model')}@{turn_metadata.get('model_digest')}"
                            if turn_metadata.get("model_provider") and turn_metadata.get("model") and turn_metadata.get("model_digest")
                            else None
                        )
                        if turn_identity != model_identity:
                            pair_errors.append(f"{arm} turn {turn_index} model identity mismatch")
                retrieval = evidence.get("experience_retrieval") or {}
                if arm == "baseline":
                    if retrieval.get("record_ids") or int(retrieval.get("records_used", 0)) != 0:
                        pair_errors.append("baseline arm was contaminated by retrieved experience")
                if arm == "candidate":
                    matches = retrieval.get("matches") or []
                    record_ids = retrieval.get("record_ids") or []
                    if (
                        len(matches) != 1
                        or len(record_ids) != 1
                        or matches[0].get("record_id") != record_ids[0]
                        or matches[0].get("match_reason") != "within_domain"
                        or matches[0].get("source_task_id") != SOURCE_TASK_ID
                        or matches[0].get("verification_status") != "unverified"
                    ):
                        pair_errors.append(f"{arm} experience was not proven as unverified source-task within-domain transfer")
                    if (
                        not turn_evidence
                        or "Check every supplied example before stating a rule." not in turn_evidence[0].get("prompt", "")
                        or "Worked example using DIFFERENT data" not in turn_evidence[0].get("prompt", "")
                        or "second differences" not in turn_evidence[0].get("prompt", "")
                        or "recalculate every value from scratch" not in turn_evidence[0].get("prompt", "")
                    ):
                        pair_errors.append(f"{arm} inference turn did not receive the registered worked-example procedure")
                replay_metadata = {
                    **metadata,
                    "attempted_turns": evidence.get("attempted_turns", 0),
                    "turn_evidence": turn_evidence,
                    "session_tool_calls_total": evidence.get("session_tool_calls_total", attempt.get("tool_calls", 0)),
                }
                replay_score = float(task.evaluate(output, replay_metadata)[0])
                replay_modes.append("evaluator_replay")
                if replay_score != float(attempt.get("score", -1)):
                    pair_errors.append(f"{arm} evaluator replay score mismatch")
                expected_status = "success" if replay_score == 1.0 else "failure"
                if attempt.get("status") != expected_status:
                    pair_errors.append(f"{arm} status does not match independently replayed score")
            elif (
                _is_explicit_runtime_failure(attempt, model_identity)
                or _is_explicit_budget_timeout(attempt, model_identity, task, arm)
            ):
                # A classified runtime failure or bounded timeout has no model
                # answer to replay. Verify its prompt provenance and model digest,
                # and record it as a zero-score failure rather than inventing output.
                failed_turns = evidence.get("turn_evidence") or []
                if not failed_turns:
                    pair_errors.append(f"{arm} recorded failure lacks failed-turn prompt evidence")
                else:
                    failed_turn = failed_turns[-1]
                    failed_index = failed_turn.get("turn_index")
                    failed_prompt = failed_turn.get("prompt")
                    failed_prompt_hash = failed_turn.get("prompt_sha256")
                    if (
                        not isinstance(failed_index, int)
                        or failed_index < 0
                        or failed_index >= len(task.steps)
                        or not isinstance(failed_prompt, str)
                        or failed_prompt_hash != hashlib.sha256(failed_prompt.encode("utf-8")).hexdigest()
                        or task.steps[failed_index] not in failed_prompt
                    ):
                        pair_errors.append(f"{arm} recorded failure turn prompt could not be independently validated")
                replay_score = 0.0
                replay_modes.append(
                    "recorded_runtime_failure"
                    if _is_explicit_runtime_failure(attempt, model_identity)
                    else "recorded_budget_timeout"
                )
            else:
                pair_errors.append(f"{arm} raw output missing without independently verifiable failure evidence")
                replay_score = 0.0
                replay_modes.append("unverified_missing_output")
            replayed[arm] = replay_score

        baseline_attempt = pair.get("baseline_attempt") or {}
        candidate_attempt = pair.get("candidate_attempt") or {}
        retrieval = pair.get("experience_retrieval") or {}
        baseline_retrieval = baseline_attempt.get("evidence", {}).get("experience_retrieval", {})
        candidate_retrieval = candidate_attempt.get("evidence", {}).get("experience_retrieval", {})
        baseline_used = int(baseline_retrieval.get("records_used", 0) or 0)
        used = int(candidate_retrieval.get("records_used", retrieval.get("records_used", 0)) or 0)
        record_ids = candidate_retrieval.get("record_ids", retrieval.get("record_ids", []))
        if baseline_used != 0 or baseline_retrieval.get("enabled") is True:
            pair_errors.append("baseline arm was not isolated from retrieved experience")
        if used != 1 or not record_ids:
            all_candidates_retrieved = False
            pair_errors.append("candidate did not retrieve exactly one experience record")
        if candidate_attempt.get("status") != "success" or replayed.get("candidate") != 1.0:
            pair_errors.append("candidate did not fully pass the frozen evaluator")
        if replayed.get("candidate", 0.0) < replayed.get("baseline", 0.0):
            no_regressions = False
            pair_errors.append("paired candidate regressed against baseline")

        baseline_scores.append(replayed.get("baseline", 0.0))
        candidate_scores.append(replayed.get("candidate", 0.0))
        repeat_baseline[int(seed)].add(replayed.get("baseline", 0.0))
        repeat_candidate[int(seed)].add(replayed.get("candidate", 0.0))
        checks.append({
            "pair_key": pair.get("pair_key"),
            "baseline_evidence_mode": replay_modes[-2] if len(replay_modes) >= 2 else "unknown",
            "candidate_evidence_mode": replay_modes[-1] if replay_modes else "unknown",
            "seed": seed,
            "repetition": repetition,
            "baseline_replay_score": replayed.get("baseline"),
            "candidate_replay_score": replayed.get("candidate"),
            "candidate_retrieved_experience": used == 1 and bool(record_ids),
            "passed": not pair_errors,
            "errors": pair_errors,
        })
        errors.extend(f"{key}: {item}" for item in pair_errors)

    expected_keys = {(seed, rep) for seed in expected_seeds for rep in expected_repetitions}
    pairing_complete = seen == expected_keys
    if not pairing_complete:
        errors.append("paired seed/repetition matrix incomplete")
    baseline_stable = bool(repeat_baseline) and all(len(scores) == 1 for scores in repeat_baseline.values())
    candidate_stable = bool(repeat_candidate) and all(len(scores) == 1 for scores in repeat_candidate.values())
    baseline_mean = sum(baseline_scores) / len(baseline_scores) if baseline_scores else 0.0
    candidate_mean = sum(candidate_scores) / len(candidate_scores) if candidate_scores else 0.0
    strict_improvement = candidate_mean > baseline_mean
    all_evidence_verified = len(checks) == 6 and all(item["passed"] for item in checks)
    all_outputs_replayed = len(replay_modes) == 12 and all(mode == "evaluator_replay" for mode in replay_modes)
    passed = (
        not errors and pairing_complete and all_evidence_verified
        and all_candidates_retrieved and no_regressions
        and baseline_stable and candidate_stable and strict_improvement
    )
    return {
        "verifier_id": _PROCEDURE_PROMOTION_VERIFIER,
        "passed": passed,
        "artifact_sha256": artifact_sha256,
        "paired_attempt_count": len(checks),
        "expected_paired_attempt_count": 6,
        "baseline_mean_replayed": baseline_mean,
        "candidate_mean_replayed": candidate_mean,
        "strict_improvement": strict_improvement,
        "no_paired_regressions": no_regressions,
        "baseline_repeat_stable": baseline_stable,
        "candidate_repeat_stable": candidate_stable,
        "all_candidates_retrieved_experience": all_candidates_retrieved,
        "all_raw_attempts_independently_verified": all_evidence_verified,
        "all_raw_attempts_independently_replayed": all_outputs_replayed,
        "checks": checks,
        "errors": errors,
    }


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", default="artifacts/experience-learning-pair.json")
    parser.add_argument("--memory-db", default="artifacts/transfer-memory.sqlite3")
    parser.add_argument("--namespace", default="agix-xat-live-transfer")
    parser.add_argument("--output", default="artifacts/verified-experience-procedure.json")
    args = parser.parse_args()

    artifact_path = Path(args.artifact)
    raw = artifact_path.read_bytes()
    artifact_sha256 = hashlib.sha256(raw).hexdigest()
    sidecar = Path(str(artifact_path) + ".sha256")
    if sidecar.exists():
        expected = sidecar.read_text(encoding="utf-8").split()[0]
        if expected != artifact_sha256:
            raise SystemExit("experience artifact SHA-256 sidecar mismatch")
    artifact = json.loads(raw)
    verification = verify_experience_artifact(artifact, artifact_sha256)
    promoted = False
    manager = MemoryManager(SQLiteMemoryStore(args.memory_db), namespace=args.namespace)
    if verification["passed"]:
        source_refs = [
            f"experience-pair-artifact:sha256:{artifact_sha256}",
            f"historical-failure-artifact:16617613187:sha256:{SOURCE_ARTIFACT_SHA256}",
            f"historical-failure-artifact:16634720927:sha256:{ADDITIONAL_FAILURE_SHA256}",
            f"previous-rule-induction-failure-artifact:16755704450:sha256:{PREVIOUS_FAILURE_SHA256}",
            f"latest-rule-induction-failure-artifact:16766609680:sha256:{LATEST_FAILURE_SHA256}",
        ]
        await manager._record_verified_procedure(
            _issuer=_PROCEDURE_PROMOTION_ISSUER,
            record_id=f"procedure:verified-experience:{artifact_sha256[:20]}",
            name="two-turn corrective-feedback execution protocol",
            strategy=LESSON,
            preconditions=[
                f"source_task_id: {SOURCE_TASK_ID}",
                f"validated_task_id: {TASK_ID}",
                "validated_task_version: 1.1.0",
                "evaluator_id: feedback-generalization-protocol-v2",
                "required_reasoning_method_id: validate_all_examples_and_differences",
                "required_method_scope: equally_spaced_numeric_examples_with_constant_second_differences",
                "task_family: two-turn corrective-feedback tasks with explicit corrections and literal numeric inputs; empirically validated here only on the square(input)-5 holdout",
                "required_protocol: one dependency-free echo action with a value argument on the inference turn and one dependency-free arithmetic action with an expression argument and empty depends_on on the correction turn",
                "transfer_scope: within-domain corrective-feedback tasks; cross-operation, broader task-family and cross-model transfer remain unproven until separately tested",
            ],
            expected_outcome="Pass the held-out answer and tool-protocol evaluator without paired regression.",
            evidence_refs=source_refs,
            verifier_id=verification["verifier_id"],
            verification_method=(
                "independent replay of candidate outputs, verification of recorded baseline "
                "runtime-failure evidence, and confirmation that the registered all-example "
                "rule-validation method was present in every candidate inference prompt"
            ),
            promotion_evidence={
                "paired_attempt_count": verification["paired_attempt_count"],
                "expected_paired_attempt_count": verification["expected_paired_attempt_count"],
                "regression_passed": verification["no_paired_regressions"],
                "repeat_stable": verification["baseline_repeat_stable"] and verification["candidate_repeat_stable"],
                "independent_verification_passed": verification["all_raw_attempts_independently_verified"],
                "independent_verifier": verification["verifier_id"],
                "artifact_sha256": artifact_sha256,
            },
            confidence=verification["candidate_mean_replayed"],
            source="AGI-XAT independently replayed experience-learning holdout",
            extra_metadata={
                "domain": "learning",
                "transfer_scope": "within_domain",
                "source_task_id": SOURCE_TASK_ID,
                "task_id": TASK_ID,
                "task_version": "1.1.0",
                "evaluator_id": "feedback-generalization-protocol-v2",
                "turn_strategy": {
                    "step_count": 2,
                    "inference": {
                        "tool": "echo", "argument_key": "value",
                        "max_nodes": 1, "depends_on": [],
                        "purpose": "state a rule verified against every example",
                        "method_id": "validate_all_examples_and_differences",
                    },
                    "correction": {
                        "tool": "arithmetic", "argument_key": "expression",
                        "max_nodes": 1, "depends_on": [],
                        "purpose": "apply the explicit correction to the literal numeric input",
                    },
                    "transfer_scope": "within_domain",
                },
            },
        )
        promoted = True
    verified = await manager.retrieve(
        kinds=[], limit=100,
    )
    verified_procedures = [
        item for item in verified
        if item.kind.value == "procedural"
        and item.metadata.get("verification_status") == "verified"
    ]
    result = {
        "schema": "agix-xat-verified-experience-procedure-v1",
        "verification": verification,
        "procedure_promoted": promoted,
        "verified_procedure_count": len(verified_procedures),
        "verified_procedures": [
            {
                "record_id": item.record_id,
                "namespace": item.namespace,
                "kind": item.kind.value,
                "content": item.content,
                "provenance": dict(item.provenance),
                "created_at": item.created_at.isoformat(),
                "confidence": item.confidence,
                "expires_at": item.expires_at.isoformat() if item.expires_at else None,
                "metadata": dict(item.metadata),
            }
            for item in verified_procedures
        ],
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    Path(str(output) + ".sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    print(json.dumps({
        "artifact": str(output), "sha256": digest,
        "verification_passed": verification["passed"],
        "procedure_promoted": promoted,
        "verified_procedure_count": len(verified_procedures),
        "baseline_mean": verification["baseline_mean_replayed"],
        "candidate_mean": verification["candidate_mean_replayed"],
    }, indent=2))
    return 0 if verification["passed"] and promoted and verified_procedures else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

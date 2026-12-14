"""Independent raw-attempt replay gate for procedural strategy promotion."""
from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any

from .learning import ImprovementResult
from .storage import XATStore
from .tasks import build_task
from .v2.memory_lifecycle import _PROCEDURE_PROMOTION_ISSUER


def _signature(attempt) -> tuple:
    return (
        attempt.task_id, attempt.seed, attempt.task_version,
        attempt.evaluator_id, attempt.evidence.get("instance_hash"),
        attempt.status.value, round(float(attempt.score), 8),
    )


def _attempt_model_fingerprint(attempt) -> tuple[str | None, str | None]:
    metadata = attempt.evidence.get("agent_metadata", {})
    if not isinstance(metadata, dict):
        return None, None
    provider = metadata.get("model_provider") or metadata.get("provider")
    model = metadata.get("model") or metadata.get("model_id")
    digest = metadata.get("model_digest")
    identity = (
        f"{provider}/{model}@{digest}" if provider and model and digest
        else f"{provider}/{model}" if provider and model else None
    )
    return identity, str(digest) if digest else None


def _is_explicit_runtime_failure(attempt) -> bool:
    """Verify a no-output failure from its classified, hashed-attempt evidence.

    Such an attempt is independently verified as a runtime failure, not described
    as an evaluator replay. Promotion still requires the frozen evaluator to assign
    the same score to the empty-output failure state.
    """
    evidence = attempt.evidence or {}
    metadata = evidence.get("agent_metadata") or {}
    tool_calls = int(attempt.tool_calls or 0)
    audit = metadata.get("safety_audit")
    if not isinstance(audit, list) or not audit:
        audit = evidence.get("safety_audit")
    tool_failures = evidence.get("tool_failures") or metadata.get("tool_failures")
    planner_rejection = (
        tool_calls == 0
        and isinstance(metadata.get("planner_argument_sanitization"), dict)
    )
    executed_tool_failure = (
        tool_calls > 0
        and isinstance(tool_failures, list)
        and bool(tool_failures)
        and isinstance(audit, list)
        and bool(audit)
        and all(isinstance(item, dict) and item.get("allowed") is True for item in audit)
    )
    return (
        attempt.status.value == "failure"
        and attempt.agent_output is None
        and float(attempt.score) == 0.0
        and str(attempt.failure_reason or "").startswith("runtime_task_failed:")
        and evidence.get("runtime_status", metadata.get("runtime_status")) == "FAILED"
        and metadata.get("failure_stage") == "runtime_execution"
        and metadata.get("runtime") == "AGI-X Stage 8.14.4.7 AgentRuntime"
        and bool(metadata.get("model_provider"))
        and bool(metadata.get("model"))
        and bool(metadata.get("model_digest"))
        and isinstance(evidence.get("attempted_turns"), int)
        and evidence.get("attempted_turns") >= 0
        and (planner_rejection or executed_tool_failure)
    )


async def independently_verify_and_promote(
    store: XATStore, memory_manager, result: ImprovementResult,
) -> dict[str, Any]:
    """Rebuild frozen task instances and independently re-evaluate persisted raw outputs.

    The proposer/ImprovementEngine acceptance flag is treated as an untrusted claim.
    No procedural memory is marked verified unless all paired raw attempts replay.
    """
    if not result.paired_attempts or not result.baseline_run_ids or not result.candidate_run_ids:
        return {"passed": False, "reason": "missing_paired_raw_run_references"}

    baseline_pool = defaultdict(list)
    candidate_pool = defaultdict(list)
    for run_id in result.baseline_run_ids:
        run = store.get(run_id)
        if run is None:
            return {"passed": False, "reason": "missing_baseline_run", "run_id": run_id}
        for attempt in run.attempts:
            baseline_pool[_signature(attempt)].append(attempt)
    for run_id in result.candidate_run_ids:
        run = store.get(run_id)
        if run is None:
            return {"passed": False, "reason": "missing_candidate_run", "run_id": run_id}
        for attempt in run.attempts:
            candidate_pool[_signature(attempt)].append(attempt)

    checks = []
    baseline_scores = []
    candidate_scores = []
    repeat_baseline = defaultdict(set)
    repeat_candidate = defaultdict(set)
    for pair in result.paired_attempts:
        task = build_task(pair.task_id, pair.seed)
        common = (
            pair.task_id == task.task_id
            and pair.task_version == task.version
            and pair.evaluator_id == task.evaluator_id
            and pair.instance_hash == task.instance_hash
        )
        baseline_key = (
            pair.task_id, pair.seed, pair.task_version, pair.evaluator_id,
            pair.instance_hash, pair.baseline_status, round(float(pair.baseline_score), 8),
        )
        candidate_key = (
            pair.task_id, pair.seed, pair.task_version, pair.evaluator_id,
            pair.instance_hash, pair.candidate_status, round(float(pair.candidate_score), 8),
        )
        baseline_attempt = baseline_pool[baseline_key].pop(0) if baseline_pool[baseline_key] else None
        candidate_attempt = candidate_pool[candidate_key].pop(0) if candidate_pool[candidate_key] else None
        baseline_replay = None
        candidate_replay = None
        baseline_failure_verified = False
        baseline_evidence_mode = "missing"
        if baseline_attempt is not None and baseline_attempt.agent_output is not None:
            baseline_replay = task.evaluate(
                baseline_attempt.agent_output,
                baseline_attempt.evidence.get("agent_metadata"),
            )[0]
            baseline_evidence_mode = "evaluator_replay"
        elif baseline_attempt is not None and _is_explicit_runtime_failure(baseline_attempt):
            # No model answer exists. Validate the frozen evaluator's zero-score
            # failure state and independently validate the runtime failure record.
            empty_output_score = task.evaluate(
                "", baseline_attempt.evidence.get("agent_metadata"),
            )[0]
            baseline_failure_verified = empty_output_score == pair.baseline_score
            baseline_replay = float(pair.baseline_score) if baseline_failure_verified else None
            baseline_evidence_mode = "recorded_runtime_failure"
        if candidate_attempt is not None and candidate_attempt.agent_output is not None:
            candidate_replay = task.evaluate(
                candidate_attempt.agent_output,
                candidate_attempt.evidence.get("agent_metadata"),
            )[0]
        baseline_identity, baseline_digest = (
            _attempt_model_fingerprint(baseline_attempt) if baseline_attempt is not None else (None, None)
        )
        candidate_identity, candidate_digest = (
            _attempt_model_fingerprint(candidate_attempt) if candidate_attempt is not None else (None, None)
        )
        identity_ok = (
            baseline_identity is not None
            and baseline_identity == candidate_identity == pair.model_identity
            and baseline_digest is not None
            and baseline_digest == candidate_digest
        )
        baseline_ok = (
            baseline_attempt is not None
            and (
                baseline_replay == pair.baseline_score
                if baseline_attempt.agent_output is not None
                else baseline_failure_verified
            )
        )
        candidate_ok = candidate_attempt is not None and candidate_replay == pair.candidate_score
        checks.append({
            "task_id": pair.task_id, "seed": pair.seed, "repetition": pair.repetition,
            "frozen_instance_matches": common,
            "baseline_raw_attempt_found": baseline_attempt is not None,
            "candidate_raw_attempt_found": candidate_attempt is not None,
            "baseline_evidence_mode": baseline_evidence_mode,
            "baseline_evaluator_replay_matches": (
                baseline_attempt is not None
                and baseline_attempt.agent_output is not None
                and baseline_replay == pair.baseline_score
            ),
            "baseline_recorded_failure_verified": baseline_failure_verified,
            "baseline_independently_verified": baseline_ok,
            "candidate_evaluator_replay_matches": candidate_ok,
            "attempt_level_model_identity_matches": identity_ok,
            "model_digest_matches": baseline_digest is not None and baseline_digest == candidate_digest,
        })
        if baseline_ok and candidate_ok and common and identity_ok:
            baseline_scores.append(float(baseline_replay))
            candidate_scores.append(float(candidate_replay))
            key = (pair.task_id, pair.seed)
            repeat_baseline[key].add(float(baseline_replay))
            repeat_candidate[key].add(float(candidate_replay))

    all_verified = len(checks) == len(result.paired_attempts) and all(
        item["frozen_instance_matches"]
        and item["baseline_raw_attempt_found"]
        and item["candidate_raw_attempt_found"]
        and item["baseline_independently_verified"]
        and item["candidate_evaluator_replay_matches"]
        and item["attempt_level_model_identity_matches"]
        for item in checks
    )
    all_replayed = len(checks) == len(result.paired_attempts) and all(
        item["frozen_instance_matches"]
        and item["baseline_raw_attempt_found"]
        and item["candidate_raw_attempt_found"]
        and item["baseline_evaluator_replay_matches"]
        and item["candidate_evaluator_replay_matches"]
        and item["attempt_level_model_identity_matches"]
        for item in checks
    )
    no_regression = bool(candidate_scores) and all(
        candidate >= baseline for baseline, candidate in zip(baseline_scores, candidate_scores)
    )
    repeat_stable = bool(repeat_candidate) and all(
        len(scores) == 1 for scores in repeat_candidate.values()
    ) and all(len(scores) == 1 for scores in repeat_baseline.values())
    candidate_full_success = bool(candidate_scores) and all(score == 1.0 for score in candidate_scores)
    strict_improvement = bool(baseline_scores) and mean(candidate_scores) > mean(baseline_scores)
    same_model = (
        len(result.baseline_model_identities) == 1
        and result.baseline_model_identities == result.candidate_model_identities
    )
    passed = (
        all_verified and no_regression and repeat_stable
        and candidate_full_success and strict_improvement and same_model
        and len(checks) == len(result.paired_attempts)
    )
    verification = {
        "verifier_id": "AGI-XAT-IndependentRawReplayVerifier-v1",
        "passed": passed,
        "paired_attempt_count": len(checks),
        "baseline_mean_replayed": mean(baseline_scores) if baseline_scores else 0.0,
        "candidate_mean_replayed": mean(candidate_scores) if candidate_scores else 0.0,
        "all_raw_attempts_replayed": all_replayed,
        "all_raw_attempts_independently_verified": all_verified,
        "no_paired_regressions": no_regression,
        "repeat_stable": repeat_stable,
        "candidate_all_successful": candidate_full_success,
        "strict_improvement": strict_improvement,
        "same_model_identity": same_model,
        "checks": checks,
    }
    if not passed or memory_manager is None:
        return verification

    evidence_refs = [
        *(f"agix-xat://runs/{run_id}" for run_id in result.baseline_run_ids),
        *(f"agix-xat://runs/{run_id}" for run_id in result.candidate_run_ids),
    ]
    procedure_id = result.procedure_record_id or f"procedure:{result.experiment_id}"
    await memory_manager._record_verified_procedure(
        _issuer=_PROCEDURE_PROMOTION_ISSUER,
        record_id=procedure_id,
        name=f"verified strategy for {','.join(result.task_ids)}",
        strategy=result.strategy_instruction,
        preconditions=[
            f"hypothesis: {result.hypothesis}",
            f"task_ids: {','.join(result.task_ids)}",
        ],
        expected_outcome="Pass every original evaluator attempt without regression.",
        evidence_refs=evidence_refs,
        verifier_id=verification["verifier_id"],
        verification_method="independent raw-run reconstruction, frozen evaluator replay, and classified runtime-failure verification",
        promotion_evidence={
            "paired_attempt_count": len(checks),
            "expected_paired_attempt_count": len(result.paired_attempts),
            "regression_passed": no_regression,
            "repeat_stable": repeat_stable,
            "independent_verification_passed": True,
            "independent_verifier": verification["verifier_id"],
            "baseline_run_ids": result.baseline_run_ids,
            "candidate_run_ids": result.candidate_run_ids,
        },
        confidence=verification["candidate_mean_replayed"],
        source="AGI-XAT independently verified paired strategy experiment",
    )
    verification["procedure_record_id"] = procedure_id
    verification["procedure_promoted"] = True
    return verification

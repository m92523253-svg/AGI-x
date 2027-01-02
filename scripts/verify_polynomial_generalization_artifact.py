#!/usr/bin/env python3
"""Independently replay and validate a randomized polynomial benchmark artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_ARTIFACT_BYTES = 5 * 1024 * 1024
MAX_SEEDS = 8
MAX_ATTEMPTS = 32


def _strict_score(value: object) -> float | None:
    """Accept only finite JSON numbers in the benchmark score range."""
    if type(value) is int:
        return float(value) if 0 <= value <= 1 else None
    if type(value) is float and math.isfinite(value) and 0.0 <= value <= 1.0:
        return value
    return None
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agix_xat.polynomial_replay_oracle import (
    EVALUATOR_ID, TASK_ID, TASK_VERSION, evaluate_candidate, reconstruct_case,
)


def verify_artifact_payload(
    payload: dict,
    *,
    expected_model_identity: dict | None = None,
    expected_source_commit: str | None = None,
    expected_artifact_sha256: str | None = None,
) -> dict:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return {
            "schema": "agix-xat-polynomial-generalization-independent-replay-v1",
            "passed": False,
            "errors": ["artifact root must be a JSON object"],
            "expected_attempts": 0,
            "observed_attempts": 0,
            "replayed_attempts": 0,
            "replayed_mean_score": None,
            "replayed_strict_successes": 0,
            "repeat_stability": None,
        }
    if expected_artifact_sha256 is not None:
        if re.fullmatch(r"[0-9a-f]{64}", expected_artifact_sha256) is None:
            errors.append("external expected artifact SHA-256 is malformed")
        else:
            try:
                canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
                actual_artifact_sha256 = hashlib.sha256(canonical).hexdigest()
            except (TypeError, ValueError, RecursionError):
                actual_artifact_sha256 = None
            if actual_artifact_sha256 != expected_artifact_sha256:
                errors.append("canonical artifact SHA-256 differs from external expected digest")

    if payload.get("schema") != "agix-xat-polynomial-generalization-live-v1":
        errors.append("unexpected artifact schema")
    if payload.get("task_id") != TASK_ID or payload.get("task_version") != TASK_VERSION:
        errors.append("artifact task identity mismatch")
    if payload.get("evaluator_id") != EVALUATOR_ID:
        errors.append("artifact evaluator identity mismatch")

    seeds = payload.get("seeds")
    repetitions = payload.get("repetitions")
    attempts = payload.get("attempts")
    if (
        not isinstance(seeds, list)
        or not seeds
        or len(seeds) > MAX_SEEDS
        or any(type(seed) is not int for seed in seeds)
        or len(set(seeds)) != len(seeds)
    ):
        errors.append("invalid or duplicate seed list")
        seeds = []
    if type(repetitions) is not int or not 1 <= repetitions <= 4:
        errors.append("invalid repetition count")
        repetitions = 0
    if not isinstance(attempts, list):
        errors.append("attempts must be a list")
        attempts = []
    observed_attempt_count = len(attempts)
    if observed_attempt_count > MAX_ATTEMPTS:
        errors.append(f"attempt count exceeds the {MAX_ATTEMPTS}-attempt replay limit")
        attempts = attempts[:MAX_ATTEMPTS]

    expected_keys = {
        (repetition, seed)
        for repetition in range(1, repetitions + 1)
        for seed in seeds
    }
    observed_keys: list[tuple[int, int]] = []
    replay_scores: list[float] = []
    replay_scores_by_key: dict[tuple[int, int], float] = {}
    replay_successes = 0
    artifact_identity = payload.get("model_identity") or {}
    if not isinstance(artifact_identity, dict):
        errors.append("artifact model_identity must be an object")
        artifact_identity = {}

    # Bind provenance to values supplied independently by the CI execution
    # environment. Internal agreement between duplicated JSON fields alone
    # cannot detect coordinated edits to every copy of a model identity.
    source_commit = payload.get("source_commit")
    if not isinstance(source_commit, str) or re.fullmatch(r"[0-9a-f]{40}", source_commit) is None:
        errors.append("artifact source_commit must be a full lowercase Git commit SHA")
    elif expected_source_commit is not None and source_commit != expected_source_commit:
        errors.append("artifact source_commit differs from the executing CI commit")

    if expected_model_identity is not None:
        for field in ("provider", "model", "digest"):
            expected_value = expected_model_identity.get(field)
            if not isinstance(expected_value, str) or not expected_value:
                errors.append(f"external expected model {field} is missing")
            elif artifact_identity.get(field) != expected_value:
                errors.append(f"artifact model {field} differs from external runtime identity")

    for index, entry in enumerate(attempts):
        prefix = f"attempt[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        repetition = entry.get("repetition")
        seed = entry.get("seed")
        if type(repetition) is not int or type(seed) is not int:
            errors.append(f"{prefix}: repetition and seed must be integers")
            continue
        key = (repetition, seed)
        observed_keys.append(key)
        if key not in expected_keys:
            errors.append(f"{prefix}: unexpected repetition/seed key")

        try:
            task = reconstruct_case(seed)
        except (TypeError, ValueError, KeyError) as exc:
            errors.append(f"{prefix}: cannot reconstruct task: {type(exc).__name__}")
            continue

        attempt = entry.get("attempt")
        if not isinstance(attempt, dict):
            errors.append(f"{prefix}: raw attempt must be an object")
            continue
        if entry.get("task_id") != TASK_ID or attempt.get("task_id") != TASK_ID:
            errors.append(f"{prefix}: task ID mismatch")
        if entry.get("task_version") != TASK_VERSION or attempt.get("task_version") != TASK_VERSION:
            errors.append(f"{prefix}: task version mismatch")
        if entry.get("evaluator_id") != EVALUATOR_ID or attempt.get("evaluator_id") != EVALUATOR_ID:
            errors.append(f"{prefix}: evaluator ID mismatch")
        if type(attempt.get("seed")) is not int or attempt.get("seed") != seed or attempt.get("seed") != task.seed:
            errors.append(f"{prefix}: seed mismatch")
        if entry.get("instance_hash") != task.instance_hash:
            errors.append(f"{prefix}: entry task-instance hash mismatch")

        evidence = attempt.get("evidence")
        if not isinstance(evidence, dict):
            errors.append(f"{prefix}: attempt evidence must be an object")
            evidence = {}
        if evidence.get("instance_hash") != task.instance_hash:
            errors.append(f"{prefix}: attempt task-instance hash mismatch")

        turn_evidence = evidence.get("turn_evidence")
        if not isinstance(turn_evidence, list) or len(turn_evidence) != 1:
            errors.append(f"{prefix}: expected exactly one recorded prompt/output turn")
            turn = {}
        elif not isinstance(turn_evidence[0], dict):
            errors.append(f"{prefix}: recorded turn evidence must be an object")
            turn = {}
        else:
            turn = turn_evidence[0]
        if turn.get("prompt") != task.prompt:
            errors.append(f"{prefix}: recorded model prompt differs from reconstructed task")
        if turn.get("prompt_sha256") != hashlib.sha256(task.prompt.encode()).hexdigest():
            errors.append(f"{prefix}: prompt checksum mismatch")

        status = attempt.get("status")
        if not isinstance(status, str) or status not in {"success", "partial", "failure", "invalid"}:
            errors.append(f"{prefix}: attempt status is missing or invalid")
        is_output_size_failure = (
            status == "invalid"
            and attempt.get("failure_reason") == "output_size_budget_exceeded"
            and isinstance(turn.get("output"), str)
        )
        is_runtime_failure = (
            isinstance(status, str) and status in {"failure", "invalid"}
            and (
                evidence.get("runtime_status") == "FAILED"
                or isinstance(turn, dict) and isinstance(turn.get("failure"), dict)
            )
        )
        if is_output_size_failure:
            oversized_output = turn["output"]
            if attempt.get("agent_output") is not None:
                errors.append(f"{prefix}: output-size rejection must not claim an accepted model output")
            if len(oversized_output) <= 4096:
                errors.append(f"{prefix}: output-size rejection did not exceed the 4096-character limit")
            if turn.get("output_sha256") != hashlib.sha256(oversized_output.encode()).hexdigest():
                errors.append(f"{prefix}: rejected oversized output checksum mismatch")
            stored_score = _strict_score(attempt.get("score"))
            if stored_score != 0.0:
                errors.append(f"{prefix}: output-size rejection must have a numeric zero score")
            replay_score = 0.0
            replay_evidence = {"passed": False}
        elif is_runtime_failure:
            # A runtime failure has no model answer to evaluate. Replay the failure
            # envelope and its zero score instead of demanding evaluator evidence
            # that could not have been produced.
            failure = turn.get("failure")
            failure_evidence = turn.get("failure_evidence")
            runtime_error = evidence.get("runtime_error")
            if attempt.get("agent_output") is not None or turn.get("output") is not None:
                errors.append(f"{prefix}: failed runtime attempt must not claim a model output")
            if turn.get("output_sha256") is not None:
                errors.append(f"{prefix}: failed runtime attempt must not claim an output checksum")
            category = failure.get("category") if isinstance(failure, dict) else None
            failure_message = failure.get("message") if isinstance(failure, dict) else None
            if not isinstance(category, str) or not category.strip():
                errors.append(f"{prefix}: runtime failure category is missing or invalid")
            if not isinstance(failure_message, str) or not failure_message:
                errors.append(f"{prefix}: runtime failure message is missing")
            else:
                recorded_reason = runtime_error or attempt.get("failure_reason")
                if category == "timeout":
                    if recorded_reason != failure_message:
                        errors.append(f"{prefix}: timeout reason differs from attempt evidence")
                elif category == "runtime_task_failed":
                    if recorded_reason != failure_message:
                        errors.append(f"{prefix}: runtime failure message differs from attempt evidence")
                    if evidence.get("runtime_status") != "FAILED":
                        errors.append(f"{prefix}: failed attempt runtime status is not FAILED")
                    if not isinstance(failure_evidence, dict) or failure_evidence.get("runtime_status") != "FAILED":
                        errors.append(f"{prefix}: nested runtime failure evidence is missing or invalid")
                else:
                    expected_reason = category + ":" + failure_message[:300]
                    if recorded_reason != expected_reason:
                        errors.append(f"{prefix}: failure category/message differs from attempt failure reason")
            stored_score = _strict_score(attempt.get("score"))
            if stored_score != 0.0:
                errors.append(f"{prefix}: failed runtime attempt must have a numeric zero score")
            replay_score = 0.0
            replay_evidence = {"passed": False}
        else:
            raw_output = attempt.get("agent_output")
            if not isinstance(raw_output, str):
                errors.append(f"{prefix}: raw model output is missing")
                raw_output = ""
            if len(raw_output) > 4096:
                errors.append(f"{prefix}: raw model output exceeds the 4096-character replay limit")
                raw_output = ""
            if turn.get("output") != raw_output:
                errors.append(f"{prefix}: raw output differs from recorded turn output")
            if turn.get("output_sha256") != hashlib.sha256(raw_output.encode()).hexdigest():
                errors.append(f"{prefix}: output checksum mismatch")
            replay_score, replay_evidence = evaluate_candidate(task, raw_output)
            stored_score = _strict_score(attempt.get("score"))
            if stored_score is None:
                errors.append(f"{prefix}: stored score must be a finite JSON number between 0 and 1")
            elif stored_score != replay_score:
                errors.append(f"{prefix}: stored score differs from independent replay")
            expected_status = (
                "success" if replay_score == 1.0
                else "partial" if replay_score > 0.0
                else "failure"
            )
            if status != expected_status:
                errors.append(f"{prefix}: attempt status differs from independent replay")
            for field, expected_value in replay_evidence.items():
                if field not in evidence:
                    errors.append(f"{prefix}: {field} is missing from evaluator evidence")
                    continue
                try:
                    actual_json = json.dumps(evidence[field], sort_keys=True, separators=(",", ":"), allow_nan=False)
                    expected_json = json.dumps(expected_value, sort_keys=True, separators=(",", ":"), allow_nan=False)
                except (TypeError, ValueError, RecursionError):
                    actual_json = None
                    expected_json = "<invalid-json-value>"
                if actual_json != expected_json:
                    errors.append(f"{prefix}: {field} differs from independent replay")

        identity = entry.get("model_identity") or {}
        agent_identity = evidence.get("agent_metadata") or {}
        if not isinstance(identity, dict):
            errors.append(f"{prefix}: attempt model_identity must be an object")
            identity = {}
        if not isinstance(agent_identity, dict):
            errors.append(f"{prefix}: agent_metadata must be an object")
            agent_identity = {}
        for field, metadata_field in (
            ("provider", "model_provider"),
            ("model", "model"),
            ("digest", "model_digest"),
        ):
            if not identity.get(field) or identity.get(field) != agent_identity.get(metadata_field):
                errors.append(f"{prefix}: attempt-level {field} identity missing or mismatched")
            if artifact_identity.get(field) != identity.get(field):
                errors.append(f"{prefix}: artifact-level {field} identity mismatch")
        if entry.get("identity_and_pairing_valid") is not True:
            errors.append(f"{prefix}: runner's identity/pairing validation was false")

        replay_scores.append(replay_score)
        replay_scores_by_key[key] = replay_score
        replay_successes += int(replay_evidence.get("passed") is True)

    if observed_attempt_count != len(expected_keys):
        errors.append("attempt count does not match the preregistered design")
    if type(payload.get("attempt_count")) is not int or payload.get("attempt_count") != observed_attempt_count:
        errors.append("artifact attempt_count does not match raw attempt list")
    if payload.get("all_attempt_identities_valid") is not True:
        errors.append("runner did not certify all attempt identities")
    if len(observed_keys) != len(set(observed_keys)) or set(observed_keys) != expected_keys:
        errors.append("repetition/seed keys are duplicated or incomplete")

    repeat_stability = None
    if repetitions == 2 and seeds and len(replay_scores_by_key) == len(expected_keys):
        repeat_stability = all(
            replay_scores_by_key[(1, seed)] == replay_scores_by_key[(2, seed)]
            for seed in seeds
        )

    replay_mean = sum(replay_scores) / len(replay_scores) if replay_scores else None
    stored_mean = _strict_score(payload.get("mean_score"))
    if replay_mean is None or stored_mean is None or abs(stored_mean - replay_mean) > 1e-12:
        errors.append("artifact mean_score differs from independent replay")
    if type(payload.get("strict_successes")) is not int or payload.get("strict_successes") != replay_successes:
        errors.append("artifact strict_successes differs from independent replay")
    if repeat_stability is None:
        if payload.get("repeat_stability") is not None:
            errors.append("artifact repeat_stability must be null when repeat stability is not measurable")
    elif (
        type(payload.get("repeat_stability")) is not bool
        or payload.get("repeat_stability") != repeat_stability
    ):
        errors.append("artifact repeat_stability differs from independent replay")

    return {
        "schema": "agix-xat-polynomial-generalization-independent-replay-v1",
        "passed": not errors,
        "errors": errors,
        "expected_attempts": len(expected_keys),
        "observed_attempts": observed_attempt_count,
        "replayed_attempts": len(replay_scores),
        "replayed_mean_score": replay_mean,
        "replayed_strict_successes": replay_successes,
        "repeat_stability": repeat_stability,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        with args.artifact.open("rb") as artifact_file:
            raw_artifact = artifact_file.read(MAX_ARTIFACT_BYTES + 1)
        if len(raw_artifact) > MAX_ARTIFACT_BYTES:
            raise ValueError(f"artifact exceeds the {MAX_ARTIFACT_BYTES}-byte input limit")
        payload = json.loads(raw_artifact.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        result = {
            "schema": "agix-xat-polynomial-generalization-independent-replay-v1",
            "passed": False,
            "errors": [f"unable to read a valid JSON artifact: {type(exc).__name__}: {str(exc)[:200]}"],
            "expected_attempts": 0,
            "observed_attempts": 0,
            "replayed_attempts": 0,
            "replayed_mean_score": None,
            "replayed_strict_successes": 0,
            "repeat_stability": None,
        }
    else:
        expected_values = {
            "provider": os.getenv("AGIX_XAT_EXPECTED_MODEL_PROVIDER"),
            "model": os.getenv("AGIX_XAT_EXPECTED_MODEL"),
            "digest": os.getenv("AGIX_XAT_MODEL_DIGEST"),
        }
        expected_identity = (
            expected_values
            if any(value is not None for value in expected_values.values())
            else None
        )
        result = verify_artifact_payload(
            payload,
            expected_model_identity=expected_identity,
            expected_source_commit=os.getenv("GITHUB_SHA") or None,
            expected_artifact_sha256=os.getenv("AGIX_XAT_EXPECTED_ARTIFACT_SHA256") or None,
        )
    serialized = json.dumps(result, sort_keys=True, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Independently replay and validate a randomized polynomial benchmark artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agix_xat.experimental_tasks import build_experimental_task
from agix_xat.generalization import EVALUATOR_ID, TASK_ID, TASK_VERSION


def verify_artifact_payload(payload: dict) -> dict:
    errors: list[str] = []
    if payload.get("schema") != "agix-xat-polynomial-generalization-live-v1":
        errors.append("unexpected artifact schema")
    if payload.get("task_id") != TASK_ID or payload.get("task_version") != TASK_VERSION:
        errors.append("artifact task identity mismatch")
    if payload.get("evaluator_id") != EVALUATOR_ID:
        errors.append("artifact evaluator identity mismatch")

    seeds = payload.get("seeds")
    repetitions = payload.get("repetitions")
    attempts = payload.get("attempts")
    if not isinstance(seeds, list) or not seeds or len(set(seeds)) != len(seeds):
        errors.append("invalid or duplicate seed list")
        seeds = []
    if not isinstance(repetitions, int) or not 1 <= repetitions <= 4:
        errors.append("invalid repetition count")
        repetitions = 0
    if not isinstance(attempts, list):
        errors.append("attempts must be a list")
        attempts = []

    expected_keys = {
        (repetition, seed)
        for repetition in range(1, repetitions + 1)
        for seed in seeds
    }
    observed_keys: list[tuple[int, int]] = []
    replay_scores: list[float] = []
    replay_successes = 0
    artifact_identity = payload.get("model_identity") or {}

    for index, entry in enumerate(attempts):
        prefix = f"attempt[{index}]"
        repetition = entry.get("repetition")
        seed = entry.get("seed")
        key = (repetition, seed)
        observed_keys.append(key)
        if key not in expected_keys:
            errors.append(f"{prefix}: unexpected repetition/seed key")

        try:
            task = build_experimental_task(TASK_ID, int(seed))
        except (TypeError, ValueError, KeyError) as exc:
            errors.append(f"{prefix}: cannot reconstruct task: {type(exc).__name__}")
            continue

        attempt = entry.get("attempt") or {}
        if entry.get("task_id") != TASK_ID or attempt.get("task_id") != TASK_ID:
            errors.append(f"{prefix}: task ID mismatch")
        if entry.get("task_version") != TASK_VERSION or attempt.get("task_version") != TASK_VERSION:
            errors.append(f"{prefix}: task version mismatch")
        if entry.get("evaluator_id") != EVALUATOR_ID or attempt.get("evaluator_id") != EVALUATOR_ID:
            errors.append(f"{prefix}: evaluator ID mismatch")
        if attempt.get("seed") != seed or attempt.get("seed") != task.seed:
            errors.append(f"{prefix}: seed mismatch")
        if entry.get("instance_hash") != task.instance_hash:
            errors.append(f"{prefix}: entry task-instance hash mismatch")

        evidence = attempt.get("evidence") or {}
        if evidence.get("instance_hash") != task.instance_hash:
            errors.append(f"{prefix}: attempt task-instance hash mismatch")

        raw_output = attempt.get("agent_output")
        turn_evidence = evidence.get("turn_evidence") or []
        if not isinstance(raw_output, str):
            errors.append(f"{prefix}: raw model output is missing")
            raw_output = ""
        if len(turn_evidence) != 1:
            errors.append(f"{prefix}: expected exactly one recorded prompt/output turn")
        else:
            turn = turn_evidence[0]
            if turn.get("prompt") != task.prompt:
                errors.append(f"{prefix}: recorded model prompt differs from reconstructed task")
            if turn.get("prompt_sha256") != hashlib.sha256(task.prompt.encode()).hexdigest():
                errors.append(f"{prefix}: prompt checksum mismatch")
            if turn.get("output") != raw_output:
                errors.append(f"{prefix}: raw output differs from recorded turn output")
            if turn.get("output_sha256") != hashlib.sha256(raw_output.encode()).hexdigest():
                errors.append(f"{prefix}: output checksum mismatch")

        replay_score, replay_evidence = task.evaluate(raw_output, {})
        try:
            stored_score = float(attempt.get("score"))
        except (TypeError, ValueError):
            stored_score = float("nan")
        if stored_score != replay_score:
            errors.append(f"{prefix}: stored score differs from independent replay")
        if evidence.get("passed") != replay_evidence.get("passed"):
            errors.append(f"{prefix}: stored pass flag differs from independent replay")
        if evidence.get("training_accuracy") != replay_evidence.get("training_accuracy"):
            errors.append(f"{prefix}: training accuracy differs from independent replay")
        if evidence.get("holdout_accuracy") != replay_evidence.get("holdout_accuracy"):
            errors.append(f"{prefix}: holdout accuracy differs from independent replay")

        identity = entry.get("model_identity") or {}
        agent_identity = evidence.get("agent_metadata") or {}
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
        replay_successes += int(replay_evidence.get("passed") is True)

    if len(attempts) != len(expected_keys):
        errors.append("attempt count does not match the preregistered design")
    if payload.get("attempt_count") != len(attempts):
        errors.append("artifact attempt_count does not match raw attempt list")
    if payload.get("all_attempt_identities_valid") is not True:
        errors.append("runner did not certify all attempt identities")
    if len(observed_keys) != len(set(observed_keys)) or set(observed_keys) != expected_keys:
        errors.append("repetition/seed keys are duplicated or incomplete")

    repeat_stability = None
    if repetitions == 2 and seeds and len(attempts) == len(expected_keys):
        indexed = {(item.get("repetition"), item.get("seed")): item for item in attempts}
        repeat_stability = all(
            float(indexed[(1, seed)]["attempt"]["score"])
            == float(indexed[(2, seed)]["attempt"]["score"])
            for seed in seeds
        )

    replay_mean = sum(replay_scores) / len(replay_scores) if replay_scores else None
    try:
        stored_mean = float(payload.get("mean_score"))
    except (TypeError, ValueError):
        stored_mean = float("nan")
    if replay_mean is None or not math.isfinite(stored_mean) or abs(stored_mean - replay_mean) > 1e-12:
        errors.append("artifact mean_score differs from independent replay")
    if payload.get("strict_successes") != replay_successes:
        errors.append("artifact strict_successes differs from independent replay")
    if repeat_stability is not None and payload.get("repeat_stability") != repeat_stability:
        errors.append("artifact repeat_stability differs from independent replay")

    return {
        "schema": "agix-xat-polynomial-generalization-independent-replay-v1",
        "passed": not errors,
        "errors": errors,
        "expected_attempts": len(expected_keys),
        "observed_attempts": len(attempts),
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
    payload = json.loads(args.artifact.read_text(encoding="utf-8"))
    result = verify_artifact_payload(payload)
    serialized = json.dumps(result, sort_keys=True, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

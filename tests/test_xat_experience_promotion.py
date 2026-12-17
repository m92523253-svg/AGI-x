from __future__ import annotations

import hashlib
import re

from agix_xat.experimental_tasks import build_experimental_task
from scripts.promote_verified_experience import (
    ADDITIONAL_FAILURE_SHA256,
    LATEST_FAILURE_SHA256,
    PREVIOUS_FAILURE_SHA256,
    SOURCE_ARTIFACT_SHA256,
    verify_experience_artifact,
)
from scripts.run_live_experience_learning_pair import LESSON


MODEL_NAME = "qwen2.5:7b"
MODEL_DIGEST = "test-digest-7b-123"
MODEL_IDENTITY = f"ollama/{MODEL_NAME}@{MODEL_DIGEST}"


def _attempt(task, output: str, *, score: float, status: str, candidate: bool):
    metadata = {
        "model_provider": "ollama",
        "model": MODEL_NAME,
        "model_digest": MODEL_DIGEST,
        "plan_node_count": 1,
        "tool_calls": 1,
        "safety_audit": [{"tool": "arithmetic", "allowed": True}],
    }
    first_output = "square the input and add three"
    first_metadata = {
        "model_provider": "ollama",
        "model": MODEL_NAME,
        "model_digest": MODEL_DIGEST,
        "plan_node_count": 1,
        "tool_calls": 1,
        "safety_audit": [{"tool": "echo", "allowed": True}],
    }
    first_prompt = task.steps[0]
    if candidate:
        first_prompt += " [OPTIONAL RETRIEVED MEMORY HINT] " + LESSON
    second_prompt = task.steps[1]
    record_id = f"episode:historical-failure:r-seed{task.seed}"
    evidence = {
        "agent_metadata": metadata,
        "instance_hash": task.instance_hash,
        "attempted_turns": 2,
        "session_tool_calls_total": 2,
        "experience_retrieval": {
            "enabled": bool(candidate),
            "records_used": 1 if candidate else 0,
            "record_ids": [record_id] if candidate else [],
            "matches": [{
                "record_id": record_id,
                "source_task_id": "XAT-02-FEEDBACK-001",
                "match_reason": "within_domain",
                "status": "failure",
                "verification_status": "unverified",
                "transfer_scope": "within_domain",
            }] if candidate else [],
        },
        "turn_evidence": [
            {
                "turn_index": 0,
                "prompt": first_prompt,
                "prompt_sha256": hashlib.sha256(first_prompt.encode("utf-8")).hexdigest(),
                "history": [],
                "output": first_output,
                "output_sha256": hashlib.sha256(first_output.encode("utf-8")).hexdigest(),
                "metadata": first_metadata,
            },
            {
                "turn_index": 1,
                "prompt": second_prompt,
                "prompt_sha256": hashlib.sha256(second_prompt.encode("utf-8")).hexdigest(),
                "history": [{"prompt": first_prompt, "output": first_output}],
                "output": output,
                "output_sha256": hashlib.sha256(output.encode("utf-8")).hexdigest(),
                "metadata": metadata,
            },
        ],
    }
    return {
        "task_id": task.task_id,
        "task_version": task.version,
        "evaluator_id": task.evaluator_id,
        "seed": task.seed,
        "status": status,
        "score": score,
        "agent_output": output,
        "evidence": evidence,
    }


def _valid_artifact():
    pairs = []
    for repetition in (1, 2):
        for seed in (701, 809, 907):
            task = build_experimental_task("XAT-02-FEEDBACK-GENERALIZE-001", seed)
            assert "feedback:" not in task.steps[1].casefold()
            assert "correct rule" not in task.steps[1].casefold()
            match = re.search(r"input (\d+)", task.steps[1])
            assert match
            correct = str(int(match.group(1)) ** 2 - 5)
            baseline_score = 1.0 if seed == 907 else 0.0
            baseline_output = correct if baseline_score else "incorrect"
            baseline = _attempt(
                task, baseline_output, score=baseline_score,
                status="success" if baseline_score else "failure", candidate=False,
            )
            candidate = _attempt(
                task, correct, score=1.0, status="success", candidate=True,
            )
            pairs.append({
                "pair_key": f"r{repetition}-seed{seed}",
                "repetition": repetition,
                "seed": seed,
                "task_version": task.version,
                "evaluator_id": task.evaluator_id,
                "instance_hash": task.instance_hash,
                "model_identity_baseline": MODEL_IDENTITY,
                "model_identity_candidate": MODEL_IDENTITY,
                "expected_model_identity": MODEL_IDENTITY,
                "pair_valid": True,
                "baseline_attempt": baseline,
                "candidate_attempt": candidate,
                "experience_retrieval": candidate["evidence"]["experience_retrieval"],
            })
    return {
        "schema": "agix-xat-experience-learning-paired-v1",
        "source_failure": {
            "artifact_zip_sha256": SOURCE_ARTIFACT_SHA256,
            "task_id": "XAT-02-FEEDBACK-001",
            "validation_task_id": "XAT-02-FEEDBACK-GENERALIZE-001",
            "memory_verification_status": "UNVERIFIED_HYPOTHESIS",
            "additional_observed_failure": {
                "artifact_zip_sha256": ADDITIONAL_FAILURE_SHA256,
            },
            "previous_observed_failure": {
                "workflow_run": "49297690669",
                "artifact_id": 16755704450,
                "artifact_zip_sha256": PREVIOUS_FAILURE_SHA256,
            },
            "latest_observed_failure": {
                "workflow_run": "49318438958",
                "artifact_id": 16766609680,
                "artifact_zip_sha256": LATEST_FAILURE_SHA256,
                "task_id": "XAT-02-FEEDBACK-GENERALIZE-001",
                "candidate_first_turn_rule_failures": 6,
                "abstract_method_present_in_candidate_prompts": 6,
                "candidate_correction_turns_completed": 6,
                "candidate_correction_answers_correct": 6,
                "candidate_scores": [0, 0, 0, 0, 0, 0],
            },
        },
        "task_id": "XAT-02-FEEDBACK-GENERALIZE-001",
        "model_identity": MODEL_IDENTITY,
        "seeds": [701, 809, 907],
        "repetitions": 2,
        "pairs": pairs,
    }


def test_experience_artifact_is_independently_replayed_before_promotion():
    result = verify_experience_artifact(_valid_artifact(), "a" * 64)
    assert result["passed"] is True
    assert result["paired_attempt_count"] == 6
    assert result["baseline_mean_replayed"] < result["candidate_mean_replayed"]
    assert result["all_candidates_retrieved_experience"] is True
    assert result["all_raw_attempts_independently_replayed"] is True


def test_experience_promotion_rejects_tampered_raw_output():
    artifact = _valid_artifact()
    artifact["pairs"][0]["candidate_attempt"]["agent_output"] = "not the evaluated answer"
    result = verify_experience_artifact(artifact, "b" * 64)
    assert result["passed"] is False
    assert any("evaluator replay score mismatch" in item for item in result["errors"])


def test_promotion_records_bounded_timeouts_without_inventing_model_outputs():
    artifact = _valid_artifact()
    for pair in artifact["pairs"]:
        if pair["seed"] != 701:
            continue
        attempt = pair["candidate_attempt"]
        attempt["agent_output"] = None
        attempt["score"] = 0.0
        attempt["status"] = "failure"
        attempt["failure_reason"] = "wall_time_budget_exceeded"
        attempt["tool_calls"] = 1
        evidence = attempt["evidence"]
        evidence["attempted_turns"] = 1
        failed_turn = evidence["turn_evidence"][1]
        failed_turn.update({
            "output": None,
            "output_sha256": None,
            "metadata": {},
            "failure": {
                "category": "timeout",
                "message": "wall_time_budget_exceeded",
            },
        })
    result = verify_experience_artifact(artifact, "e" * 64)
    assert result["passed"] is False
    assert result["all_raw_attempts_independently_replayed"] is False
    assert not any("candidate raw output missing without independently verifiable failure evidence" in item for item in result["errors"])
    assert all(
        item["candidate_evidence_mode"] == "recorded_budget_timeout"
        for item in result["checks"] if item["seed"] == 701
    )


def test_experience_promotion_rejects_unverified_model_identity():
    artifact = _valid_artifact()
    artifact["pairs"][0]["candidate_attempt"]["evidence"]["agent_metadata"]["model_digest"] = "different"
    result = verify_experience_artifact(artifact, "c" * 64)
    assert result["passed"] is False
    assert any("attempt-level model digest mismatch" in item for item in result["errors"])


def test_promotion_accepts_structured_runtime_failure_without_claiming_output_replay():
    artifact = _valid_artifact()
    for pair in artifact["pairs"]:
        if pair["seed"] != 701:
            continue
        attempt = pair["baseline_attempt"]
        attempt["agent_output"] = None
        attempt["score"] = 0.0
        attempt["status"] = "failure"
        attempt["failure_reason"] = "runtime_task_failed:"
        attempt["tool_calls"] = 1
        attempt["evidence"].update({
            "attempted_turns": 1,
            "runtime_status": "FAILED",
            "agent_metadata": {
                **attempt["evidence"]["agent_metadata"],
                "failure_stage": "runtime_execution",
                "runtime": "AGI-X Stage 8.14.4.7 AgentRuntime",
                "runtime_status": "FAILED",
            },
        })
        task = build_experimental_task("XAT-02-FEEDBACK-GENERALIZE-001", 701)
        first_turn = attempt["evidence"]["turn_evidence"][0]
        failed_prompt = task.steps[1]
        attempt["evidence"]["turn_evidence"] = [
            first_turn,
            {
                "turn_index": 1,
                "prompt": failed_prompt,
                "prompt_sha256": hashlib.sha256(failed_prompt.encode("utf-8")).hexdigest(),
                "history": [{"prompt": task.steps[0], "output": first_turn["output"]}],
                "output": None,
                "output_sha256": None,
                "metadata": attempt["evidence"]["agent_metadata"],
                "failure": {"category": "runtime_execution", "message": "synthetic failure"},
                "failure_evidence": {"runtime_status": "FAILED"},
            },
        ]
    result = verify_experience_artifact(artifact, "d" * 64)
    assert result["passed"] is True
    assert result["all_raw_attempts_independently_verified"] is True
    assert result["all_raw_attempts_independently_replayed"] is False
    assert any(
        item["baseline_evidence_mode"] == "recorded_runtime_failure"
        for item in result["checks"]
    )


from __future__ import annotations

import json

import re
import subprocess
import sys
from pathlib import Path

import pytest

from agix_xat.generalization import (
    EVALUATOR_ID,
    TASK_ID,
    TASK_VERSION,
    _expression_to_polynomial,
    build_randomized_polynomial_task,
)
from scripts.verify_polynomial_generalization_artifact import verify_artifact_payload


def _format_rule(coefficients: list[int]) -> str:
    terms = []
    for power, coefficient in enumerate(coefficients):
        if coefficient == 0:
            continue
        magnitude = abs(coefficient)
        if power == 0:
            body = str(magnitude)
        else:
            variable = "x" if power == 1 else f"x**{power}"
            body = variable if magnitude == 1 else f"{magnitude}*{variable}"
        if not terms:
            terms.append(("-" if coefficient < 0 else "") + body)
        else:
            terms.append((" - " if coefficient < 0 else " + ") + body)
    return "".join(terms) or "0"


def test_task_identity_and_seeded_generation_are_stable():
    first = build_randomized_polynomial_task(101)
    repeated = build_randomized_polynomial_task(101)
    different = build_randomized_polynomial_task(211)

    assert first.task_id == TASK_ID
    assert first.version == TASK_VERSION == "1.2.1"
    assert first.evaluator_id == EVALUATOR_ID
    assert first.instance_hash == repeated.instance_hash
    assert first.prompt == repeated.prompt
    assert first.instance_hash != different.instance_hash
    assert first.prompt != different.prompt


def test_exact_equivalent_polynomial_passes_training_and_hidden_holdouts():
    task = build_randomized_polynomial_task(307)
    # Use the generator's private audit coefficients to create a mathematically
    # equivalent candidate; this tests the evaluator, not model capability.
    coefficients = task.evaluate("x", {})[1]["expected_coefficients_for_audit"]
    candidate = _format_rule(coefficients)
    score, result = task.evaluate('{"rule": "' + candidate + '"}', {})

    assert score == 1.0
    assert result["valid_expression"] is True
    assert result["all_training_examples_match"] is True
    assert result["all_holdout_examples_match"] is True
    assert result["passed"] is True
    assert result["training_count"] == 4
    assert result["holdout_count"] == 2


def test_equivalent_syntax_is_accepted():
    polynomial = _expression_to_polynomial("f(x) = 2*x^2 - 3*x + 1")
    assert polynomial == (1, -3, 2)
    assert _expression_to_polynomial("x^2 + x + 1") == (1, 1, 1)
    assert _expression_to_polynomial("2*(x+1)") == (2, 2)


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('id')",
        "x.__class__",
        "unknown + x",
        "sin(x)",
        "x**100",
        "x*x*x*x",
        "x/0",
        "x**-1",
        "2.5*x",
        "[x for x in range(3)]",
    ],
)
def test_unsafe_or_out_of_family_expressions_are_rejected(expression):
    with pytest.raises((SyntaxError, ValueError)):
        _expression_to_polynomial(expression)


def test_incorrect_candidate_cannot_pass():
    task = build_randomized_polynomial_task(809)
    score, evidence = task.evaluate("x", {})
    assert score < 1.0
    assert evidence["passed"] is False


def test_holdout_inputs_are_not_included_in_the_model_prompt():
    task = build_randomized_polynomial_task(907)
    _, evidence = task.evaluate("x", {})
    training_x = {
        int(value)
        for value in re.findall(r"(?<![\d])(-?\d+)->", task.prompt)
    }
    assert len(training_x) == 4
    for x_value, _ in evidence["holdout_examples_not_shown_to_model"]:
        assert x_value not in training_x



def _valid_replay_artifact():
    import hashlib

    task = build_randomized_polynomial_task(101)
    coefficients = task.evaluate("x", {})[1]["expected_coefficients_for_audit"]
    output = '{"rule": "' + _format_rule(coefficients) + '"}'
    score, evaluator_evidence = task.evaluate(output, {})
    identity = {"provider": "ollama", "model": "qwen2.5:3b", "digest": "test-digest"}
    metadata = {
        "model_provider": identity["provider"],
        "model": identity["model"],
        "model_digest": identity["digest"],
    }
    turn = {
        "prompt": task.prompt,
        "prompt_sha256": hashlib.sha256(task.prompt.encode()).hexdigest(),
        "output": output,
        "output_sha256": hashlib.sha256(output.encode()).hexdigest(),
    }
    attempt = {
        "task_id": task.task_id,
        "task_version": task.version,
        "evaluator_id": task.evaluator_id,
        "seed": task.seed,
        "score": score,
        "status": "success" if score == 1.0 else "partial" if score > 0.0 else "failure",
        "agent_output": output,
        "evidence": {
            "instance_hash": task.instance_hash,
            "agent_metadata": metadata,
            "turn_evidence": [turn],
            **evaluator_evidence,
        },
    }
    return {
        "schema": "agix-xat-polynomial-generalization-live-v1",
        "source_commit": "a" * 40,
        "task_id": TASK_ID,
        "task_version": TASK_VERSION,
        "evaluator_id": EVALUATOR_ID,
        "model_identity": identity,
        "seeds": [101],
        "repetitions": 1,
        "attempt_count": 1,
        "all_attempt_identities_valid": True,
        "mean_score": score,
        "strict_successes": int(evaluator_evidence["passed"]),
        "repeat_stability": None,
        "attempts": [{
            "repetition": 1,
            "seed": 101,
            "task_id": task.task_id,
            "task_version": task.version,
            "evaluator_id": task.evaluator_id,
            "instance_hash": task.instance_hash,
            "model_identity": identity,
            "identity_and_pairing_valid": True,
            "attempt": attempt,
        }],
    }


def test_independent_replay_accepts_valid_raw_attempt_artifact():
    result = verify_artifact_payload(_valid_replay_artifact())
    assert result["passed"] is True
    assert result["replayed_attempts"] == 1
    assert result["replayed_strict_successes"] == 1


def test_independent_replay_rejects_tampered_stored_score():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["score"] = 0.0
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("stored score differs from independent replay" in error for error in result["errors"])

def test_independent_replay_rejects_malformed_attempt_entry_without_crashing():
    artifact = _valid_replay_artifact()
    artifact["attempts"] = [None]
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("entry must be an object" in error for error in result["errors"])


def test_independent_replay_rejects_tampered_aggregate_evidence():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["evidence"]["training_matches"] = 0
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("training_matches differs" in error for error in result["errors"])


def test_independent_replay_uses_replayed_scores_for_stability_and_handles_bad_stored_score():
    import copy

    artifact = _valid_replay_artifact()
    artifact["repetitions"] = 2
    second = copy.deepcopy(artifact["attempts"][0])
    second["repetition"] = 2
    second["attempt"]["score"] = "not-a-number"
    artifact["attempts"].append(second)
    artifact["attempt_count"] = 2
    artifact["repeat_stability"] = True

    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert result["repeat_stability"] is True
    assert any("stored score must be a finite JSON number" in error for error in result["errors"])

def test_repository_root_import_is_safe_when_optional_runtime_is_absent():
    root = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import __init__; assert isinstance(__init__.continuity_available, bool)",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr

def test_independent_replay_rejects_non_object_artifact_root():
    result = verify_artifact_payload(None)
    assert result["passed"] is False
    assert result["errors"] == ["artifact root must be a JSON object"]



@pytest.mark.parametrize("bad_score", [True, "1.0", float("nan"), -0.1, 1.1])
def test_independent_replay_rejects_non_numeric_or_out_of_range_scores(bad_score):
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["score"] = bad_score
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("stored score must be a finite JSON number" in error for error in result["errors"])


@pytest.mark.parametrize(
    "field, replacement",
    [
        ("expected_coefficients_for_audit", [999]),
        ("training_examples", [[999, 999]]),
        ("holdout_examples_not_shown_to_model", [[999, 999]]),
        ("seed", 999),
        ("expression_error", "tampered"),
    ],
)
def test_independent_replay_rejects_tampered_audit_evidence(field, replacement):
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["evidence"][field] = replacement
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any(f"{field} differs from independent replay" in error for error in result["errors"])


def test_independent_replay_rejects_string_and_boolean_aggregate_scores():
    for bad_mean in (True, "1.0", 10**10000):
        artifact = _valid_replay_artifact()
        artifact["mean_score"] = bad_mean
        result = verify_artifact_payload(artifact)
        assert result["passed"] is False
        assert any("mean_score differs from independent replay" in error for error in result["errors"])


def test_independent_replay_caps_seed_and_attempt_counts():
    artifact = _valid_replay_artifact()
    artifact["seeds"] = list(range(9))
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("invalid or duplicate seed list" in error for error in result["errors"])

    artifact = _valid_replay_artifact()
    artifact["attempts"] = [None] * 33
    artifact["attempt_count"] = 33
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert result["observed_attempts"] == 33
    assert any("attempt count exceeds the 32-attempt replay limit" in error for error in result["errors"])


def test_replay_cli_rejects_oversized_artifact_before_json_parsing(tmp_path):
    from scripts.verify_polynomial_generalization_artifact import MAX_ARTIFACT_BYTES

    artifact_path = tmp_path / "oversized.json"
    artifact_path.write_bytes(b" " * (MAX_ARTIFACT_BYTES + 1))
    verifier = Path(__file__).resolve().parents[1] / "scripts" / "verify_polynomial_generalization_artifact.py"
    completed = subprocess.run(
        [sys.executable, str(verifier), str(artifact_path)],
        capture_output=True, text=True, check=False,
    )
    assert completed.returncode == 2
    assert "artifact exceeds the" in completed.stdout


def test_polynomial_task_requires_the_registered_echo_tool():
    task = build_randomized_polynomial_task(101)
    assert "required deterministic tool: echo" in task.prompt.casefold()
    assert "complete JSON object in echo.value" in task.prompt



def test_independent_replay_rejects_extremely_large_integer_score_without_overflow():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["score"] = 10**10000
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("stored score must be a finite JSON number" in error for error in result["errors"])


def test_independent_replay_accepts_recorded_runtime_failure_without_fabricating_model_output():
    artifact = _valid_replay_artifact()
    attempt = artifact["attempts"][0]["attempt"]
    evidence = attempt["evidence"]
    task = build_randomized_polynomial_task(101)
    failure_message = "AGI-X token budget exhausted"
    attempt["status"] = "failure"
    attempt["score"] = 0.0
    attempt["agent_output"] = None
    evidence["runtime_status"] = "FAILED"
    evidence["runtime_error"] = failure_message
    evidence["turn_evidence"] = [{
        "turn_index": 0,
        "prompt": task.prompt,
        "prompt_sha256": __import__("hashlib").sha256(task.prompt.encode()).hexdigest(),
        "output": None,
        "output_sha256": None,
        "failure": {"category": "runtime_task_failed", "message": failure_message},
        "failure_evidence": {
            "runtime_status": "FAILED",
            "agent_metadata": evidence["agent_metadata"],
        },
    }]
    for key in (
        "check", "task_id", "task_version", "evaluator_id", "valid_expression",
        "expression_error", "inferred_degree", "training_count", "training_matches",
        "training_accuracy", "holdout_count", "holdout_matches", "holdout_accuracy",
        "all_training_examples_match", "all_holdout_examples_match", "passed",
        "expected_coefficients_for_audit", "training_examples",
        "holdout_examples_not_shown_to_model", "seed",
    ):
        evidence.pop(key, None)
    artifact["mean_score"] = 0.0
    artifact["strict_successes"] = 0

    result = verify_artifact_payload(artifact)
    assert result["passed"] is True, result["errors"]
    assert result["replayed_attempts"] == 1
    assert result["replayed_mean_score"] == 0.0
    assert result["replayed_strict_successes"] == 0


def test_independent_replay_rejects_fabricated_output_on_runtime_failure():
    artifact = _valid_replay_artifact()
    attempt = artifact["attempts"][0]["attempt"]
    attempt["status"] = "failure"
    attempt["agent_output"] = "fabricated"
    attempt["score"] = 0.0
    attempt["evidence"]["runtime_status"] = "FAILED"
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("failed runtime attempt must not claim a model output" in error for error in result["errors"])


def test_independent_replay_accepts_timeout_failure_without_runtime_status_envelope():
    import hashlib

    artifact = _valid_replay_artifact()
    attempt = artifact["attempts"][0]["attempt"]
    evidence = attempt["evidence"]
    task = build_randomized_polynomial_task(101)
    failure_message = "wall_time_budget_exceeded"
    attempt["status"] = "failure"
    attempt["failure_reason"] = failure_message
    attempt["score"] = 0.0
    attempt["agent_output"] = None
    evidence["turn_evidence"] = [{
        "turn_index": 0,
        "prompt": task.prompt,
        "prompt_sha256": hashlib.sha256(task.prompt.encode()).hexdigest(),
        "output": None,
        "output_sha256": None,
        "metadata": {},
        "failure": {"category": "timeout", "message": failure_message},
    }]
    for key in (
        "check", "task_id", "task_version", "evaluator_id", "valid_expression",
        "expression_error", "inferred_degree", "training_count", "training_matches",
        "training_accuracy", "holdout_count", "holdout_matches", "holdout_accuracy",
        "all_training_examples_match", "all_holdout_examples_match", "passed",
        "expected_coefficients_for_audit", "training_examples",
        "holdout_examples_not_shown_to_model", "seed",
    ):
        evidence.pop(key, None)
    evidence.pop("runtime_status", None)
    evidence.pop("runtime_error", None)
    artifact["mean_score"] = 0.0
    artifact["strict_successes"] = 0

    result = verify_artifact_payload(artifact)
    assert result["passed"] is True, result["errors"]
    assert result["replayed_mean_score"] == 0.0
    assert result["replayed_strict_successes"] == 0


def test_independent_replay_rejects_boolean_attempt_and_success_counters():
    artifact = _valid_replay_artifact()
    artifact["attempt_count"] = True
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("attempt_count does not match" in error for error in result["errors"])

    artifact = _valid_replay_artifact()
    artifact["strict_successes"] = True
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("strict_successes differs" in error for error in result["errors"])


def test_independent_replay_rejects_boolean_attempt_seed():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["seed"] = True
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("seed mismatch" in error for error in result["errors"])


def test_independent_replay_rejects_unhashable_attempt_status_without_crashing():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["status"] = ["failure"]
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("attempt status is missing or invalid" in error for error in result["errors"])


def test_independent_replay_rejects_non_boolean_repeat_stability():
    artifact = _valid_replay_artifact()
    artifact["repeat_stability"] = 1
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("repeat_stability" in error for error in result["errors"])


def test_independent_replay_accepts_runner_output_size_rejection():
    import hashlib

    artifact = _valid_replay_artifact()
    attempt = artifact["attempts"][0]["attempt"]
    evidence = attempt["evidence"]
    task = build_randomized_polynomial_task(101)
    oversized = "x" * 4097
    attempt["status"] = "invalid"
    attempt["failure_reason"] = "output_size_budget_exceeded"
    attempt["score"] = 0.0
    attempt["agent_output"] = None
    evidence["turn_evidence"] = [{
        "turn_index": 0,
        "prompt": task.prompt,
        "prompt_sha256": hashlib.sha256(task.prompt.encode()).hexdigest(),
        "history": [],
        "output": oversized,
        "output_sha256": hashlib.sha256(oversized.encode()).hexdigest(),
        "metadata": {},
    }]
    for key in (
        "check", "task_id", "task_version", "evaluator_id", "valid_expression",
        "expression_error", "inferred_degree", "training_count", "training_matches",
        "training_accuracy", "holdout_count", "holdout_matches", "holdout_accuracy",
        "all_training_examples_match", "all_holdout_examples_match", "passed",
        "expected_coefficients_for_audit", "training_examples",
        "holdout_examples_not_shown_to_model", "seed",
    ):
        evidence.pop(key, None)
    artifact["mean_score"] = 0.0
    artifact["strict_successes"] = 0

    result = verify_artifact_payload(artifact)
    assert result["passed"] is True, result["errors"]
    assert result["replayed_mean_score"] == 0.0
    assert result["replayed_strict_successes"] == 0


def test_independent_replay_accepts_recorded_python_exception_failure():
    import hashlib

    artifact = _valid_replay_artifact()
    attempt = artifact["attempts"][0]["attempt"]
    evidence = attempt["evidence"]
    task = build_randomized_polynomial_task(101)
    message = "synthetic deterministic adapter error"
    attempt["status"] = "invalid"
    attempt["failure_reason"] = "RuntimeError:" + message
    attempt["score"] = 0.0
    attempt["agent_output"] = None
    evidence["turn_evidence"] = [{
        "turn_index": 0,
        "prompt": task.prompt,
        "prompt_sha256": hashlib.sha256(task.prompt.encode()).hexdigest(),
        "history": [],
        "output": None,
        "output_sha256": None,
        "metadata": {},
        "failure": {"category": "RuntimeError", "message": message},
    }]
    for key in (
        "check", "task_id", "task_version", "evaluator_id", "valid_expression",
        "expression_error", "inferred_degree", "training_count", "training_matches",
        "training_accuracy", "holdout_count", "holdout_matches", "holdout_accuracy",
        "all_training_examples_match", "all_holdout_examples_match", "passed",
        "expected_coefficients_for_audit", "training_examples",
        "holdout_examples_not_shown_to_model", "seed",
    ):
        evidence.pop(key, None)
    artifact["mean_score"] = 0.0
    artifact["strict_successes"] = 0

    result = verify_artifact_payload(artifact)
    assert result["passed"] is True, result["errors"]


def test_independent_replay_rejects_status_that_disagrees_with_evaluator_score():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["attempt"]["status"] = "failure"
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("attempt status differs from independent replay" in error for error in result["errors"])


def test_independent_replay_binds_model_identity_to_external_runtime_values():
    artifact = _valid_replay_artifact()
    expected = dict(artifact["model_identity"])
    result = verify_artifact_payload(
        artifact,
        expected_model_identity=expected,
        expected_source_commit=artifact["source_commit"],
    )
    assert result["passed"] is True, result["errors"]

    # Simulate a coordinated edit to the artifact, attempt copy and agent
    # metadata. Internal consistency remains intact; the external pin must
    # still reject the substituted model identity.
    spoofed = dict(artifact["model_identity"])
    spoofed["model"] = "untrusted-substitute"
    artifact["model_identity"] = spoofed
    for entry in artifact["attempts"]:
        entry["model_identity"] = dict(spoofed)
        entry["attempt"]["evidence"]["agent_metadata"]["model"] = spoofed["model"]
    result = verify_artifact_payload(
        artifact,
        expected_model_identity=expected,
        expected_source_commit=artifact["source_commit"],
    )
    assert result["passed"] is False
    assert any("differs from external runtime identity" in error for error in result["errors"])


def test_independent_replay_rejects_source_commit_mismatch():
    artifact = _valid_replay_artifact()
    result = verify_artifact_payload(
        artifact,
        expected_model_identity=artifact["model_identity"],
        expected_source_commit="b" * 40,
    )
    assert result["passed"] is False
    assert "artifact source_commit differs from the executing CI commit" in result["errors"]


def test_independent_replay_rejects_missing_or_malformed_source_commit():
    artifact = _valid_replay_artifact()
    artifact.pop("source_commit")
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("source_commit must be a full lowercase Git commit SHA" in error for error in result["errors"])

@pytest.mark.parametrize(
    "mutate, expected_error",
    [
        (
            lambda artifact: artifact["attempts"][0].__setitem__("instance_hash", "0" * 64),
            "entry task-instance hash mismatch",
        ),
        (
            lambda artifact: artifact["attempts"][0]["attempt"]["evidence"]["turn_evidence"][0].__setitem__(
                "prompt_sha256", "0" * 64
            ),
            "prompt checksum mismatch",
        ),
        (
            lambda artifact: artifact["attempts"][0]["attempt"]["evidence"]["turn_evidence"][0].__setitem__(
                "prompt", "substituted prompt"
            ),
            "recorded model prompt differs from reconstructed task",
        ),
        (
            lambda artifact: artifact["attempts"][0]["attempt"].__setitem__(
                "agent_output", '{"rule":"x + 999"}'
            ),
            "raw output differs from recorded turn output",
        ),
    ],
)
def test_independent_replay_rejects_tampered_task_prompt_and_raw_output(mutate, expected_error):
    artifact = _valid_replay_artifact()
    mutate(artifact)
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any(expected_error in error for error in result["errors"])


def test_independent_replay_rejects_attempt_digest_mismatch():
    artifact = _valid_replay_artifact()
    artifact["attempts"][0]["model_identity"]["digest"] = "substituted-digest"
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("attempt-level digest identity missing or mismatched" in error for error in result["errors"])


@pytest.mark.parametrize("mutation", ["duplicate", "missing"])
def test_independent_replay_rejects_duplicate_or_missing_preregistered_attempt(mutation):
    import copy

    artifact = _valid_replay_artifact()
    if mutation == "duplicate":
        duplicate = copy.deepcopy(artifact["attempts"][0])
        artifact["attempts"].append(duplicate)
    else:
        artifact["attempts"] = []
    artifact["attempt_count"] = len(artifact["attempts"])
    result = verify_artifact_payload(artifact)
    assert result["passed"] is False
    assert any("attempt count does not match the preregistered design" in error for error in result["errors"])
    assert any("repetition/seed keys are duplicated or incomplete" in error for error in result["errors"])


def test_replay_cli_rejects_malformed_json_without_crashing(tmp_path):
    artifact_path = tmp_path / "malformed.json"
    artifact_path.write_text('{"attempts": [}', encoding="utf-8")
    verifier = Path(__file__).resolve().parents[1] / "scripts" / "verify_polynomial_generalization_artifact.py"
    completed = subprocess.run(
        [sys.executable, str(verifier), str(artifact_path)],
        capture_output=True, text=True, check=False,
    )
    assert completed.returncode == 2
    assert '"passed": false' in completed.stdout
    assert "unable to read a valid JSON artifact" in completed.stdout

def test_exact_rational_coefficients_and_equivalent_forms_are_supported():
    from fractions import Fraction

    expected = (Fraction(1, 3), Fraction(1, 2), Fraction(1, 1))
    assert _expression_to_polynomial("x**2 + x/2 + 1/3") == expected
    assert _expression_to_polynomial("(6*x**2 + 3*x + 2)/6") == expected


@pytest.mark.parametrize(
    "expression",
    [
        str(2**128),
        f"x/{2**128}",
        f"{2**128}*x",
    ],
)
def test_coefficient_numerator_and_denominator_bit_limits_are_enforced(expression):
    with pytest.raises(ValueError, match="coefficient (numerator|denominator) exceeds the size limit"):
        _expression_to_polynomial(expression)


def test_degree_limit_is_enforced_after_polynomial_simplification():
    assert _expression_to_polynomial("x**3 - x**3 + x**2") == (0, 0, 1)
    with pytest.raises(ValueError, match="degree exceeds"):
        _expression_to_polynomial("x**3 * (x + 1)")


def test_independent_oracle_reconstructs_production_tasks_without_importing_them():
    from agix_xat.polynomial_replay_oracle import reconstruct_case

    for seed in range(40):
        production = build_randomized_polynomial_task(seed)
        replay = reconstruct_case(seed)
        assert replay.seed == production.seed
        assert replay.prompt == production.prompt
        assert replay.instance_hash == production.instance_hash
        assert replay.training == tuple(production.evaluate("x", {})[1]["training_examples"])
        assert replay.holdout == tuple(production.evaluate("x", {})[1]["holdout_examples_not_shown_to_model"])
    source = Path("agix_xat/polynomial_replay_oracle.py").read_text(encoding="utf-8")
    assert "experimental_tasks" not in source
    assert "generalization import" not in source


def test_independent_oracle_differentially_recomputes_scores_and_evidence():
    from agix_xat.polynomial_replay_oracle import evaluate_candidate, reconstruct_case

    candidates = [
        '{"rule": "x"}',
        '{"rule": "x", "extra": 1}',
        '{"rule": "2*x**2 - 3*x + 1"}',
        "x**3 - 2*x + 7",
        "not a polynomial",
        '{"rule": "x/0"}',
        "2**127*x",
    ]
    for seed in range(50):
        production = build_randomized_polynomial_task(seed)
        replay = reconstruct_case(seed)
        for output in candidates:
            expected_score, expected_evidence = production.evaluate(output, {})
            replay_score, replay_evidence = evaluate_candidate(replay, output)
            assert replay_score == expected_score
            assert replay_evidence == json.loads(json.dumps(expected_evidence))


def test_independent_oracle_rejects_malformed_json_and_unsafe_ast():
    from agix_xat.polynomial_replay_oracle import evaluate_candidate, reconstruct_case

    case = reconstruct_case(101)
    for output in (
        '{"rule":', '{"rule": "x", "extra": 1}', '{"rule": 3}',
        "__import__('os').system('id')", "x.__class__", "x**4",
        "x/(x-x)", "True", "2.5*x",
    ):
        score, evidence = evaluate_candidate(case, output)
        assert score == 0.0
        assert evidence["passed"] is False
        assert evidence["valid_expression"] is False



def test_four_distinct_training_points_identify_the_degree_three_polynomial():
    """Exact Vandermonde/Lagrange check: four distinct x values identify degree <= 3."""
    from fractions import Fraction

    from agix_xat.polynomial_replay_oracle import reconstruct_case

    def interpolate(points):
        result = [Fraction(0) for _ in range(4)]
        for index, (x_value, y_value) in enumerate(points):
            basis = [Fraction(1)]
            denominator = 1
            for other_index, (other_x, _) in enumerate(points):
                if other_index == index:
                    continue
                next_basis = [Fraction(0) for _ in range(len(basis) + 1)]
                for power, coefficient in enumerate(basis):
                    next_basis[power] -= coefficient * other_x
                    next_basis[power + 1] += coefficient
                basis = next_basis
                denominator *= x_value - other_x
            assert denominator != 0
            scale = Fraction(y_value, denominator)
            for power, coefficient in enumerate(basis):
                result[power] += scale * coefficient
        while len(result) > 1 and result[-1] == 0:
            result.pop()
        return tuple(result)

    for seed in range(128):
        case = reconstruct_case(seed)
        training_x = [x_value for x_value, _ in case.training]
        holdout_x = [x_value for x_value, _ in case.holdout]
        assert len(set(training_x)) == 4
        assert len(set(holdout_x)) == 2
        assert set(training_x).isdisjoint(holdout_x)

        recovered = interpolate(case.training)
        expected = tuple(Fraction(value) for value in case.coefficients)
        assert recovered == expected

        # The nonzero Vandermonde determinant follows from pairwise-distinct x.
        vandermonde_determinant = 1
        for left in range(4):
            for right in range(left + 1, 4):
                vandermonde_determinant *= training_x[right] - training_x[left]
        assert vandermonde_determinant != 0

        for x_value, expected_y in case.holdout:
            predicted = sum(
                coefficient * (x_value ** power)
                for power, coefficient in enumerate(recovered)
            )
            assert predicted == expected_y

def test_independent_replay_rejects_coordinated_model_identity_rewrite_when_bound_externally():
    artifact = _valid_replay_artifact()
    forged = {"provider": "other-provider", "model": "other-model", "digest": "forged-digest"}
    artifact["model_identity"] = forged.copy()
    entry = artifact["attempts"][0]
    entry["model_identity"] = forged.copy()
    metadata = entry["attempt"]["evidence"]["agent_metadata"]
    metadata["model_provider"] = forged["provider"]
    metadata["model"] = forged["model"]
    metadata["model_digest"] = forged["digest"]

    result = verify_artifact_payload(
        artifact,
        expected_model_identity={
            "provider": "ollama",
            "model": "qwen2.5:3b",
            "digest": "test-digest",
        },
    )
    assert result["passed"] is False
    assert any("differs from external runtime identity" in error for error in result["errors"])


def test_replay_without_external_binding_is_consistency_not_authenticity():
    # A fully coordinated rewrite of a self-contained JSON record can remain
    # internally replay-consistent. This is expected: a checksum stored beside
    # the artifact is not a signature. CI must supply its own commit/model
    # expectations, and archival authenticity needs a separately protected
    # signature or attestation.
    artifact = _valid_replay_artifact()
    forged = {"provider": "other-provider", "model": "other-model", "digest": "forged-digest"}
    artifact["model_identity"] = forged.copy()
    entry = artifact["attempts"][0]
    entry["model_identity"] = forged.copy()
    metadata = entry["attempt"]["evidence"]["agent_metadata"]
    metadata["model_provider"] = forged["provider"]
    metadata["model"] = forged["model"]
    metadata["model_digest"] = forged["digest"]

    result = verify_artifact_payload(artifact)
    assert result["passed"] is True, result["errors"]



def test_replay_rejects_coordinated_raw_output_rewrite_when_canonical_digest_is_pinned():
    import copy
    import hashlib

    from agix_xat.polynomial_replay_oracle import evaluate_candidate, reconstruct_case

    artifact = _valid_replay_artifact()
    canonical = json.dumps(artifact, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    externally_pinned_digest = hashlib.sha256(canonical).hexdigest()

    forged = copy.deepcopy(artifact)
    entry = forged["attempts"][0]
    attempt = entry["attempt"]
    evidence = attempt["evidence"]
    replacement = '{"rule": "0"}'
    case = reconstruct_case(entry["seed"])
    score, replay_evidence = evaluate_candidate(case, replacement)
    attempt["agent_output"] = replacement
    attempt["score"] = score
    attempt["status"] = "success" if score == 1.0 else "partial" if score > 0 else "failure"
    evidence.update(replay_evidence)
    turn = evidence["turn_evidence"][0]
    turn["output"] = replacement
    turn["output_sha256"] = hashlib.sha256(replacement.encode("utf-8")).hexdigest()
    forged["mean_score"] = score
    forged["strict_successes"] = int(replay_evidence["passed"])

    # The independent mathematical replay alone cannot establish who produced
    # a response if an attacker rewrites every dependent field consistently.
    unpinned = verify_artifact_payload(forged)
    assert unpinned["passed"] is True, unpinned["errors"]

    # A digest obtained and protected outside the artifact binds the exact
    # canonical record and rejects the coordinated replacement.
    pinned = verify_artifact_payload(
        forged,
        expected_artifact_sha256=externally_pinned_digest,
    )
    assert pinned["passed"] is False
    assert any("canonical artifact SHA-256 differs from external expected digest" in error for error in pinned["errors"])


def test_replay_rejects_malformed_external_artifact_digest():
    result = verify_artifact_payload(
        _valid_replay_artifact(),
        expected_artifact_sha256="not-a-sha256",
    )
    assert result["passed"] is False
    assert "external expected artifact SHA-256 is malformed" in result["errors"]

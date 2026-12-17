from types import SimpleNamespace

import pytest

from scripts.run_live_autonomous_paired_research import (
    classify_hypothesis_outcome,
    hypothesis_direction,
    validate_research_proposal,
    validate_paired_experiment,
    EXPERIMENT_TASK_ID,
    EXPERIMENT_TASK_VERSION,
    EXPERIMENT_EVALUATOR_ID,
)


def _proposal(evidence=None, hypothesis="Retrieved experience will improve unseen-task performance."):
    return SimpleNamespace(
        task_ids=[EXPERIMENT_TASK_ID],
        seeds=[101, 211, 307],
        repetitions=2,
        required_tools=["arithmetic", "echo"],
        hypothesis=hypothesis,
        objective="Determine whether retrieving prior experience improves performance.",
        decision_rule="The treatment mean must be strictly greater than the control mean.",
        falsifier="No strict treatment improvement, any paired regression, or repeat instability.",
        evidence_requirements=evidence or [
            "Check every matched pair for non-regression.",
            "Verify repeat stability for both arms.",
            "Check all task hashes and evaluator identifiers.",
        ],
    )


def test_negative_model_hypothesis_is_falsified_by_strict_improvement():
    statement = "Evaluator-grounded experience will not improve unseen-task performance."
    assert hypothesis_direction(statement) == "no_improvement"
    assert classify_hypothesis_outcome(
        statement, valid_experiment=True, strict_improvement=True
    ) == "FALSIFIED"


def test_positive_model_hypothesis_is_supported_only_by_strict_improvement():
    statement = "Retrieving prior experience will improve performance."
    assert hypothesis_direction(statement) == "improvement"
    assert classify_hypothesis_outcome(
        statement, valid_experiment=True, strict_improvement=True
    ) == "SUPPORTED"
    assert classify_hypothesis_outcome(
        statement, valid_experiment=True, strict_improvement=False
    ) == "INCONCLUSIVE"


def test_invalid_experiment_never_supports_or_falsifies_hypothesis():
    assert classify_hypothesis_outcome(
        "Experience improves performance.", valid_experiment=False, strict_improvement=True
    ) == "INCONCLUSIVE_INVALID_EXPERIMENT"


def test_research_proposal_requires_paired_non_regression_and_repeat_stability():
    validate_research_proposal(_proposal())
    invalid = _proposal(evidence=["No paired regression analysis is required.", "Repeat stability is checked."])
    with pytest.raises(ValueError, match="waives"):
        validate_research_proposal(invalid)


def test_research_proposal_rejects_null_hypothesis_when_positive_direction_is_preregistered():
    invalid = _proposal(hypothesis="Experience will not improve performance.")
    with pytest.raises(ValueError, match="positive directional"):
        validate_research_proposal(invalid)


def test_positive_hypothesis_wording_with_improved_performance_is_recognized():
    statement = "Retrieving prior experience will show improved performance on an unseen task."
    assert hypothesis_direction(statement) == "improvement"
    validate_research_proposal(_proposal(hypothesis=statement))


def test_research_proposal_rejects_unjustified_statistical_significance_claim():
    invalid = _proposal(hypothesis=(
        "Retrieving experience will show a statistically significant improvement in performance."
    ))
    with pytest.raises(ValueError, match="statistical-significance"):
        validate_research_proposal(invalid)


def _valid_paired_experiment():
    digest = "model-digest-123"
    identity = f"ollama/qwen2.5:3b@{digest}"
    pairs = []
    for repetition in (1, 2):
        for seed in (101, 211, 307):
            instance_hash = f"instance-{repetition}-{seed}"
            def attempt():
                return {
                    "task_id": EXPERIMENT_TASK_ID,
                    "task_version": EXPERIMENT_TASK_VERSION,
                    "evaluator_id": EXPERIMENT_EVALUATOR_ID,
                    "seed": seed,
                    "evidence": {
                        "instance_hash": instance_hash,
                        "agent_metadata": {
                            "model_provider": "ollama",
                            "model": "qwen2.5:3b",
                            "model_digest": digest,
                        },
                    },
                }
            pairs.append({
                "repetition": repetition,
                "seed": seed,
                "task_version": EXPERIMENT_TASK_VERSION,
                "evaluator_id": EXPERIMENT_EVALUATOR_ID,
                "instance_hash": instance_hash,
                "pair_valid": True,
                "model_identity_baseline": identity,
                "model_identity_candidate": identity,
                "expected_model_identity": identity,
                "baseline_attempt": attempt(),
                "candidate_attempt": attempt(),
                "experience_retrieval": {"records_used": 1},
            })
    return {
        "task_id": EXPERIMENT_TASK_ID,
        "seeds": [101, 211, 307],
        "repetitions": 2,
        "pairs": pairs,
    }


def test_research_proposal_requires_actual_experimental_task_and_both_tools():
    validate_research_proposal(_proposal())
    wrong_task = _proposal()
    wrong_task.task_ids = ["XAT-02-FEEDBACK-001"]
    with pytest.raises(ValueError, match="experimental task ID"):
        validate_research_proposal(wrong_task)
    wrong_tools = _proposal()
    wrong_tools.required_tools = ["arithmetic"]
    with pytest.raises(ValueError, match="tool allowlist"):
        validate_research_proposal(wrong_tools)


def test_executed_pairs_must_match_preregistered_task_version_evaluator_and_model():
    assert validate_paired_experiment(_valid_paired_experiment())["passed"] is True
    wrong_task = _valid_paired_experiment()
    wrong_task["task_id"] = "XAT-02-FEEDBACK-001"
    assert any("task ID" in error for error in validate_paired_experiment(wrong_task)["errors"])
    wrong_version = _valid_paired_experiment()
    wrong_version["pairs"][0]["task_version"] = "9.9.9"
    assert any("task version" in error for error in validate_paired_experiment(wrong_version)["errors"])
    wrong_evaluator = _valid_paired_experiment()
    wrong_evaluator["pairs"][0]["evaluator_id"] = "wrong-evaluator"
    assert any("evaluator ID" in error for error in validate_paired_experiment(wrong_evaluator)["errors"])
    missing_digest = _valid_paired_experiment()
    del missing_digest["pairs"][0]["candidate_attempt"]["evidence"]["agent_metadata"]["model_digest"]
    assert any("immutable model identity" in error for error in validate_paired_experiment(missing_digest)["errors"])


def test_executed_pairs_must_be_complete_and_retrieve_treatment_experience():
    missing_pair = _valid_paired_experiment()
    missing_pair["pairs"].pop()
    assert validate_paired_experiment(missing_pair)["passed"] is False
    missing_retrieval = _valid_paired_experiment()
    missing_retrieval["pairs"][0]["experience_retrieval"]["records_used"] = 0
    assert any("retrieve exactly one" in error for error in validate_paired_experiment(missing_retrieval)["errors"])

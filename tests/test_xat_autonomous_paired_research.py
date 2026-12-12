from types import SimpleNamespace

import pytest

from scripts.run_live_autonomous_paired_research import (
    classify_hypothesis_outcome,
    hypothesis_direction,
    validate_research_proposal,
)


def _proposal(evidence=None, hypothesis="Retrieved experience will improve unseen-task performance."):
    return SimpleNamespace(
        task_ids=["XAT-02-FEEDBACK-001"],
        seeds=[101, 211, 307],
        repetitions=2,
        required_tools=["arithmetic"],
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

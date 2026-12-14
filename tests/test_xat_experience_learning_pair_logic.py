from scripts.run_live_experience_learning_pair import LESSON, evaluate_strict_improvement


def test_strict_improvement_requires_valid_non_regressing_repeat_stable_pairs():
    assert evaluate_strict_improvement(
        valid_pairs=True,
        baseline_mean=0.0,
        candidate_mean=0.667,
        baseline_repeat_stability=True,
        candidate_repeat_stability=True,
        baseline_scores=[0, 0, 0, 0, 0, 0],
        candidate_scores=[0, 1, 1, 0, 1, 1],
    ) is True


def test_higher_mean_is_not_strict_improvement_when_treatment_is_unstable():
    assert evaluate_strict_improvement(
        valid_pairs=True,
        baseline_mean=0.0,
        candidate_mean=0.833,
        baseline_repeat_stability=True,
        candidate_repeat_stability=False,
        baseline_scores=[0, 0, 0, 0, 0, 0],
        candidate_scores=[0, 1, 1, 1, 1, 1],
    ) is False


def test_strict_improvement_rejects_any_paired_regression():
    assert evaluate_strict_improvement(
        valid_pairs=True,
        baseline_mean=0.5,
        candidate_mean=0.75,
        baseline_repeat_stability=True,
        candidate_repeat_stability=True,
        baseline_scores=[1, 0],
        candidate_scores=[0, 1],
    ) is False


def test_strict_improvement_requires_valid_pairs_and_mean_gain():
    assert evaluate_strict_improvement(
        valid_pairs=False,
        baseline_mean=0.0,
        candidate_mean=1.0,
        baseline_repeat_stability=True,
        candidate_repeat_stability=True,
        baseline_scores=[0],
        candidate_scores=[1],
    ) is False
    assert evaluate_strict_improvement(
        valid_pairs=True,
        baseline_mean=1.0,
        candidate_mean=1.0,
        baseline_repeat_stability=True,
        candidate_repeat_stability=True,
        baseline_scores=[1],
        candidate_scores=[1],
    ) is False


def test_next_experience_lesson_addresses_observed_failure_patterns():
    assert "every supplied example" in LESSON
    assert "first differences" in LESSON
    assert "second differences" in LESSON
    assert "empty depends_on" in LESSON
    assert "symbolic variables" in LESSON
    assert "words only" in LESSON
    assert "words only" in LESSON

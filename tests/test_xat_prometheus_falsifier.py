from agix_xat.prometheus import Action, WorldKind, build_world
from agix_xat.prometheus.falsifier import MechanismFalsifier
from agix_xat.prometheus.mechanisms import Expression, MechanismProgram


def test_falsifier_returns_reproducible_counterexample_for_wrong_program():
    evaluator = build_world(WorldKind.ARITHMETIC, 17).evaluator
    wrong = MechanismProgram(
        "wrong_affine",
        ("x",),
        {"y": Expression.binary(
            "add",
            Expression.binary("mul", Expression.constant(99), Expression.input("x")),
            Expression.constant(99),
        )},
    )
    first = MechanismFalsifier().run(evaluator, wrong)
    second = MechanismFalsifier().run(evaluator, wrong)
    assert first.survived_sampled_tests is False
    assert first.total_cases == 6
    assert first.counterexamples
    assert first.evidence_sha256 == second.evidence_sha256
    assert first.counterexamples[0]["inputs"]


def test_falsifier_does_not_call_sampled_survival_a_proof():
    seed = 17
    rng = __import__("random").Random(seed)
    multiplier = rng.randint(2, 7)
    offset = rng.randint(-9, 12)
    program = MechanismProgram(
        "correct_affine",
        ("x",),
        {"y": Expression.binary(
            "add",
            Expression.binary("mul", Expression.constant(multiplier), Expression.input("x")),
            Expression.constant(offset),
        )},
    )
    evaluator = build_world(WorldKind.ARITHMETIC, seed).evaluator
    result = MechanismFalsifier().run(evaluator, program)
    assert result.survived_sampled_tests is True
    assert result.counterexamples == ()
    assert result.total_cases == 6
    # The field intentionally says sampled tests, not proof or causal identification.

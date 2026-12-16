import random

import pytest

from agix_xat.prometheus import WorldKind, build_world
from agix_xat.prometheus.mechanisms import Expression, MechanismProgram


def _mul(left, right):
    return Expression.binary("mul", left, right)


def _add(left, right):
    return Expression.binary("add", left, right)


def _program_for(kind, seed):
    rng = random.Random(seed)
    if kind is WorldKind.ARITHMETIC:
        multiplier = rng.randint(2, 7)
        offset = rng.randint(-9, 12)
        return MechanismProgram(
            "affine_solution", ("x",),
            {"y": _add(_mul(Expression.constant(multiplier), Expression.input("x")), Expression.constant(offset))},
        )
    if kind is WorldKind.SEQUENCE:
        quadratic = rng.choice((-3, -2, -1, 1, 2, 3))
        linear = rng.randint(-5, 8)
        constant = rng.randint(-12, 12)
        square = _mul(Expression.input("n"), Expression.input("n"))
        return MechanismProgram(
            "quadratic_solution", ("n",),
            {"term": _add(_add(_mul(Expression.constant(quadratic), square), _mul(Expression.constant(linear), Expression.input("n"))), Expression.constant(constant))},
        )
    if kind is WorldKind.CAUSAL:
        x_weight = rng.randint(-4, 5)
        z_weight = rng.randint(-4, 5)
        bias = rng.randint(-8, 8)
        return MechanismProgram(
            "linear_causal_solution", ("x", "z"),
            {"y": _add(_add(_mul(Expression.constant(x_weight), Expression.input("x")), _mul(Expression.constant(z_weight), Expression.input("z"))), Expression.constant(bias))},
        )
    multiplier = rng.randint(2, 11)
    offset = rng.randint(0, 23)
    modulus = rng.choice((29, 31, 37, 41, 43))
    affine = _add(_mul(Expression.constant(multiplier), Expression.input("value")), Expression.constant(offset))
    return MechanismProgram(
        "modular_affine_solution", ("value",),
        {"value": Expression.binary("mod", affine, Expression.constant(modulus))},
    )


@pytest.mark.parametrize(
    "kind",
    [WorldKind.ARITHMETIC, WorldKind.SEQUENCE, WorldKind.CAUSAL, WorldKind.TOOL],
)
def test_typed_programs_are_scored_on_sealed_heldout_world_cases(kind):
    seed = 431
    bundle = build_world(kind, seed)
    program = _program_for(kind, seed)
    report = bundle.evaluator.evaluate_program(program)
    assert report.passed is True
    assert report.score == 1.0
    assert report.case_count == 6
    assert report.mismatch_count == 0


def test_typed_program_evaluation_rejects_wrong_mechanism():
    bundle = build_world(WorldKind.ARITHMETIC, 17)
    wrong = MechanismProgram(
        "wrong_affine",
        ("x",),
        {"y": _add(_mul(Expression.constant(99), Expression.input("x")), Expression.constant(99))},
    )
    report = bundle.evaluator.evaluate_program(wrong)
    assert report.passed is False
    assert report.score < 1.0
    assert report.mismatch_count > 0

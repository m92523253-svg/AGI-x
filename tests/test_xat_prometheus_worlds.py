import random

import pytest

from agix_xat.prometheus import Action, MechanismHypothesis, WorldKind, build_world


def _reference_parameters(kind, seed):
    """Independent deterministic fixture for evaluator contract tests."""
    rng = random.Random(seed)
    if kind is WorldKind.ARITHMETIC:
        return {"multiplier": rng.randint(2, 7), "offset": rng.randint(-9, 12)}
    if kind is WorldKind.SEQUENCE:
        return {
            "quadratic": rng.choice((-3, -2, -1, 1, 2, 3)),
            "linear": rng.randint(-5, 8),
            "constant": rng.randint(-12, 12),
        }
    if kind is WorldKind.CAUSAL:
        return {
            "x_weight": rng.randint(-4, 5),
            "z_weight": rng.randint(-4, 5),
            "bias": rng.randint(-8, 8),
        }
    if kind is WorldKind.TOOL:
        return {
            "multiplier": rng.randint(2, 11),
            "offset": rng.randint(0, 23),
            "modulus": rng.choice((29, 31, 37, 41, 43)),
        }
    before = rng.randint(2, 5)
    after = rng.choice([value for value in range(2, 8) if value != before])
    return {
        "change_after": rng.randint(2, 5),
        "before_multiplier": before,
        "before_offset": rng.randint(-6, 6),
        "after_multiplier": after,
        "after_offset": rng.randint(-6, 6),
    }


@pytest.mark.parametrize("kind", list(WorldKind))
def test_hidden_worlds_are_seed_reproducible_and_have_independent_evaluators(kind):
    first = build_world(kind, 173)
    second = build_world(kind, 173)
    assert first.session.spec == second.session.spec

    if kind is WorldKind.CAUSAL:
        actions = [
            Action("observe", {"x": 4}),
            Action("intervene", {"x": -2, "z": 7}),
        ]
    elif kind is WorldKind.SEQUENCE:
        actions = [Action("query", {"n": 5}), Action("query", {"n": 9})]
    elif kind is WorldKind.TOOL:
        actions = [Action("apply", {"value": 17}), Action("apply", {"value": -4})]
    else:
        actions = [Action("query", {"x": 5}), Action("query", {"x": -8})]

    left = [first.session.perform(action) for action in actions]
    right = [second.session.perform(action) for action in actions]
    assert left == right
    assert first.session.public_state() == second.session.public_state()


@pytest.mark.parametrize("kind", list(WorldKind))
def test_correct_reference_mechanism_passes_hidden_holdout_evaluator(kind):
    seed = 229
    bundle = build_world(kind, seed)
    hypothesis = MechanismHypothesis(
        family={
            WorldKind.ARITHMETIC: "affine",
            WorldKind.SEQUENCE: "quadratic_sequence",
            WorldKind.CAUSAL: "linear_causal",
            WorldKind.TOOL: "modular_affine",
            WorldKind.ADVERSARIAL: "piecewise_affine",
        }[kind],
        parameters=_reference_parameters(kind, seed),
    )
    result = bundle.evaluator.evaluate(hypothesis)
    assert result.passed is True
    assert result.score == 1.0
    assert result.case_count >= 6
    assert result.mismatch_count == 0


@pytest.mark.parametrize("kind", list(WorldKind))
def test_agent_visible_state_does_not_contain_answer_key_or_evaluator(kind):
    bundle = build_world(kind, 19)
    state = bundle.session.public_state()
    serialized_keys = set(state)
    assert "answer_key" not in serialized_keys
    assert "parameters" not in serialized_keys
    assert "evaluator" not in serialized_keys
    assert "ground_truth" not in serialized_keys
    assert state["world_id"] == bundle.session.spec.world_id


def test_world_rejects_unknown_operations_and_invalid_input_shapes():
    session = build_world(WorldKind.ARITHMETIC, 3).session
    with pytest.raises(ValueError, match="not allowed"):
        session.perform(Action("intervene", {"x": 1}))
    with pytest.raises(ValueError, match="schema"):
        session.perform(Action("query", {"x": 1, "y": 2}))
    with pytest.raises(TypeError, match="integers"):
        session.perform(Action("query", {"x": True}))
    with pytest.raises(ValueError, match="numeric bound"):
        session.perform(Action("query", {"x": 1_000_001}))


def test_world_action_budget_is_enforced():
    session = build_world(WorldKind.ARITHMETIC, 5, max_actions=1).session
    session.perform(Action("query", {"x": 2}))
    assert session.remaining_actions == 0
    with pytest.raises(RuntimeError, match="budget exhausted"):
        session.perform(Action("query", {"x": 3}))


def test_evaluator_rejects_wrong_family_and_parameter_contract():
    evaluator = build_world(WorldKind.ARITHMETIC, 11).evaluator
    wrong_family = evaluator.evaluate(
        MechanismHypothesis("arbitrary-python", {"source": 1})
    )
    wrong_parameters = evaluator.evaluate(
        MechanismHypothesis("affine", {"multiplier": 2})
    )
    assert wrong_family.passed is False
    assert wrong_parameters.passed is False
    assert wrong_family.score == 0.0
    assert wrong_parameters.score == 0.0


def test_causal_world_exposes_observation_and_intervention_operations():
    session = build_world(WorldKind.CAUSAL, 41).session
    observed = session.perform(Action("observe", {"x": 3}))
    intervened = session.perform(Action("intervene", {"x": 3, "z": -4}))
    assert set(observed.output) == {"x", "z", "y"}
    assert set(intervened.output) == {"y"}
    assert observed.step == 0
    assert intervened.step == 1


def test_adversarial_world_changes_rule_during_session():
    session = build_world(WorldKind.ADVERSARIAL, 71, max_actions=16).session
    observations = [
        session.perform(Action("query", {"x": x}))
        for x in (1, 2, 3, 4, 5, 6, 7, 8)
    ]
    assert [item.step for item in observations] == list(range(8))
    assert len({item.output["y"] for item in observations}) >= 2


def test_public_world_state_does_not_disclose_seed_or_answer_parameters():
    session = build_world(WorldKind.ARITHMETIC, 314159).session
    state = session.public_state()
    assert "seed" not in state
    assert "answer_key" not in state
    assert "parameters" not in state
    assert "314159" not in state["world_id"]

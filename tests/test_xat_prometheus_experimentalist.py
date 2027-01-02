import pytest

from agix_xat.prometheus import (
    Action,
    ActiveExperimentalist,
    MechanismHypothesis,
    Observation,
    WorldKind,
)


def _affine_hypotheses():
    return [
        MechanismHypothesis("affine", {"multiplier": 2, "offset": 1}),
        MechanismHypothesis("affine", {"multiplier": 3, "offset": 1}),
    ]


def test_experimentalist_selects_action_that_discriminates_hypotheses():
    learner = ActiveExperimentalist(WorldKind.ARITHMETIC, _affine_hypotheses())
    proposal = learner.propose(
        [
            (Action("query", {"x": 0}), 1.0),
            (Action("query", {"x": 2}), 1.0),
        ],
        step=0,
    )
    assert proposal is not None
    assert proposal.action == Action("query", {"x": 2})
    assert proposal.information_gain_bits == 1.0
    assert len(proposal.outcomes) == 2
    assert {tuple(item.output.items()) for item in proposal.outcomes} == {
        (("y", 5),), (("y", 7),)
    }


def test_prediction_is_recorded_before_observation_and_updates_hypotheses():
    learner = ActiveExperimentalist(WorldKind.ARITHMETIC, _affine_hypotheses())
    proposal = learner.propose([(Action("query", {"x": 2}), 1.0)], step=0)
    assert proposal is not None
    assert len(learner.records) == 0
    assert proposal.outcomes

    observation = Observation(
        world_id="test-world",
        step=0,
        operation="query",
        inputs={"x": 2},
        output={"y": 5},
    )
    record = learner.record_outcome(proposal.proposal_id, observation)
    assert record.misspecified is False
    assert record.surviving_hypothesis_indices == (0,)
    assert record.eliminated_hypothesis_indices == (1,)
    assert len(learner.hypotheses) == 1
    assert learner.hypotheses[0].parameters["multiplier"] == 2


def test_experimentalist_reports_misspecification_instead_of_forcing_a_match():
    learner = ActiveExperimentalist(WorldKind.ARITHMETIC, _affine_hypotheses())
    proposal = learner.propose([(Action("query", {"x": 2}), 1.0)], step=0)
    assert proposal is not None
    record = learner.record_outcome(
        proposal.proposal_id,
        Observation(
            world_id="test-world",
            step=0,
            operation="query",
            inputs={"x": 2},
            output={"y": 999},
        ),
    )
    assert record.misspecified is True
    assert record.surviving_hypothesis_indices == ()
    assert learner.hypotheses == ()
    learner.replace_hypotheses(_affine_hypotheses())
    assert len(learner.hypotheses) == 2


def test_experimentalist_refuses_non_discriminating_experiment():
    learner = ActiveExperimentalist(WorldKind.ARITHMETIC, _affine_hypotheses())
    proposal = learner.propose([(Action("query", {"x": 0}), 1.0)], step=0)
    assert proposal is None
    assert learner.remaining_budget == 32


def test_experimentalist_requires_prediction_to_be_recorded_before_next_proposal():
    learner = ActiveExperimentalist(WorldKind.ARITHMETIC, _affine_hypotheses())
    proposal = learner.propose([(Action("query", {"x": 2}), 1.0)], step=0)
    assert proposal is not None
    with pytest.raises(RuntimeError, match="pending prediction"):
        learner.propose([(Action("query", {"x": 3}), 1.0)], step=1)


def test_experimentalist_rejects_unmatched_observation_without_losing_pending_proposal():
    learner = ActiveExperimentalist(WorldKind.ARITHMETIC, _affine_hypotheses())
    proposal = learner.propose([(Action("query", {"x": 2}), 1.0)], step=0)
    assert proposal is not None
    with pytest.raises(ValueError, match="inputs"):
        learner.record_outcome(
            proposal.proposal_id,
            Observation("test-world", 0, "query", {"x": 3}, {"y": 7}),
        )
    valid = learner.record_outcome(
        proposal.proposal_id,
        Observation("test-world", 0, "query", {"x": 2}, {"y": 5}),
    )
    assert valid.misspecified is False


def test_experimentalist_enforces_cost_and_budget_contracts():
    learner = ActiveExperimentalist(
        WorldKind.ARITHMETIC, _affine_hypotheses(), max_experiments=1
    )
    with pytest.raises(ValueError, match="positive"):
        learner.propose([(Action("query", {"x": 2}), 0.0)], step=0)
    proposal = learner.propose([(Action("query", {"x": 2}), 1.0)], step=0)
    assert proposal is not None
    learner.record_outcome(
        proposal.proposal_id,
        Observation("test-world", 0, "query", {"x": 2}, {"y": 5}),
    )
    assert learner.remaining_budget == 0
    with pytest.raises(RuntimeError, match="budget exhausted"):
        learner.propose([(Action("query", {"x": 3}), 1.0)], step=1)

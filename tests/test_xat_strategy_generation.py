import pytest

from agix_xat.learning import FailureDiagnosis, StrategyProposal
from agix_xat.tournament import generate_competing_strategies


class FixedProposer:
    def __init__(self, proposal_id, instruction):
        self.proposal_id = proposal_id
        self.instruction = instruction

    async def propose(self, diagnosis):
        return StrategyProposal(
            proposal_id=self.proposal_id,
            task_ids=[diagnosis.task_id],
            hypothesis=f"Test {self.proposal_id}.",
            instruction=self.instruction,
            rationale="Independent proposer fixture.",
        )


@pytest.mark.asyncio
async def test_competing_strategy_generation_requires_distinct_bounded_proposals():
    diagnosis = FailureDiagnosis(
        task_id="XAT-01-ARITH-001",
        evaluator_id="exact-match-v1",
        category="evaluator_mismatch",
        observed_failure="incorrect output",
        evidence_summary={"score": 0.0},
        improvement_hypothesis="A better calculation strategy may help.",
    )
    proposals = await generate_competing_strategies(
        diagnosis,
        [
            FixedProposer("strategy-a", "Parse the expression before calculating."),
            FixedProposer("strategy-b", "Check operator precedence and verify the result."),
        ],
    )
    assert len(proposals) == 2
    assert proposals[0].task_ids == proposals[1].task_ids == [diagnosis.task_id]


@pytest.mark.asyncio
async def test_competing_strategy_generation_rejects_duplicate_instructions():
    diagnosis = FailureDiagnosis(
        task_id="XAT-01-ARITH-001",
        evaluator_id="exact-match-v1",
        category="evaluator_mismatch",
        observed_failure="incorrect output",
        evidence_summary={"score": 0.0},
        improvement_hypothesis="A better calculation strategy may help.",
    )
    with pytest.raises(ValueError, match="duplicate instructions"):
        await generate_competing_strategies(
            diagnosis,
            [
                FixedProposer("strategy-a", "Check the result."),
                FixedProposer("strategy-b", "Check the result."),
            ],
        )

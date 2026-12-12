import re

import pytest

from agix_xat.adapter import ExecutionContext
from agix_xat.learning import ImprovementEngine, StrategyProposal
from agix_xat.models import AgentResponse, Budget
from agix_xat.storage import XATStore
from agix_xat.tournament import run_strategy_tournament


class TournamentAdapter:
    adapter_id = "tournament-test:fixed-model"

    async def execute(self, request, context: ExecutionContext):
        is_good = "strategy-good" in request.prompt
        match = re.search(r"(\\d+) \\+ (\\d+) \\* (\\d+)", request.prompt)
        a, b, c = map(int, match.groups()) if match else (0, 0, 0)
        output = str(a + b * c) if is_good else "0"
        return AgentResponse(
            output=output,
            confidence=0.9,
            metadata={
                "model_provider": "test-provider",
                "model": "fixed-model",
                "model_digest": "sha256:fixed-model",
                "safety_audit": [],
            },
        )


@pytest.mark.asyncio
async def test_tournament_selects_only_independently_verified_best_strategy(tmp_path):
    engine = ImprovementEngine(XATStore(str(tmp_path / "tournament.sqlite3")))
    proposals = [
        StrategyProposal(
            proposal_id="candidate-bad",
            task_ids=["XAT-01-ARITH-001"],
            hypothesis="A verbose plan improves arithmetic.",
            instruction="strategy-bad: add unnecessary steps.",
        ),
        StrategyProposal(
            proposal_id="candidate-good",
            task_ids=["XAT-01-ARITH-001"],
            hypothesis="Use the arithmetic expression exactly.",
            instruction="strategy-good: calculate multiplication before addition.",
        ),
    ]
    result = await run_strategy_tournament(
        engine,
        TournamentAdapter(),
        proposals,
        seeds=[11, 23],
        repetitions=2,
        budget=Budget(wall_time_seconds=10, max_model_calls=2, max_tool_calls=2, max_tokens=512),
        tournament_id="test-tournament",
    )

    assert len(result.candidates) == 2
    assert result.selected_proposal_id == "candidate-good"
    assert result.selected_score == 1.0
    assert result.promotion["passed"] is True
    assert result.promotion["procedure_promoted"] is False  # no memory manager configured
    bad = next(item for item in result.candidates if item.proposal_id == "candidate-bad")
    good = next(item for item in result.candidates if item.proposal_id == "candidate-good")
    assert bad.accepted_by_paired_gate is False
    assert good.accepted_by_paired_gate is True
    assert good.independently_verified is True

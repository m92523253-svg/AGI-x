import json
from types import SimpleNamespace

import pytest

from agix_xat.models import HypothesisStatus
from agix_xat.research import CampaignStatus, ResearchCoordinator
from agix_xat.research_design import (
    RouterResearchDesignProposer,
    create_research_campaign_from_design,
)
from agix_xat.storage import XATStore


class FakeResearchRouter:
    def __init__(self, required_tools=None, seeds=None, task_ids=None):
        self.required_tools = required_tools or ["echo"]
        self.seeds = seeds or [11, 23]
        self.task_ids = task_ids or ["XAT-06-SCIENCE-001"]

    async def complete(self, route, request):
        assert route == "research-test"
        payload = {
            "title": "Sleep schedule and reaction time",
            "hypothesis": "A consistent sleep schedule improves next-day reaction time.",
            "objective": "Compare reaction-time outcomes under consistent and variable sleep schedules.",
            "task_ids": self.task_ids,
            "seeds": self.seeds,
            "repetitions": 2,
            "required_tools": self.required_tools,
            "evidence_requirements": [
                "Frozen task hashes and evaluator identifiers.",
                "Raw attempt outputs and independent scorecards.",
            ],
            "decision_rule": "Support only if all repeated trials meet the frozen evaluator threshold.",
            "falsifier": "Refute if repeated trials fail the prespecified reaction-time criterion.",
            "confidence": 0.55,
        }
        return SimpleNamespace(
            text=json.dumps(payload),
            provider_id="test-provider",
            model_id="research-designer-fixture",
        )


@pytest.mark.asyncio
async def test_router_research_designer_creates_falsifiable_draft_campaign(tmp_path):
    proposer = RouterResearchDesignProposer(
        FakeResearchRouter(), route="research-test", allowed_tools={"echo", "arithmetic"}
    )
    proposal = await proposer.propose("Does a consistent sleep schedule improve reaction time?")
    coordinator = ResearchCoordinator(XATStore(str(tmp_path / "research.sqlite3")), None)
    hypothesis, campaign = create_research_campaign_from_design(
        coordinator, proposal, workspace="stage3-test"
    )

    stored = coordinator.store.get_hypothesis(hypothesis.hypothesis_id, workspace="stage3-test")
    assert stored is not None
    assert stored.status == HypothesisStatus.PROPOSED
    assert "falsifier" in stored.next_action
    assert campaign.status == CampaignStatus.DRAFT
    assert campaign.milestones[0].hypothesis_ids == [hypothesis.hypothesis_id]
    assert campaign.milestones[0].task_ids == ["XAT-06-SCIENCE-001"]
    assert "Decision rule:" in campaign.objective
    assert "Required evidence:" in campaign.objective


@pytest.mark.asyncio
async def test_router_research_designer_rejects_unapproved_tool_requests():
    proposer = RouterResearchDesignProposer(
        FakeResearchRouter(required_tools=["shell"]),
        route="research-test",
        allowed_tools={"echo", "arithmetic"},
    )
    with pytest.raises(ValueError, match="outside the configured allowlist"):
        await proposer.propose("Design a controlled experiment.")


@pytest.mark.asyncio
async def test_research_designer_enforces_preregistered_seed_array():
    fixed = [101, 211, 307]
    proposer = RouterResearchDesignProposer(
        FakeResearchRouter(seeds=fixed), route="research-test",
        allowed_tools={"echo", "arithmetic"}, fixed_seeds=fixed,
    )
    proposal = await proposer.propose("Design a paired experience retrieval holdout.")
    assert proposal.seeds == fixed


@pytest.mark.asyncio
async def test_research_designer_rejects_model_that_changes_preregistered_seeds():
    proposer = RouterResearchDesignProposer(
        FakeResearchRouter(seeds=[101211307, 101211307]), route="research-test",
        allowed_tools={"echo", "arithmetic"}, fixed_seeds=[101, 211, 307],
    )
    with pytest.raises(ValueError):
        await proposer.propose("Design a paired experience retrieval holdout.")


@pytest.mark.asyncio
async def test_router_research_designer_can_use_an_explicit_experimental_task_allowlist():
    experimental_task = "XAT-02-FEEDBACK-GENERALIZE-001"
    proposer = RouterResearchDesignProposer(
        FakeResearchRouter(
            required_tools=["arithmetic", "echo"],
            seeds=[101, 211, 307],
            task_ids=[experimental_task],
        ),
        route="research-test",
        allowed_tools={"echo", "arithmetic"},
        fixed_seeds=[101, 211, 307],
        allowed_task_ids=[experimental_task],
    )
    proposal = await proposer.propose("Design the separately versioned experimental holdout.")
    assert proposal.task_ids == [experimental_task]


@pytest.mark.asyncio
async def test_router_research_designer_rejects_tasks_outside_explicit_allowlist():
    proposer = RouterResearchDesignProposer(
        FakeResearchRouter(task_ids=["XAT-06-SCIENCE-001"]),
        route="research-test",
        allowed_tools={"echo", "arithmetic"},
        allowed_task_ids=["XAT-02-FEEDBACK-GENERALIZE-001"],
    )
    with pytest.raises(ValueError, match="configured allowlist"):
        await proposer.propose("Design the separately versioned experimental holdout.")


@pytest.mark.parametrize("task_ids", [[], [" "], ["XAT-02-FEEDBACK-GENERALIZE-001", "XAT-02-FEEDBACK-GENERALIZE-001"]])
def test_research_designer_rejects_invalid_explicit_task_allowlists(task_ids):
    with pytest.raises(ValueError, match="allowed_task_ids"):
        RouterResearchDesignProposer(
            FakeResearchRouter(),
            route="research-test",
            allowed_tools={"echo", "arithmetic"},
            allowed_task_ids=task_ids,
        )

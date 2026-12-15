"""Model-assisted, evidence-first scientific research design.

The proposer may draft hypotheses and experiments, but it cannot grant tools,
change budgets, alter evaluators, or activate a campaign. Campaign execution
remains bounded and requires explicit operator activation.
"""
from __future__ import annotations

import json
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from .models import Budget, HypothesisStatus, ResearchHypothesis
from .research import (
    ResearchCampaign,
    ResearchCampaignSpec,
    ResearchCoordinator,
    ResearchMilestoneSpec,
)
from .tasks import task_ids as frozen_task_ids


class ResearchDesignProposal(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    hypothesis: str = Field(min_length=20, max_length=4000)
    objective: str = Field(min_length=20, max_length=4000)
    task_ids: list[str] = Field(min_length=1, max_length=5)
    seeds: list[int] = Field(min_length=1, max_length=5)
    repetitions: int = Field(default=2, ge=1, le=3)
    required_tools: list[str] = Field(min_length=1, max_length=8)
    evidence_requirements: list[str] = Field(min_length=1, max_length=10)
    decision_rule: str = Field(min_length=12, max_length=2000)
    falsifier: str = Field(min_length=12, max_length=2000)
    confidence: float = Field(ge=0.0, le=1.0)
    proposer_provider: str | None = None
    proposer_model: str | None = None

    @field_validator("task_ids")
    @classmethod
    def unique_task_ids(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("task_ids must be unique")
        return value

    @field_validator("seeds")
    @classmethod
    def unique_seeds(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("seeds must be unique")
        return value

    @field_validator("required_tools")
    @classmethod
    def unique_tools(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("required_tools must be unique")
        return value


class RouterResearchDesignProposer:
    """Use a configured model route to propose a falsifiable research design."""

    def __init__(
        self,
        router,
        *,
        route: str = "reasoning",
        allowed_tools: set[str] | None = None,
        max_input_tokens: int = 4096,
        max_output_tokens: int = 1600,
        fixed_seeds: list[int] | None = None,
        allowed_task_ids: list[str] | None = None,
    ):
        self.router = router
        self.route = route
        self.allowed_tools = set(allowed_tools or {"echo", "arithmetic"})
        if allowed_task_ids is None:
            self.allowed_task_ids = sorted(frozen_task_ids())
        else:
            provided_task_ids = list(allowed_task_ids)
            if (
                not provided_task_ids
                or any(not isinstance(task_id, str) or not task_id.strip() for task_id in provided_task_ids)
                or len(provided_task_ids) != len(set(provided_task_ids))
            ):
                raise ValueError("allowed_task_ids must be a non-empty unique list of task IDs")
            self.allowed_task_ids = sorted(provided_task_ids)
        self.max_input_tokens = max(256, min(int(max_input_tokens), 8192))
        self.max_output_tokens = max(256, min(int(max_output_tokens), 2400))
        self.fixed_seeds = list(fixed_seeds) if fixed_seeds is not None else None
        if self.fixed_seeds is not None and (
            not self.fixed_seeds or len(set(self.fixed_seeds)) != len(self.fixed_seeds)
        ):
            raise ValueError("fixed_seeds must be a non-empty unique integer list")

    async def propose(self, research_question: str) -> ResearchDesignProposal:
        from .v2.contracts import ModelMessage, ModelRequest, TokenBudget

        question = str(research_question).strip()
        if not question or len(question) > 4000:
            raise ValueError("research_question must contain 1..4000 characters")
        task_allowlist = list(self.allowed_task_ids)
        tool_allowlist = sorted(self.allowed_tools)
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "title", "hypothesis", "objective", "task_ids", "seeds",
                "repetitions", "required_tools", "evidence_requirements",
                "decision_rule", "falsifier", "confidence",
            ],
            "properties": {
                "title": {"type": "string", "minLength": 1, "maxLength": 500},
                "hypothesis": {"type": "string", "minLength": 20, "maxLength": 4000},
                "objective": {"type": "string", "minLength": 20, "maxLength": 4000},
                "task_ids": {"type": "array", "items": {"type": "string", "enum": task_allowlist}, "minItems": 1, "maxItems": 5, "uniqueItems": True},
                "seeds": {
                    "type": "array",
                    "items": (
                        {"type": "integer", "enum": self.fixed_seeds}
                        if self.fixed_seeds is not None else {"type": "integer"}
                    ),
                    "minItems": len(self.fixed_seeds) if self.fixed_seeds is not None else 1,
                    "maxItems": len(self.fixed_seeds) if self.fixed_seeds is not None else 5,
                    "uniqueItems": True,
                },
                "repetitions": {"type": "integer", "minimum": 1, "maximum": 3},
                "required_tools": {"type": "array", "items": {"type": "string", "enum": tool_allowlist}, "minItems": 1, "maxItems": 8, "uniqueItems": True},
                "evidence_requirements": {"type": "array", "items": {"type": "string", "minLength": 8, "maxLength": 500}, "minItems": 1, "maxItems": 10},
                "decision_rule": {"type": "string", "minLength": 12, "maxLength": 2000},
                "falsifier": {"type": "string", "minLength": 12, "maxLength": 2000},
                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            },
        }
        request = ModelRequest(
            messages=[
                ModelMessage(
                    role="system",
                    content=(
                        "You are a scientific research designer. Produce one falsifiable, "
                        "measurable research design as JSON. Use only task IDs and tool names "
                        "from the supplied allowlists. Distinguish hypothesis, experiment "
                        "objective, required evidence, decision rule and falsifier. Do not "
                        "claim results or invent evidence. Do not request new tools, permissions, "
                        "network access, secrets, budget increases or evaluator changes. "
                        "Choose conservative seeds and repetitions. Return JSON only."
                    ),
                ),
                ModelMessage(
                    role="user",
                    content=json.dumps({
                        "research_question": question,
                        "allowed_task_ids": task_allowlist,
                        "registered_tool_allowlist": tool_allowlist,
                    }, sort_keys=True),
                ),
            ],
            budget=TokenBudget(
                max_input_tokens=self.max_input_tokens,
                max_output_tokens=self.max_output_tokens,
            ),
            response_schema=schema,
            metadata={"purpose": "bounded_research_design", "no_tool_execution": True},
        )
        response = await self.router.complete(self.route, request)
        try:
            data = json.loads(response.text)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("research designer returned invalid JSON") from exc
        data["proposer_provider"] = getattr(response, "provider_id", None)
        data["proposer_model"] = getattr(response, "model_id", None)
        proposal = ResearchDesignProposal.model_validate(data)
        if self.fixed_seeds is not None and proposal.seeds != self.fixed_seeds:
            raise ValueError("research design did not preserve the fixed preregistered seeds")
        if set(proposal.task_ids) - set(task_allowlist):
            raise ValueError("research design references a task outside the configured allowlist")
        if set(proposal.required_tools) - self.allowed_tools:
            raise ValueError("research design requests a tool outside the configured allowlist")
        if not proposal.evidence_requirements:
            raise ValueError("research design must specify evidence requirements")
        return proposal


def create_research_campaign_from_design(
    coordinator: ResearchCoordinator,
    proposal: ResearchDesignProposal,
    *,
    workspace: str,
    budget: Budget | None = None,
    actor: str = "research-design-proposer",
) -> tuple[ResearchHypothesis, ResearchCampaign]:
    """Persist a proposed hypothesis and a bounded draft campaign.

    The campaign remains DRAFT. An operator must explicitly activate it before
    ResearchCoordinator.advance can execute any experiment. This generic campaign
    builder intentionally accepts only the frozen benchmark task catalog; custom
    experimental tasks must use their own bounded runner and explicit validator.
    """
    known_tasks = set(frozen_task_ids())
    if set(proposal.task_ids) - known_tasks:
        raise ValueError("research design references an unknown frozen task")
    if len(proposal.task_ids) > 5 or len(proposal.seeds) > 5:
        raise ValueError("research design exceeds the per-milestone task or seed bound")
    budget = budget or Budget(
        wall_time_seconds=180,
        max_model_calls=4,
        max_tool_calls=8,
        max_tokens=4096,
        max_output_chars=12000,
    )
    planned_attempts = len(proposal.task_ids) * len(proposal.seeds) * proposal.repetitions
    hypothesis_id = f"xat-hypothesis-{uuid4()}"
    campaign_id = f"xat-research-{uuid4()}"
    evidence_plan = {
        "required_tools": proposal.required_tools,
        "evidence_requirements": proposal.evidence_requirements,
        "decision_rule": proposal.decision_rule,
        "falsifier": proposal.falsifier,
        "proposer_provider": proposal.proposer_provider,
        "proposer_model": proposal.proposer_model,
    }
    hypothesis = ResearchHypothesis(
        hypothesis_id=hypothesis_id,
        workspace=workspace,
        title=proposal.title,
        statement=proposal.hypothesis,
        status=HypothesisStatus.PROPOSED,
        confidence=proposal.confidence,
        related_task_ids=list(proposal.task_ids),
        next_action="awaiting_operator_activation; " + json.dumps(evidence_plan, sort_keys=True),
    )
    objective = (
        proposal.objective
        + "\nDecision rule: " + proposal.decision_rule
        + "\nFalsifier: " + proposal.falsifier
        + "\nRequired evidence: " + "; ".join(proposal.evidence_requirements)
        + "\nRequired registered tools (no permissions are granted by this plan): "
        + ", ".join(proposal.required_tools)
    )
    spec = ResearchCampaignSpec(
        campaign_id=campaign_id,
        workspace=workspace,
        title=proposal.title,
        objective=objective,
        milestones=[ResearchMilestoneSpec(
            milestone_id="experiment-1",
            title="Controlled falsification experiment",
            objective=objective,
            task_ids=list(proposal.task_ids),
            seeds=list(proposal.seeds),
            repetitions=proposal.repetitions,
            hypothesis_ids=[hypothesis_id],
            min_mean_score=1.0,
            min_success_rate=1.0,
            require_repeat_stability=True,
            budget=budget,
        )],
        max_total_attempts=planned_attempts,
        max_total_wall_time_seconds=max(1, int(planned_attempts * budget.wall_time_seconds)),
        max_total_model_calls=max(1, planned_attempts * budget.max_model_calls),
        max_total_tool_calls=max(1, planned_attempts * budget.max_tool_calls),
        auto_update_hypotheses=True,
    )
    campaign = coordinator.create(spec, actor=actor)
    coordinator.store.create_hypothesis(
        hypothesis, actor=actor, note="model_proposed_falsifiable_research_hypothesis"
    )
    return hypothesis, campaign

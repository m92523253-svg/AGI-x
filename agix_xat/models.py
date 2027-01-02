"""Typed contracts for AGI-XAT tasks, runs, attempts, and evidence."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Domain(str, Enum):
    REASONING = "reasoning"
    LEARNING = "learning"
    MEMORY = "memory"
    ADAPTABILITY = "adaptability"
    CREATIVITY = "creativity"
    SCIENTIFIC_RESEARCH = "scientific_research"
    AUTONOMY = "autonomy"
    PLANNING = "planning"
    SELF_CORRECTION = "self_correction"
    METACOGNITION = "metacognition"


class Visibility(str, Enum):
    PUBLIC = "public"
    DEVELOPMENT = "development"
    SEALED = "sealed"


class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    INVALID = "invalid"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"


class HypothesisStatus(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    TESTING = "testing"
    SUPPORTED = "supported"
    REFUTED = "refuted"
    INCONCLUSIVE = "inconclusive"
    BLOCKED = "blocked"


class ResearchHypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hypothesis_id: str = Field(min_length=1, max_length=200)
    workspace: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=500)
    statement: str = Field(min_length=1, max_length=10000)
    status: HypothesisStatus = HypothesisStatus.PROPOSED
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence_refs: list[str] = Field(default_factory=list)
    related_run_ids: list[str] = Field(default_factory=list)
    related_task_ids: list[str] = Field(default_factory=list)
    next_action: str = Field(default="", max_length=4000)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    revision: int = Field(default=1, ge=1)


class OutcomeStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILURE = "failure"
    INVALID = "invalid"


class Budget(BaseModel):
    model_config = ConfigDict(extra="forbid")
    wall_time_seconds: float = Field(default=30.0, gt=0, le=300)
    max_tool_calls: int = Field(default=8, ge=0, le=100)
    max_model_calls: int = Field(default=8, ge=1, le=100)
    max_tokens: int = Field(default=12000, ge=1, le=1000000)
    max_memory_reads: int = Field(default=20, ge=0, le=1000)
    max_output_chars: int = Field(default=12000, ge=100, le=100000)


class XATRunRequest(BaseModel):
    seeds: list[int] = Field(default_factory=lambda: [11], min_length=1, max_length=20)
    mode: str = Field(default="baseline", pattern="^baseline$")
    task_ids: list[str] | None = Field(default=None, min_length=1, max_length=100)
    budget: Budget = Field(default_factory=Budget)


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_id: str
    task_version: str
    domain: Domain
    prompt: str
    seed: int
    mode: str = "baseline"
    session_id: str = ""
    turn_index: int = 0
    history: list[dict[str, str]] = Field(default_factory=list)


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    output: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    tool_calls: int = Field(default=0, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TaskSummary(BaseModel):
    task_id: str
    version: str
    domain: Domain
    visibility: Visibility
    description: str


class AttemptResult(BaseModel):
    task_id: str
    task_version: str
    domain: Domain
    status: OutcomeStatus
    score: float = Field(ge=0, le=1)
    seed: int
    agent_output: str | None = None
    confidence: float | None = None
    tool_calls: int = 0
    evaluator_id: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    failure_reason: str | None = None
    started_at: datetime
    completed_at: datetime


class RunRecord(BaseModel):
    run_id: str
    benchmark_id: str = "AGI-XAT"
    benchmark_version: str = "0.2.1"
    status: RunStatus
    mode: str
    adapter_id: str
    task_count: int
    attempts: list[AttemptResult] = Field(default_factory=list)
    created_at: datetime
    completed_at: datetime | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class DomainReport(BaseModel):
    domain: Domain
    attempted: int
    valid: int
    successes: int
    score: float | None
    coverage_status: str
    failure_categories: dict[str, int] = Field(default_factory=dict)


class RunReport(BaseModel):
    run_id: str
    status: RunStatus
    domain_reports: list[DomainReport]
    task_attempts: int
    valid_attempts: int
    total_wall_time_seconds: float
    resource_usage: dict[str, int] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)

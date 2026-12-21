"""Typed Causal Skill Genome records and lifecycle policy."""
from __future__ import annotations

from enum import StrEnum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class CSGStatus(StrEnum):
    DISCOVERED = "DISCOVERED"
    COMPILED = "COMPILED"
    TESTED = "TESTED"
    VERIFIED = "VERIFIED"
    STORED = "STORED"
    REUSED = "REUSED"
    INVALIDATED = "INVALIDATED"


class Applicability(BaseModel):
    valid_conditions: list[str] = Field(default_factory=list)
    invalid_conditions: list[str] = Field(default_factory=list)
    known_boundaries: list[str] = Field(default_factory=list)


class CausalSkillGenome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    genome_id: str = Field(min_length=3, max_length=100)
    version: int = Field(ge=1)
    name: str
    domain: str
    description: str
    procedure: list[dict[str, Any]] = Field(default_factory=list)
    preconditions: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    invariants: list[str] = Field(default_factory=list)
    postconditions: list[str] = Field(default_factory=list)
    applicability: Applicability = Field(default_factory=Applicability)
    counterexamples: list[str] = Field(default_factory=list)
    provenance: dict[str, Any] = Field(default_factory=dict)


NEXT_STATUS = {
    CSGStatus.DISCOVERED: CSGStatus.COMPILED,
    CSGStatus.COMPILED: CSGStatus.TESTED,
    CSGStatus.TESTED: CSGStatus.VERIFIED,
    CSGStatus.VERIFIED: CSGStatus.STORED,
    CSGStatus.STORED: CSGStatus.REUSED,
}


def next_status(current: CSGStatus) -> CSGStatus:
    if current not in NEXT_STATUS:
        raise ValueError(f"No forward transition permitted from {current.value}")
    return NEXT_STATUS[current]

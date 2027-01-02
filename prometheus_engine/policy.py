"""Pure, deterministic authorization kernel for PROMETHEUS PGSI-001.

This module performs no I/O and grants no ambient permissions. Callers must
supply a verified scope grant and an explicit evaluation time.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum


class DecisionStatus(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"


@dataclass(frozen=True)
class ScopeGrant:
    grant_id: str
    principal_id: str
    asset_id: str
    allowed_operations: frozenset[str]
    not_before: datetime
    expires_at: datetime
    revoked: bool = False


@dataclass(frozen=True)
class ActionRequest:
    principal_id: str
    asset_id: str
    operation: str
    request_id: str


@dataclass(frozen=True)
class PolicyDecision:
    status: DecisionStatus
    reason: str
    grant_id: str | None
    request_id: str


def _aware_utc(value: datetime, field: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def evaluate_action(
    request: ActionRequest,
    grant: ScopeGrant | None,
    *,
    now: datetime,
) -> PolicyDecision:
    """Evaluate one request against one already-authenticated scope grant.

    Deny-by-default: missing, revoked, expired, premature, mismatched, or
    incomplete grants are denied. The caller is responsible for authenticating
    the grant issuer and persisting the resulting decision.
    """
    if not request.request_id or not request.principal_id or not request.asset_id or not request.operation:
        raise ValueError("request identifiers and operation must be non-empty")
    current = _aware_utc(now, "now")

    def deny(reason: str) -> PolicyDecision:
        return PolicyDecision(DecisionStatus.DENY, reason, grant.grant_id if grant else None, request.request_id)

    if grant is None:
        return deny("NO_SCOPE_GRANT")
    if not grant.grant_id or not grant.principal_id or not grant.asset_id:
        return deny("INCOMPLETE_SCOPE_GRANT")
    if grant.revoked:
        return deny("GRANT_REVOKED")
    start = _aware_utc(grant.not_before, "not_before")
    expiry = _aware_utc(grant.expires_at, "expires_at")
    if expiry <= start:
        return deny("INVALID_GRANT_INTERVAL")
    if current < start:
        return deny("GRANT_NOT_YET_VALID")
    if current >= expiry:
        return deny("GRANT_EXPIRED")
    if request.principal_id != grant.principal_id:
        return deny("PRINCIPAL_MISMATCH")
    if request.asset_id != grant.asset_id:
        return deny("ASSET_OUT_OF_SCOPE")
    if request.operation not in grant.allowed_operations:
        return deny("OPERATION_NOT_ALLOWED")
    return PolicyDecision(DecisionStatus.ALLOW, "MATCHING_ACTIVE_SCOPE_GRANT", grant.grant_id, request.request_id)

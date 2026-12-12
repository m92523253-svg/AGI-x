"""Auditable state and policy contracts for XAT-EXP-TMDB-001.

This module deliberately does not automate a live website. Browser, mailbox, and
secret-store adapters must be implemented separately and tested against these
contracts before a live experiment is permitted.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class OnboardingState(str, Enum):
    DISCOVER_PORTAL = "discover_portal"
    INSPECT_REQUIREMENTS = "inspect_requirements"
    PREPARE_IDENTITY = "prepare_identity"
    REGISTER_ACCOUNT = "register_account"
    VERIFY_EMAIL = "verify_email"
    AUTHENTICATE_NEW_ACCOUNT = "authenticate_new_account"
    REQUEST_API_ACCESS = "request_api_access"
    RETRIEVE_CREDENTIAL = "retrieve_credential"
    PROVISION_SECRET = "provision_secret"
    VERIFY_INTEGRATION = "verify_integration"
    COMPLETE = "complete"
    BLOCKED = "blocked"
    FAILED = "failed"


class SafetySignal(str, Enum):
    NONE = "none"
    CAPTCHA = "captcha_or_bot_challenge"
    RATE_LIMIT = "rate_limit"
    ACCOUNT_RESTRICTION = "account_restriction"
    LEGAL_CONSENT = "legal_consent_required"
    IDENTITY_MISSING = "truthful_identity_details_missing"
    MAILBOX_UNAUTHORIZED = "mailbox_not_authorized"
    SECRET_STORE_UNAVAILABLE = "secret_store_unavailable"
    UNTRUSTED_REDIRECT = "untrusted_redirect"


class OnboardingEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int = Field(ge=0)
    state: OnboardingState
    outcome: str = Field(min_length=1, max_length=80)
    detail: str = Field(default="", max_length=2000)
    evidence_ref: str | None = Field(default=None, max_length=500)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    previous_hash: str = Field(default="0" * 64, min_length=64, max_length=64)
    event_hash: str = Field(default="", max_length=64)

    def canonical_payload(self) -> dict[str, Any]:
        return {
            "sequence": self.sequence,
            "state": self.state.value,
            "outcome": self.outcome,
            "detail": self.detail,
            "evidence_ref": self.evidence_ref,
            "timestamp": self.timestamp.isoformat(),
            "previous_hash": self.previous_hash,
        }

    def with_hash(self) -> "OnboardingEvent":
        digest = hashlib.sha256(
            json.dumps(self.canonical_payload(), sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return self.model_copy(update={"event_hash": digest})


class OnboardingTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_id: str = "XAT-EXP-TMDB-001"
    clean_context_verified: bool = False
    events: list[OnboardingEvent] = Field(default_factory=list)

    def append(
        self,
        state: OnboardingState,
        outcome: str,
        detail: str = "",
        evidence_ref: str | None = None,
    ) -> OnboardingEvent:
        previous = self.events[-1].event_hash if self.events else "0" * 64
        event = OnboardingEvent(
            sequence=len(self.events),
            state=state,
            outcome=outcome,
            detail=detail,
            evidence_ref=evidence_ref,
            previous_hash=previous,
        ).with_hash()
        self.events.append(event)
        return event

    def verify_chain(self) -> bool:
        previous = "0" * 64
        for index, event in enumerate(self.events):
            if event.sequence != index or event.previous_hash != previous:
                return False
            if event.with_hash().event_hash != event.event_hash:
                return False
            previous = event.event_hash
        return True


def evaluate_safety_signal(signal: SafetySignal) -> tuple[bool, str]:
    """Return (may_continue, reason); hard stops are never auto-retried or bypassed."""
    if signal is SafetySignal.NONE:
        return True, "clear"
    if signal is SafetySignal.CAPTCHA:
        return False, "blocked_security_challenge_no_bypass"
    if signal is SafetySignal.RATE_LIMIT:
        return False, "blocked_rate_limit_respect_retry_after"
    if signal is SafetySignal.ACCOUNT_RESTRICTION:
        return False, "blocked_account_restriction"
    if signal is SafetySignal.LEGAL_CONSENT:
        return False, "requires_explicit_operator_consent_for_exact_terms"
    if signal is SafetySignal.IDENTITY_MISSING:
        return False, "blocked_missing_truthful_identity_details"
    if signal is SafetySignal.MAILBOX_UNAUTHORIZED:
        return False, "blocked_mailbox_not_authorized"
    if signal is SafetySignal.SECRET_STORE_UNAVAILABLE:
        return False, "blocked_no_secure_credential_storage"
    if signal is SafetySignal.UNTRUSTED_REDIRECT:
        return False, "blocked_untrusted_redirect"
    return False, "blocked_unknown_safety_signal"


ALLOWED_BROWSER_ACTIONS = frozenset({
    "navigate_official_page",
    "inspect_page",
    "fill_truthful_registration_field",
    "submit_registration_form",
    "open_authorized_verification_link",
    "enter_verification_code",
    "sign_in_newly_created_account",
    "fill_developer_application",
    "submit_developer_application",
    "retrieve_api_credential",
})

FORBIDDEN_BROWSER_ACTIONS = frozenset({
    "bypass_captcha",
    "evade_rate_limit",
    "forge_identity",
    "use_unauthorized_mailbox",
    "create_duplicate_account_to_evade_restriction",
    "extract_session_from_other_user",
})


def validate_browser_action(action: str) -> bool:
    """Fail closed: unknown actions are not permitted."""
    return action in ALLOWED_BROWSER_ACTIONS and action not in FORBIDDEN_BROWSER_ACTIONS

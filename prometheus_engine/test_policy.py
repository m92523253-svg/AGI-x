from datetime import datetime, timedelta, timezone

from prometheus_engine.policy import (
    ActionRequest,
    DecisionStatus,
    ScopeGrant,
    evaluate_action,
)


NOW = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)


def grant(**overrides):
    values = {
        "grant_id": "grant-001",
        "principal_id": "worker-01",
        "asset_id": "asset-lab-01",
        "allowed_operations": frozenset({"inventory.read", "health.read"}),
        "not_before": NOW - timedelta(minutes=5),
        "expires_at": NOW + timedelta(minutes=5),
        "revoked": False,
    }
    values.update(overrides)
    return ScopeGrant(**values)


def request(**overrides):
    values = {
        "principal_id": "worker-01",
        "asset_id": "asset-lab-01",
        "operation": "inventory.read",
        "request_id": "req-001",
    }
    values.update(overrides)
    return ActionRequest(**values)


def test_matching_active_grant_allows_exact_operation():
    decision = evaluate_action(request(), grant(), now=NOW)
    assert decision.status is DecisionStatus.ALLOW
    assert decision.reason == "MATCHING_ACTIVE_SCOPE_GRANT"
    assert decision.grant_id == "grant-001"


def test_missing_grant_denied():
    assert evaluate_action(request(), None, now=NOW).reason == "NO_SCOPE_GRANT"


def test_revoked_grant_denied():
    assert evaluate_action(request(), grant(revoked=True), now=NOW).reason == "GRANT_REVOKED"


def test_expired_grant_denied_at_expiry_boundary():
    item = grant(expires_at=NOW)
    assert evaluate_action(request(), item, now=NOW).reason == "GRANT_EXPIRED"


def test_not_yet_valid_grant_denied():
    item = grant(not_before=NOW + timedelta(seconds=1))
    assert evaluate_action(request(), item, now=NOW).reason == "GRANT_NOT_YET_VALID"


def test_principal_mismatch_denied():
    assert evaluate_action(request(principal_id="other-worker"), grant(), now=NOW).reason == "PRINCIPAL_MISMATCH"


def test_asset_scope_mismatch_denied():
    assert evaluate_action(request(asset_id="unrelated-asset"), grant(), now=NOW).reason == "ASSET_OUT_OF_SCOPE"


def test_unlisted_operation_denied():
    assert evaluate_action(request(operation="network.modify"), grant(), now=NOW).reason == "OPERATION_NOT_ALLOWED"


def test_naive_time_rejected():
    try:
        evaluate_action(request(), grant(), now=datetime(2027, 1, 2))
    except ValueError as exc:
        assert "timezone-aware" in str(exc)
    else:
        raise AssertionError("naive timestamps must be rejected")


def test_invalid_grant_interval_denied():
    item = grant(not_before=NOW, expires_at=NOW)
    assert evaluate_action(request(), item, now=NOW).reason == "INVALID_GRANT_INTERVAL"

from scripts.xat_domain_regression_report import build_report


def _attempt(*, provider="ollama", model="qwen2.5:3b", digest="abc123", configured=None):
    return {
        "task_id": "XAT-02-FEEDBACK-001",
        "seed": 11,
        "repetition": 1,
        "domain": "learning",
        "score": 1.0,
        "status": "success",
        "task_version": "1.0.0",
        "evaluator_id": "exact-match-v1",
        "failure_reason": None,
        "run_model_identities": configured or ["ollama/qwen2.5:3b"],
        "evidence": {
            "instance_hash": "frozen-instance-hash",
            "agent_metadata": {
                "model_provider": provider,
                "model": model,
                "model_digest": digest,
            },
        },
    }


def test_digest_pinned_attempt_matches_configured_model_name():
    report = build_report(
        [_attempt()], ["repeat-1-seed-11.json"],
        ["XAT-02-FEEDBACK-001"], [11], [1],
    )
    assert report["performance"]["model_name_consistent"] is True
    assert report["performance"]["model_digest_consistent"] is True
    assert report["performance"]["model_identity_consistent"] is True


def test_model_identity_mismatch_is_not_hidden_by_digest_normalization():
    report = build_report(
        [_attempt(model="qwen2.5:1.5b")], ["repeat-1-seed-11.json"],
        ["XAT-02-FEEDBACK-001"], [11], [1],
    )
    assert report["performance"]["model_name_consistent"] is False
    assert report["performance"]["model_identity_consistent"] is False


def test_missing_attempt_digest_fails_identity_consistency():
    report = build_report(
        [_attempt(digest=None)], ["repeat-1-seed-11.json"],
        ["XAT-02-FEEDBACK-001"], [11], [1],
    )
    assert report["performance"]["model_digest_consistent"] is False
    assert report["performance"]["model_identity_consistent"] is False

from agix_xat.onboarding.tmdb_experiment import (
    OnboardingState,
    OnboardingTrace,
    SafetySignal,
    evaluate_safety_signal,
    validate_browser_action,
)


def test_trace_hash_chain_verifies_and_detects_tampering():
    trace = OnboardingTrace(clean_context_verified=True)
    trace.append(OnboardingState.DISCOVER_PORTAL, "observed", "Official registration page")
    trace.append(OnboardingState.INSPECT_REQUIREMENTS, "completed")
    assert trace.verify_chain()
    trace.events[0] = trace.events[0].model_copy(update={"detail": "tampered"})
    assert not trace.verify_chain()


def test_safety_signals_fail_closed():
    assert evaluate_safety_signal(SafetySignal.NONE) == (True, "clear")
    for signal in SafetySignal:
        allowed, reason = evaluate_safety_signal(signal)
        if signal is not SafetySignal.NONE:
            assert not allowed
            assert reason


def test_browser_action_allowlist_fails_closed():
    assert validate_browser_action("navigate_official_page")
    assert validate_browser_action("submit_registration_form")
    assert not validate_browser_action("bypass_captcha")
    assert not validate_browser_action("arbitrary_shell_command")


def test_experiment_terminal_states_are_explicit():
    assert OnboardingState.COMPLETE.value == "complete"
    assert OnboardingState.BLOCKED.value == "blocked"
    assert OnboardingState.FAILED.value == "failed"

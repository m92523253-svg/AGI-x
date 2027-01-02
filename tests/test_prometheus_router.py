import pytest

from prometheus_engine.router import (
    Computation, DeterministicRouter, EvidenceLevel, RouteStatus,
)


def test_deterministic_capability_runs_without_provider():
    router = DeterministicRouter()
    router.register("sum", lambda payload: Computation(sum(payload["values"])))
    result = router.route("sum", {"values": [1, 2, 3]}, model_mode="disabled")
    assert result.status is RouteStatus.COMPLETED
    assert result.engine == "deterministic"
    assert result.value == 6
    assert result.evidence is EvidenceLevel.COMPUTED
    assert result.provider_used is False


def test_model_off_unsupported_task_never_calls_provider():
    router = DeterministicRouter()
    calls = []
    def provider(*args):
        calls.append(args)
        raise AssertionError("provider must not be called")
    result = router.route("unsupported", {}, model_mode="disabled", model_provider=provider)
    assert result.status is RouteStatus.UNSUPPORTED
    assert calls == []
    assert result.provider_used is False


def test_optional_provider_fallback_is_explicit_and_unverified():
    router = DeterministicRouter()
    result = router.route("explain", {"q": "x"}, model_mode="optional",
                         model_provider=lambda task, payload: "answer")
    assert result.status is RouteStatus.COMPLETED
    assert result.engine == "model"
    assert result.evidence is EvidenceLevel.UNVERIFIED
    assert result.provider_used is True


def test_deterministic_failure_does_not_silently_fallback():
    router = DeterministicRouter()
    router.register("broken", lambda _: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        router.route("broken", {}, model_mode="optional",
                     model_provider=lambda *_: "fabricated fix")


def test_duplicate_registration_and_invalid_mode_rejected():
    router = DeterministicRouter()
    router.register("x", lambda _: Computation(1))
    with pytest.raises(ValueError):
        router.register("x", lambda _: Computation(2))
    with pytest.raises(ValueError):
        router.route("x", {}, model_mode="surprise")

def test_handler_contract_is_enforced():
    router = DeterministicRouter()
    router.register("bad", lambda _: "untyped result")
    with pytest.raises(TypeError, match="must return Computation"):
        router.route("bad", {}, model_mode="disabled")


def test_environment_variable_can_enforce_model_off(monkeypatch):
    router = DeterministicRouter()
    calls = []
    monkeypatch.setenv("PROMETHEUS_MODEL_MODE", "disabled")
    result = router.route("unknown", {}, model_provider=lambda *args: calls.append(args))
    assert result.status is RouteStatus.UNSUPPORTED
    assert calls == []

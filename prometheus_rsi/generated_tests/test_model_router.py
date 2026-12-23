import json

from prometheus_rsi.model_router import OpenAICompatibleClient, client_from_env


def test_endpoint_normalization_and_json_extraction():
    client = OpenAICompatibleClient("https://inference.example/v1", "research-model")
    assert client.endpoint == "https://inference.example/v1/chat/completions"
    assert client.extract_json('prefix {"hypothesis": "safe", "nested": {"x": 1}} suffix') == {
        "hypothesis": "safe", "nested": {"x": 1}
    }
    assert client.extract_json('```json\n{"ok": true}\n```') == {"ok": True}


def test_role_configuration_requires_endpoint_and_model(monkeypatch):
    monkeypatch.setenv("RSI_RESEARCH_ENDPOINT", "https://inference.example/v1")
    monkeypatch.delenv("RSI_RESEARCH_MODEL", raising=False)
    try:
        client_from_env("RESEARCH")
    except RuntimeError as exc:
        assert "must be configured together" in str(exc)
    else:
        raise AssertionError("partial model configuration must fail closed")


def test_role_client_uses_role_specific_model_and_key(monkeypatch):
    monkeypatch.setenv("RSI_CODER_ENDPOINT", "https://coder.example/v1/chat/completions")
    monkeypatch.setenv("RSI_CODER_MODEL", "Qwen/Qwen3-Coder-Next")
    monkeypatch.setenv("RSI_CODER_API_KEY", "test-secret")
    client = client_from_env("CODER")
    assert client is not None
    assert client.model == "Qwen/Qwen3-Coder-Next"
    assert client.endpoint == "https://coder.example/v1/chat/completions"
    assert client.api_key == "test-secret"


def test_openai_compatible_response_is_parsed(monkeypatch):
    import prometheus_rsi.model_router as router

    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps({
                "choices": [{"message": {"content": '{"unified_diff": "", "hypothesis": "none"}'}}]
            }).encode()

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["auth"] = request.get_header("Authorization")
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(router.urllib.request, "urlopen", fake_urlopen)
    client = OpenAICompatibleClient(
        "https://coder.example/v1", "coder-model", api_key="secret", retries=1
    )
    result = client.generate_json("system", "user")
    assert result["hypothesis"] == "none"
    assert captured["url"] == "https://coder.example/v1/chat/completions"
    assert captured["auth"] == "Bearer secret"

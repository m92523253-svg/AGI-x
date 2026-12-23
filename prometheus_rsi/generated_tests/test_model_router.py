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



def test_research_role_selects_hypothesis_and_coder_implements(tmp_path, monkeypatch):
    from prometheus_rsi.engine import RepositoryRSI

    class FakeClient:
        def __init__(self, result):
            self.result = result
            self.calls = []

        def generate_json(self, system_prompt, user_prompt):
            self.calls.append((system_prompt, user_prompt))
            return self.result

    monkeypatch.delenv("RSI_RESEARCH_ENDPOINT", raising=False)
    monkeypatch.delenv("RSI_RESEARCH_MODEL", raising=False)
    monkeypatch.delenv("RSI_CODER_ENDPOINT", raising=False)
    monkeypatch.delenv("RSI_CODER_MODEL", raising=False)
    engine = RepositoryRSI(tmp_path, tmp_path / "state", "legacy-test", "http://localhost")
    research = FakeClient({
        "hypothesis": "A measurable retry cap prevents unbounded request retries.",
        "rationale": "The source shows retry loops.",
        "expected_metric": "Retries never exceed configured cap.",
    })
    coder = FakeClient({
        "unified_diff": "diff --git a/async_jobs.py b/async_jobs.py",
        "hypothesis": "implementation",
    })
    engine.remote_routing = True
    engine.research_llm = research
    engine.llm = coder

    plan = engine.formulate_hypothesis("source evidence", [], "abc123")
    patch = engine.propose("source evidence", [], "abc123", plan)

    assert len(research.calls) == 1
    assert "expected_metric" in research.calls[0][1]
    assert len(coder.calls) == 1
    assert plan["hypothesis"] in coder.calls[0][1]
    assert patch["unified_diff"].startswith("diff --git")

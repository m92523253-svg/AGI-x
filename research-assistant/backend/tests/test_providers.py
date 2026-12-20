import pytest
from app import providers
from app.config import settings

class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def raise_for_status(self):
        return None
    def json(self):
        return self.payload

class FakeClient:
    calls = []
    def __init__(self, timeout):
        self.timeout = timeout
    async def __aenter__(self):
        return self
    async def __aexit__(self, *args):
        return False
    async def post(self, url, json, headers):
        self.calls.append((url, json, headers))
        if url.endswith("/api/chat"):
            return FakeResponse({"message":{"content":"ollama answer"}})
        return FakeResponse({"choices":[{"message":{"content":"compatible answer"}}]})

@pytest.mark.asyncio
async def test_ollama_adapter_calls_real_chat_endpoint(monkeypatch):
    FakeClient.calls = []
    monkeypatch.setattr(providers.httpx, "AsyncClient", FakeClient)
    monkeypatch.setattr(settings, "provider", "ollama")
    monkeypatch.setattr(settings, "base_url", "http://localhost:11434")
    monkeypatch.setattr(settings, "model", "qwen2.5:7b")
    answer, provider, model = await providers.generate([{"role":"user","content":"test"}], "research")
    assert answer == "ollama answer"
    assert provider == "ollama"
    assert FakeClient.calls[0][0] == "http://localhost:11434/api/chat"
    assert FakeClient.calls[0][1]["model"] == "qwen2.5:7b"

@pytest.mark.asyncio
async def test_openai_compatible_adapter_uses_bearer_key(monkeypatch):
    FakeClient.calls = []
    monkeypatch.setattr(providers.httpx, "AsyncClient", FakeClient)
    monkeypatch.setattr(settings, "provider", "openai-compatible")
    monkeypatch.setattr(settings, "base_url", "https://api.example.test")
    monkeypatch.setattr(settings, "model", "research-model")
    monkeypatch.setattr(settings, "api_key", "server-side-secret")
    answer, provider, model = await providers.generate([{"role":"user","content":"test"}], "critic")
    assert answer == "compatible answer"
    assert provider == "openai-compatible"
    assert FakeClient.calls[0][0] == "https://api.example.test/v1/chat/completions"
    assert FakeClient.calls[0][2]["Authorization"] == "Bearer server-side-secret"

import json
import urllib.error
from unittest.mock import patch
from prometheus_rsi.providers import OpenAICompatibleClient, create_client

class FakeResponse:
    def __init__(self, body): self.body=body
    def read(self): return json.dumps(self.body).encode()
    def __enter__(self): return self
    def __exit__(self,*args): return False

def test_openai_compatible_client_parses_json_and_uses_chat_endpoint():
    client=OpenAICompatibleClient("qwen.gguf","http://127.0.0.1:8080/v1","local-key")
    def fake_urlopen(request,timeout):
        assert request.full_url=="http://127.0.0.1:8080/v1/chat/completions"
        assert request.get_header("Authorization")=="Bearer local-key"
        payload=json.loads(request.data)
        assert payload["response_format"]=={"type":"json_object"}
        return FakeResponse({"choices":[{"message":{"content":'{"decision":"accept"}'}}]})
    with patch("prometheus_rsi.providers.urllib.request.urlopen",fake_urlopen):
        result=client.generate_json("system","prompt")
    assert result=={"decision":"accept"}

def test_openai_compatible_client_retries_without_json_mode_when_unsupported():
    client=OpenAICompatibleClient("qwen.gguf","http://127.0.0.1:8080/v1")
    calls=[]
    def fake_urlopen(request,timeout):
        calls.append(json.loads(request.data))
        if len(calls)==1:
            raise urllib.error.HTTPError(request.full_url,400,"unsupported",{},None)
        return FakeResponse({"choices":[{"message":{"content":"```json\n{\"ok\":true}\n```"}}]})
    with patch("prometheus_rsi.providers.urllib.request.urlopen",fake_urlopen):
        result=client.generate_json("system","prompt")
    assert result=={"ok":True}
    assert "response_format" in calls[0] and "response_format" not in calls[1]

def test_provider_factory_selects_openai_compatible_backend(monkeypatch):
    monkeypatch.setenv("RSI_PROVIDER","openai_compatible")
    monkeypatch.setenv("RSI_API_BASE","http://127.0.0.1:8080/v1")
    client=create_client("local.gguf","http://127.0.0.1:11434/api/chat")
    assert isinstance(client,OpenAICompatibleClient)
    assert client.endpoint=="http://127.0.0.1:8080/v1/chat/completions"

def test_provider_factory_keeps_ollama_as_default(monkeypatch):
    monkeypatch.delenv("RSI_PROVIDER",raising=False)
    client=create_client("qwen2.5-coder:7b","http://127.0.0.1:11434/api/chat")
    assert client.__class__.__name__=="OllamaClient"
    assert client.url=="http://127.0.0.1:11434/api/chat"
    assert client.model=="qwen2.5-coder:7b"
    assert client.timeout==600

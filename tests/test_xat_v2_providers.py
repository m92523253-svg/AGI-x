import json

import httpx
import pytest

from agix_xat.v2.contracts import ModelMessage, ModelRequest, TokenBudget
from agix_xat.v2.providers import OllamaProvider, OpenAICompatibleProvider, ProviderRequestError


def request():
    return ModelRequest(
        [ModelMessage("user", "test prompt")],
        TokenBudget(2048, 128),
        metadata={"temperature": 0.0},
    )


@pytest.mark.asyncio
async def test_openai_compatible_provider_maps_request_and_response():
    seen = {}
    def handler(req):
        seen["path"] = req.url.path
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json={"id":"req-1","model":"mock-model","choices":[{"message":{"content":"hello"},"finish_reason":"stop"}],"usage":{"prompt_tokens":5,"completion_tokens":2,"total_tokens":7}})
    client = httpx.AsyncClient(base_url="https://provider.invalid",transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleProvider("https://provider.invalid","mock-model",client=client)
    result = await provider.complete(request())
    assert seen["path"] == "/v1/chat/completions"
    assert seen["body"]["max_tokens"] == 128
    assert seen["body"]["temperature"] == 0.0
    assert result.text == "hello" and result.provider_id == "openai-compatible"
    assert result.usage.total_tokens == 7
    await client.aclose()


@pytest.mark.asyncio
async def test_ollama_provider_maps_native_api():
    seen = {}
    def handler(req):
        seen["path"] = req.url.path
        seen["body"] = json.loads(req.content)
        return httpx.Response(200,json={"model":"local-model","message":{"content":"local"},"done":True,"prompt_eval_count":4,"eval_count":3})
    client = httpx.AsyncClient(base_url="http://ollama.invalid",transport=httpx.MockTransport(handler))
    provider = OllamaProvider("http://ollama.invalid","local-model",client=client)
    result = await provider.complete(request())
    assert seen["path"] == "/api/chat" and seen["body"]["stream"] is False
    assert seen["body"]["options"]["temperature"] == 0.0
    assert seen["body"]["options"]["num_predict"] == 128
    assert "num_ctx" not in seen["body"]["options"]
    assert result.text == "local" and result.provider_id == "ollama"
    assert result.usage.total_tokens == 7
    await client.aclose()


@pytest.mark.asyncio
async def test_provider_http_error_is_normalized():
    client = httpx.AsyncClient(base_url="https://provider.invalid",transport=httpx.MockTransport(lambda req:httpx.Response(503,json={"error":"unavailable"})))
    provider = OpenAICompatibleProvider("https://provider.invalid","model",client=client)
    with pytest.raises(ProviderRequestError):
        await provider.complete(request())
    await client.aclose()


@pytest.mark.asyncio
async def test_provider_health_uses_configured_endpoint():
    client = httpx.AsyncClient(base_url="https://provider.invalid",transport=httpx.MockTransport(lambda req:httpx.Response(200,json={"data":[]})))
    provider = OpenAICompatibleProvider("https://provider.invalid","model",client=client)
    assert await provider.health()
    await client.aclose()

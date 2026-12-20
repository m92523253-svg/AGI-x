import httpx
from .config import settings

class ProviderError(RuntimeError): pass

async def generate(messages: list[dict], mode: str) -> tuple[str,str,str]:
    provider = settings.provider.lower()
    headers = {"Content-Type":"application/json"}
    if provider == "ollama":
        url = settings.base_url.rstrip("/") + "/api/chat"
        payload = {"model": settings.model, "messages": messages, "stream": False}
    elif provider in ("openai","openai-compatible"):
        url = settings.base_url.rstrip("/") + "/v1/chat/completions"
        if settings.api_key:
            headers["Authorization"] = f"Bearer {settings.api_key}"
        payload = {"model": settings.model, "messages": messages, "stream": False}
    else:
        raise ProviderError(f"Unsupported provider: {provider}")
    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError, ValueError) as exc:
        raise ProviderError(f"{provider} request failed: {type(exc).__name__}: {exc}") from exc
    try:
        text = data["message"]["content"] if provider == "ollama" else data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("Provider returned an invalid response shape") from exc
    if not isinstance(text, str) or not text.strip():
        raise ProviderError("Provider returned an empty answer")
    return text, provider, settings.model

"""Provider adapters implementing the AGI-XAT 2.x ModelProvider contract.

Only standard request/response fields cross this boundary. Provider SDK objects
and provider-specific response shapes remain inside this module.
"""
from __future__ import annotations

from typing import Any

import httpx

from .contracts import ModelRequest, ModelResponse, ModelUsage


class ProviderRequestError(RuntimeError):
    """A provider request failed or returned an invalid response."""


class _HttpProvider:
    def __init__(
        self,
        base_url: str,
        *,
        provider_id: str,
        api_key: str | None = None,
        timeout: float = 30.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.provider_id = provider_id
        self.base_url = base_url.rstrip("/")
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = client or httpx.AsyncClient(
            base_url=self.base_url, headers=headers, timeout=timeout
        )
        self._owns_client = client is None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _get_json(self, path: str) -> dict[str, Any] | None:
        try:
            response = await self._client.get(path)
            return response.json() if response.is_success else None
        except (httpx.HTTPError, ValueError):
            return None

    async def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = await self._client.post(path, json=payload)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderRequestError(f"{self.provider_id} request failed: {exc}") from exc
        if not isinstance(data, dict):
            raise ProviderRequestError(f"{self.provider_id} returned a non-object response")
        return data


class OpenAICompatibleProvider(_HttpProvider):
    """Adapter for OpenAI Chat Completions-compatible endpoints."""

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        provider_id: str = "openai-compatible",
        api_key: str | None = None,
        timeout: float = 30.0,
        client: httpx.AsyncClient | None = None,
        health_path: str = "/v1/models",
    ) -> None:
        super().__init__(
            base_url, provider_id=provider_id, api_key=api_key,
            timeout=timeout, client=client,
        )
        self.model = model
        self.health_path = health_path

    async def health(self) -> bool:
        return await self._get_json(self.health_path) is not None

    async def complete(self, request: ModelRequest) -> ModelResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "max_tokens": request.budget.max_output_tokens,
        }
        if "temperature" in request.metadata:
            payload["temperature"] = float(request.metadata["temperature"])
        if request.response_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": dict(request.response_schema),
            }
        data = await self._post_json("/v1/chat/completions", payload)
        try:
            choice = data["choices"][0]
            message = choice["message"]
            content = message["content"]
            if not isinstance(content, str):
                raise TypeError("message content is not text")
            usage_data = data.get("usage") or {}
            usage = ModelUsage(
                input_tokens=usage_data.get("prompt_tokens"),
                output_tokens=usage_data.get("completion_tokens"),
                total_tokens=usage_data.get("total_tokens"),
            )
            return ModelResponse(
                text=content,
                provider_id=self.provider_id,
                model_id=str(data.get("model") or self.model),
                finish_reason=choice.get("finish_reason"),
                usage=usage,
                request_id=data.get("id"),
                metadata={"object": data.get("object")} if data.get("object") else {},
            )
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderRequestError(
                f"{self.provider_id} returned an invalid chat completion"
            ) from exc


class OllamaProvider(_HttpProvider):
    """Adapter for Ollama's native /api/chat and /api/tags endpoints."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5:3b",
        *,
        timeout: float = 60.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(
            base_url, provider_id="ollama", timeout=timeout, client=client
        )
        self.model = model

    async def health(self) -> bool:
        return await self._get_json("/api/tags") is not None

    async def complete(self, request: ModelRequest) -> ModelResponse:
        options = {
            "num_predict": request.budget.max_output_tokens,
            "temperature": float(request.metadata.get("temperature", 0.0)),
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "stream": False,
            "options": options,
        }
        if request.response_schema is not None:
            payload["format"] = dict(request.response_schema)
        data = await self._post_json("/api/chat", payload)
        try:
            content = data["message"]["content"]
            if not isinstance(content, str):
                raise TypeError("message content is not text")
            prompt_tokens = data.get("prompt_eval_count")
            output_tokens = data.get("eval_count")
            total = (
                prompt_tokens + output_tokens
                if isinstance(prompt_tokens, int) and isinstance(output_tokens, int)
                else None
            )
            return ModelResponse(
                text=content,
                provider_id=self.provider_id,
                model_id=str(data.get("model") or self.model),
                finish_reason=data.get("done_reason"),
                usage=ModelUsage(prompt_tokens, output_tokens, total),
                request_id=None,
                metadata={"done": data.get("done")} if "done" in data else {},
            )
        except (KeyError, TypeError) as exc:
            raise ProviderRequestError(
                "ollama returned an invalid chat response"
            ) from exc

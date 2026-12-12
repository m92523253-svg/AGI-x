"""No-API-key Ollama model adapter for local or self-hosted AGI-XAT runs."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx


class OllamaFoundationModel:
    """Minimal FoundationModel-compatible client using Ollama's /api/generate."""

    provider = "ollama"
    supports_json_schema = True

    def __init__(
        self,
        model: str,
        base_url: str = "http://127.0.0.1:11434",
        timeout_seconds: float = 180.0,
    ):
        if not model or not model.strip():
            raise ValueError("OLLAMA model name is required")
        self.model = model.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = max(5.0, min(float(timeout_seconds), 600.0))

    async def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        temperature: float = 0.0,
        max_tokens: int = 2048,
        **kwargs: Any,
    ):
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "format": kwargs.pop("format", "json"),
            "options": {
                "temperature": temperature,
                "num_predict": max(1, min(int(max_tokens), 8192)),
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
        return SimpleNamespace(
            text=str(data.get("response", "")),
            usage={
                "input": int(data.get("prompt_eval_count", 0)),
                "output": int(data.get("eval_count", 0)),
            },
            provider=self.provider,
            model=str(data.get("model", self.model)),
            raw=data,
        )

    async def embed(self, texts: list[str], **kwargs: Any):
        raise NotImplementedError("AGI-XAT baseline adapter does not require embeddings")

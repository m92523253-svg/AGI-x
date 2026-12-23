"""Provider-independent OpenAI-compatible inference clients for PROMETHEUS RSI.

Role endpoints are configured independently:
  RSI_RESEARCH_ENDPOINT / RSI_RESEARCH_MODEL / RSI_RESEARCH_API_KEY
  RSI_CODER_ENDPOINT   / RSI_CODER_MODEL   / RSI_CODER_API_KEY

The module deliberately does not provision infrastructure or silently fall back
from a configured remote endpoint to a different model.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any


class ModelConfigurationError(RuntimeError):
    """Raised when a model role is only partially configured."""


class OpenAICompatibleClient:
    def __init__(
        self,
        endpoint: str,
        model: str,
        api_key: str = "",
        temperature: float = 0.15,
        timeout: float = 240.0,
        retries: int = 3,
        max_tokens: int = 8192,
    ) -> None:
        self.endpoint = self._normalize_endpoint(endpoint)
        self.model = model
        self.api_key = api_key
        self.temperature = temperature
        self.timeout = max(5.0, float(timeout))
        self.retries = max(1, min(int(retries), 5))
        self.max_tokens = max(256, min(int(max_tokens), 32768))

    @staticmethod
    def _normalize_endpoint(endpoint: str) -> str:
        value = endpoint.strip().rstrip("/")
        if not value.startswith(("http://", "https://")):
            raise ModelConfigurationError("Model endpoint must use HTTP or HTTPS.")
        if value.endswith("/chat/completions"):
            return value
        if value.endswith("/v1"):
            return value + "/chat/completions"
        return value + "/v1/chat/completions"

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt + "\nReturn only one valid JSON object."},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body = json.loads(response.read().decode("utf-8"))
                content = body["choices"][0]["message"]["content"]
                if isinstance(content, list):
                    content = "".join(
                        part.get("text", "") for part in content if isinstance(part, dict)
                    )
                if not isinstance(content, str) or not content.strip():
                    raise ValueError("Provider returned empty or unsupported message content.")
                return self.extract_json(content)
            except urllib.error.HTTPError as exc:
                transient = exc.code == 429 or 500 <= exc.code < 600
                if not transient or attempt + 1 >= self.retries:
                    detail = exc.read().decode("utf-8", errors="replace")[:1000]
                    raise RuntimeError(
                        f"{self.model} provider returned HTTP {exc.code}: {detail}"
                    ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt + 1 >= self.retries:
                    raise RuntimeError(
                        f"{self.model} inference failed after {self.retries} attempts: {exc}"
                    ) from exc
            except (KeyError, IndexError, TypeError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise RuntimeError(f"{self.model} returned an invalid chat-completions response: {exc}") from exc
            time.sleep(min(2 ** attempt, 8))
        raise RuntimeError(f"{self.model} inference exhausted its retry budget.")

    @staticmethod
    def extract_json(raw: str) -> dict[str, Any]:
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].strip().lower() in {"```", "```json"}:
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            if start < 0:
                raise ValueError("No JSON object found in model output.")
            depth = 0
            quoted = False
            escaped = False
            end = None
            for index in range(start, len(text)):
                char = text[index]
                if quoted:
                    if escaped:
                        escaped = False
                    elif char == "\\":
                        escaped = True
                    elif char == '"':
                        quoted = False
                    continue
                if char == '"':
                    quoted = True
                elif char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        end = index + 1
                        break
            if end is None:
                raise ValueError("Model output contains an incomplete JSON object.")
            value = json.loads(text[start:end])
        if not isinstance(value, dict):
            raise ValueError("Model output must be a JSON object.")
        return value


def client_from_env(role: str, temperature: float = 0.15) -> OpenAICompatibleClient | None:
    """Return a configured role client, None if the role is entirely unset."""
    prefix = "RSI_" + role.upper()
    endpoint = os.getenv(prefix + "_ENDPOINT", "").strip()
    model = os.getenv(prefix + "_MODEL", "").strip()
    api_key = os.getenv(prefix + "_API_KEY", os.getenv("RSI_API_KEY", ""))
    if not endpoint and not model:
        return None
    if not endpoint or not model:
        raise ModelConfigurationError(
            f"{prefix}_ENDPOINT and {prefix}_MODEL must be configured together."
        )
    return OpenAICompatibleClient(
        endpoint=endpoint,
        model=model,
        api_key=api_key,
        temperature=temperature,
        timeout=float(os.getenv("RSI_MODEL_TIMEOUT", "240")),
        retries=int(os.getenv("RSI_MODEL_RETRIES", "3")),
        max_tokens=int(os.getenv("RSI_MAX_OUTPUT_TOKENS", "8192")),
    )

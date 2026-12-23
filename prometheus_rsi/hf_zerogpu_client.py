"""Gradio client adapter for the PROMETHEUS Hugging Face ZeroGPU worker.

This adapter deliberately does not pretend that a Gradio Space is an Ollama
server. The RSI engine must opt into this adapter explicitly.
"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from gradio_client import Client


class HuggingFaceZeroGPUClient:
    def __init__(self, space_id: str | None = None, token: str | None = None):
        self.space_id = space_id or os.getenv("HF_SPACE_ID", "")
        if not self.space_id:
            raise ValueError("HF_SPACE_ID must be set to owner/space-name.")
        self.token = token or os.getenv("HF_TOKEN")
        self.client = Client(
            self.space_id,
            hf_token=self.token,
            verbose=False,
        )

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        retries: int = 2,
    ) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(retries):
            try:
                raw = self.client.predict(
                    system_prompt,
                    user_prompt,
                    api_name="/generate_json",
                )
                if not isinstance(raw, str):
                    raise TypeError(f"Expected string response, received {type(raw).__name__}")
                candidate = raw.strip()
                try:
                    parsed = json.loads(candidate)
                except json.JSONDecodeError:
                    match = re.search(r"\\{.*\\}", candidate, re.DOTALL)
                    if not match:
                        raise ValueError("Worker response did not contain a JSON object.")
                    parsed = json.loads(match.group(0))
                if not isinstance(parsed, dict):
                    raise ValueError("Worker response JSON must be an object.")
                return parsed
            except Exception as exc:
                last_error = exc
                if attempt + 1 < retries:
                    time.sleep(2 ** attempt)
        raise RuntimeError(
            f"Hugging Face ZeroGPU inference failed after {retries} attempts: {last_error}"
        ) from last_error

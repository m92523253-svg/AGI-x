"""Provider-independent JSON chat client for local/open-weight inference backends."""
from __future__ import annotations
import json
import os
import urllib.error
import urllib.request
from typing import Any
from RSI_ENGINE import OllamaClient

class OpenAICompatibleClient:
    def __init__(self, model: str, base_url: str, api_key: str | None = None, timeout: float = 600):
        base=base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            self.endpoint=base
        elif base.endswith("/v1"):
            self.endpoint=base + "/chat/completions"
        else:
            self.endpoint=base + "/v1/chat/completions"
        self.model=model
        self.api_key=api_key
        self.timeout=timeout

    def _request(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers={"Content-Type":"application/json"}
        if self.api_key:
            headers["Authorization"]=f"Bearer {self.api_key}"
        request=urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(request,timeout=self.timeout) as response:
            result=json.loads(response.read().decode("utf-8"))
        if not isinstance(result,dict):
            raise ValueError("chat completion response must be a JSON object")
        return result

    def generate_json(self, system: str, prompt: str) -> dict[str, Any]:
        payload={
            "model":self.model,
            "messages":[{"role":"system","content":system},{"role":"user","content":prompt}],
            "temperature":0.1,
            "stream":False,
            "response_format":{"type":"json_object"},
        }
        try:
            response=self._request(payload)
        except urllib.error.HTTPError as exc:
            if exc.code not in (400,422):
                raise
            payload.pop("response_format",None)
            response=self._request(payload)
        try:
            content=response["choices"][0]["message"]["content"]
        except (KeyError,IndexError,TypeError) as exc:
            raise ValueError("chat completion omitted choices[0].message.content") from exc
        if not isinstance(content,str) or not content.strip():
            raise ValueError("chat completion content is empty")
        text=content.strip()
        if text.startswith("```"):
            text=text.split("\n",1)[-1].rsplit("```",1)[0].strip()
        try:
            parsed=json.loads(text)
        except json.JSONDecodeError:
            start,end=text.find("{"),text.rfind("}")
            if start < 0 or end <= start:
                raise ValueError("model response did not contain a JSON object")
            parsed=json.loads(text[start:end+1])
        if not isinstance(parsed,dict):
            raise ValueError("model response must be a JSON object")
        return parsed

def create_client(model: str, ollama_endpoint: str):
    provider=os.getenv("RSI_PROVIDER","ollama").strip().lower()
    if provider=="ollama":
        return OllamaClient(ollama_endpoint,model,temperature=0.15,timeout=float(os.getenv("RSI_OLLAMA_TIMEOUT","600")))
    if provider in {"openai_compatible","openai-compatible","llama.cpp","llamacpp"}:
        base=os.getenv("RSI_API_BASE","http://127.0.0.1:8080/v1")
        api_key=os.getenv("RSI_API_KEY") or None
        timeout=float(os.getenv("RSI_API_TIMEOUT","600"))
        return OpenAICompatibleClient(model,base,api_key,timeout)
    raise ValueError(f"unsupported RSI_PROVIDER: {provider}")

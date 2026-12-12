"""Bridges AGI-XAT 2.x contracts into the pinned AGI-X runtime APIs."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

from .contracts import (
    MemoryKind, MemoryQuery, MemoryRecord, ModelMessage, ModelRequest, TokenBudget,
)


class RouterFoundationModel:
    """FoundationModel-compatible facade backed by the bounded 2.x ModelRouter."""

    supports_json_schema = True

    def __init__(self, router: Any, route: str = "reasoning") -> None:
        if not route.strip():
            raise ValueError("router route must be non-empty")
        self.router = router
        self.route = route
        self.provider = "model-router"
        self.model = route

    async def generate(
        self, prompt: str, *, system: str = "", temperature: float = 0.0,
        max_tokens: int = 2048, **kwargs: Any,
    ) -> SimpleNamespace:
        messages = []
        if system:
            messages.append(ModelMessage(role="system", content=system))
        messages.append(ModelMessage(role="user", content=prompt))
        output_limit = max(1, int(max_tokens))
        request = ModelRequest(
            messages=messages,
            budget=TokenBudget(
                max_input_tokens=max(1, min(32768, max(1, len(prompt) // 3))),
                max_output_tokens=output_limit,
            ),
            response_schema=kwargs.get("format") if isinstance(kwargs.get("format"), dict) else None,
            metadata={"temperature": float(temperature), "route": self.route},
        )
        response = await self.router.complete(self.route, request)
        return SimpleNamespace(
            text=response.text,
            usage={
                "input": response.usage.input_tokens or max(1, len(prompt) // 4),
                "output": response.usage.output_tokens or max(1, len(response.text) // 4),
            },
            provider=response.provider_id,
            model=response.model_id,
            raw=response,
        )


class RuntimeMemoryFacade:
    """Expose MemoryStore through the add/retrieve shape expected by AGI-X Runtime."""

    def __init__(self, store: Any, namespace: str) -> None:
        self.store = store
        self.namespace = namespace

    async def add(self, item: Any) -> str:
        task_id = str(getattr(item, "task_id", "") or self.namespace)
        tags = list(getattr(item, "tags", []) or [])
        source = str(getattr(item, "source", "AGI-X runtime"))
        content = str(getattr(item, "content", ""))
        key = str(tags[0]) if tags else hashlib.sha256(content.encode()).hexdigest()
        record_id = hashlib.sha256(f"{task_id}:{key}".encode()).hexdigest()
        reliability = getattr(item, "reliability", None)
        importance = getattr(item, "importance", None)
        confidence = None
        if reliability is not None:
            confidence = max(0.0, min(1.0, float(reliability)))
        record = MemoryRecord(
            record_id=record_id,
            namespace=self.namespace,
            kind=MemoryKind.EPISODIC,
            content=content,
            provenance={"source": source, "task_id": task_id},
            created_at=datetime.now(timezone.utc),
            confidence=confidence,
            metadata={"tags": tags, "importance": importance},
        )
        return await self.store.put(record)

    async def retrieve(
        self, query: str, *, limit: int = 10, task_id: str | None = None,
        tags: list[str] | None = None, **kwargs: Any,
    ) -> list[Any]:
        records = await self.store.search(
            MemoryQuery(namespace=self.namespace, text="", limit=max(1, min(int(limit), 100)))
        )
        required_tags = set(tags or [])
        selected = [
            record for record in records
            if (task_id is None or record.provenance.get("task_id") == task_id)
            and required_tags.issubset(set(record.metadata.get("tags", [])))
            and (not query or query.casefold() in record.content.casefold()
                 or required_tags.intersection(set(record.metadata.get("tags", []))))
        ]
        return [SimpleNamespace(content=record.content, record_id=record.record_id) for record in selected[:limit]]

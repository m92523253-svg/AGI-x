# AGI-XAT 2.x — adapters milestone 1

**Status:** initial interchangeable model adapters and durable local memory adapter are implemented on the research branch; they are not integrated into the 0.2.1 runtime.

## Model providers

- `OpenAICompatibleProvider` implements Chat Completions-compatible HTTP APIs without provider SDK imports.
- `OllamaProvider` implements Ollama native `/api/chat` and `/api/tags`.
- Both implement the same `ModelProvider` protocol and normalize responses into `ModelResponse` / `ModelUsage`.
- HTTP and malformed JSON failures become `ProviderRequestError`.
- Injected HTTP clients remain caller-owned; internally created clients are closed with `aclose()`.

## Persistent memory

`SQLiteMemoryStore` implements `MemoryStore` using file-backed SQLite, WAL, namespace + record ID compound keys, provenance, confidence, metadata, timestamps and expiry. I/O runs in worker threads. Retrieval is namespace-scoped and supports kind, confidence, expiry, and bounded lexical substring filters.

This is a single-host durable adapter, not a distributed multi-writer store. Lexical substring matching is not vector or semantic retrieval. Namespace authorization and retention policy remain application responsibilities.

## Validation

Provider tests use `httpx.MockTransport`, without live credentials or external network. Memory tests cover restart survival, namespace isolation, filters, expiry, upsert and validation. The existing 0.2.1 runtime and benchmark branch are unchanged.

Next: shared adapter conformance suite, provider routing/failover, and memory backend alternatives.

# Frontier model configuration reference

Captured: 2026-12-16  
Purpose: preserve provider-documented settings for fair experiment design. This file is not a run record. It does not assert that either endpoint has been invoked.

## OpenAI GPT-6.3 Astra

Official model ID: `gpt-6.3-astra`  
Model documentation: https://developers.openai.com/api/docs/models/gpt-6.3-astra  
Announcement: https://openai.com/index/introducing-gpt-6-3-astra/

Documented properties:
- Reasoning effort values: `low`, `medium`, `high`, `xhigh`, `max`.
- Persistent reasoning mode: available; omit the fixed reasoning-effort setting when using persistent reasoning.
- Context window: 1,050,000 tokens.
- Maximum input: 922,000 tokens.
- Maximum output: 128,000 tokens.
- Supports text and images, with direct audio input and video understanding through documented Responses API capabilities.
- Fast mode is available; it changes speed and pricing.
- Model page lists knowledge cutoff May 18, 2026.

Not assumed:
- Temperature or top-p support/value is not copied into a run record unless verified from the actual API request and current API reference.
- Actual snapshot identifier, provider-side routing, sampling defaults, hidden system prompts, and internal scaffolding must not be invented.
- Persistent mode and ordinary fixed-effort runs are separate conditions and must be labelled separately.

## Anthropic Claude Fable 5.2

Official model ID: `claude-fable-5-2`  
Model documentation: https://platform.claude.com/docs/en/models/fable-5-2/overview  
Announcement: https://www.anthropic.com/claude/fable

Documented properties:
- Context window: 1,000,000 tokens.
- Maximum output: 128,000 tokens.
- Adaptive thinking is always on.
- Effort parameter controls thinking depth; documented default is `high`.
- Omit `temperature`, `top_p`, and `top_k` for this model; the provider documentation says these settings return HTTP 400.
- Input modalities: text and images; output: text.
- Default data retention for safety monitoring is 30 days, subject to documented enterprise safeguards and contractual arrangements.
- Released November 9, 2026.

Not assumed:
- Do not claim a controllable temperature or sampling setting.
- Do not infer hidden system prompts, exact internal agent scaffolding, or snapshot IDs.
- Adaptive thinking cannot be disabled; effort must be recorded as requested.

## Configuration capture rules

Every actual run must record:
- exact API model identifier and any returned snapshot/version;
- provider, endpoint family, API version, and SDK version;
- requested reasoning/effort mode and whether persistent reasoning was used;
- temperature/top-p/top-k only if accepted and exposed;
- context and output limits actually set by the client;
- system/developer prompt hashes and prompt-template version;
- tool definitions, tool permissions, and tool execution environment;
- memory condition, namespace, retrieval budget, and promotion state;
- token, wall-time, tool-call, CPU, memory, and cost budgets;
- retries, timeouts, and all request/response IDs that are safe to retain;
- raw outputs and hashes.

When a setting is unavailable or provider-controlled, store `null` with an explanatory note. Do not fill it with a presumed default.

## Fair comparison boundary

A native model comparison and an orchestration comparison answer different questions. If one provider exposes persistent reasoning, subagents, native video, or proprietary tool scaffolding and the other does not expose an equivalent interface, record the asymmetry and either:
1. compare the native products with an explicit capability envelope; or
2. construct a constrained common-denominator condition and label it as such.

Do not claim a base-model advantage from a full-system or tool-scaffolded result.

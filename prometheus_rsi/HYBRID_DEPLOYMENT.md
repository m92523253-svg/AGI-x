# PROMETHEUS hybrid RSI inference

This branch supports separate research and coding model roles through OpenAI-compatible chat-completions endpoints. It does not create or pay for GPU infrastructure.

## Model roles

| Role | Default model | Responsibility |
| --- | --- | --- |
| Research | `Qwen/Qwen3.8-27B` | Hypothesis framing, adversarial critique and research judgement |
| Coder | `Qwen/Qwen3-Coder-Next` | Patch generation and implementation |

The two roles can use different endpoints and credentials. The code fails closed if only one of endpoint/model is configured for a role, or if only one role is configured. Legacy Ollama remains available only when neither remote role is configured.

## GitHub Actions configuration

Create repository Actions secrets:

- `RSI_RESEARCH_ENDPOINT`: OpenAI-compatible endpoint base URL or `/v1/chat/completions` URL.
- `RSI_RESEARCH_API_KEY`: optional provider key.
- `RSI_CODER_ENDPOINT`: coding model endpoint.
- `RSI_CODER_API_KEY`: optional provider key.

Create repository Actions variables:

- `RSI_RESEARCH_MODEL`: defaults to `Qwen/Qwen3.8-27B`.
- `RSI_CODER_MODEL`: defaults to `Qwen/Qwen3-Coder-Next`.
- `RSI_CANDIDATE_BRANCH`: defaults to `rsi/hybrid-model-routing`.

Never commit API keys. Endpoint secrets must point to an actually provisioned inference service. A Hugging Face model repository URL is not an inference endpoint.

## Bounded continuous run

The workflow runs at most 24 RSI cycles and at most 19,800 seconds (5.5 hours), with a 300-second idle interval between cycles and a stop after three consecutive failures. Each inference request has a 240-second timeout, at most three attempts and an 8,192-token output cap. The workflow itself has a six-hour timeout.

Candidate tests run in a Docker container with no network, read-only source mount, dropped Linux capabilities, a non-root user, 3 GiB memory, 2 CPU limit and a process cap. Candidate changes are pushed only to the configured candidate branch; this workflow never merges to `main` or deploys production.

## Local configuration

Set the same role environment variables, then run:

```bash
python -m prometheus_rsi.engine --repo . --state-dir .rsi-state
```

For a bounded continuous session:

```bash
python -m prometheus_rsi.supervisor --repo . --state-dir .rsi-state --max-cycles 24 --max-runtime-seconds 19800 --idle-seconds 300 --max-consecutive-errors 3
```

A model-generated critique is not independent verification. Only reproducible tests and separately controlled verification evidence can justify promotion.

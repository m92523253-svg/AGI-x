# PROMETHEUS continuous RSI deployment status

Updated: 2026-12-23

## Implemented execution path

- Repository: `m92523253-svg/AGI-x`
- Candidate branch: `rsi/prometheus-autonomy`
- Supervisor: `prometheus_rsi/supervisor.py`
- Workflow: `.github/workflows/prometheus-rsi.yml`
- Local inference model: `qwen2.5-coder:7b` through Ollama
- Test execution: Docker sandbox, network disabled, read-only source snapshot, non-root UID, dropped capabilities, resource limits
- Candidate changes are pushed only to the candidate branch; no merge or production deployment occurs.

## Continuous-session behavior

Each GitHub Actions session:
1. Restores the previous RSI state cache.
2. Starts Ollama and builds the isolated test image.
3. Runs up to 50 RSI cycles or 19,800 seconds (5.5 hours), whichever comes first.
4. Before every proposal, checks the immutable baseline regression suite.
5. Refreshes the candidate branch from origin before the next cycle.
6. Archives one JSON record per cycle plus a supervisor summary and SQLite memory.
7. Saves state to the Actions cache and uploads evidence as an artifact.

The workflow is scheduled every six hours, with manual dispatch available. This creates repeated long-running sessions, not one permanently running process. It leaves setup/recovery time between sessions and is subject to GitHub Actions availability, scheduling and usage policies.

## Infrastructure audit

### GitHub Actions
The repository is public. The current execution target is an ephemeral standard Ubuntu CPU runner. It is not a dedicated GPU server, does not provide a persistent machine, and does not guarantee uninterrupted execution. Public-repository standard runner usage is the available no-new-purchase compute path.

### Render
The connected workspace contains `agix-rsi-backend` and `agi-xat-prometheus-api`. Both inspected services are on the Free plan. The RSI backend is a free web service in Singapore; the PROMETHEUS API is also a free web service in Singapore. These are not dedicated GPU inference servers or persistent background workers. Do not move the RSI model workload onto them without a separately verified suitable plan.

### Railway
The connected Railway workspace is on the trial plan, has no projects, reports $5 credit balance, and has a hard limit of five agent units. It is not an unlimited free compute entitlement. No Railway project or service was created.

## Evidence and limitations

The first completed RSI run (GitHub Actions run `51263403875`) successfully started Ollama, built the sandbox and completed one cycle. The model returned `no_patch`; no improvement commit was accepted in that run.

The continuous supervisor and workflow changes are committed separately. Their first execution is tracked by GitHub Actions run `51264891865`. Do not claim the new supervisor has passed until this run has completed and its logs/artifacts have been inspected.

The same local model proposes and critiques patches. Its critique is a veto layer, not independent verification. The baseline and candidate tests are necessary gates, not proof of correctness. Candidate changes remain experimental and require independent review before promotion.

## Current infrastructure blocker

No connected account currently demonstrates an eligible free, persistent GPU server. The connected Render resources are Free web services; Railway is a limited trial workspace. The no-purchase fallback is the public GitHub Actions CPU runner. A persistent GPU host requires a separately identified provider entitlement or explicit approval of a paid configuration.

# `agix_xat` — AGI-XAT runtime package

This package implements the AGI-XAT experimental evaluation and research runtime. It is an evaluation harness and bounded agent runtime integration, not a proof of AGI.

## Main modules

- `models.py`, `tasks.py`, `experimental_tasks.py`, `kernel.py`: task, domain, run, response, budget, and evaluator-facing contracts.
- `adapter.py`, `ollama_adapter.py`, `runtime_adapter.py`: provider-independent adapter boundaries and the pinned AGI-X runtime integration.
- `runner.py`: task execution, attempt recording, scoring, and resource-bound enforcement.
- `api.py`, `service.py`, `cli.py`: HTTP, service, and command-line entry points.
- `jobs.py`, `campaign_worker.py`: bounded background jobs and persistent research-campaign execution.
- `storage.py`: run, attempt, job, hypothesis, campaign, and audit persistence.
- `research.py`, `research_design.py`: hypotheses, experiment design, and bounded research campaign orchestration.
- `learning.py`, `strategy_verification.py`, `tournament.py`: controlled strategy evaluation, independent replay gates, and competing-strategy selection.
- `transfer.py`: holdout and cross-context/model transfer experiments.
- `metacognition.py`: measured capability/uncertainty assessment and next-objective recommendations.
- `generalization.py`: polynomial induction/generalization task construction and evaluator logic.
- `v2/`: versioned contracts, persistent memory, provider routing, integrity and recovery.

## Safety and evidence requirements

- Model output and retrieved memories are untrusted data.
- Use registered, allowlisted tools and explicit budgets.
- Keep failed, invalid, partial, and timed-out attempts visible.
- Never promote a memory or strategy based on retrieval alone.
- Independent replay must reconstruct the task and evaluator result; do not trust stored aggregate scores.
- Preserve the frozen 0.2.1 benchmark and raw artifacts.
- Do not report passing tests as evidence of general intelligence.

## Validation

From the repository root, install the project/test dependencies and run:

```bash
python -m pip install -e ".[dev,postgres]"
python -m compileall -q agix_xat scripts
python -m unittest xat_tests.test_agix_xat -v
python -m pytest -q tests/ xat_tests/
```

The complete CI command and the pinned Stage 8.14.4.7 runtime prerequisite are documented in [AGENTS.md](../AGENTS.md) and [the workflow guide](../.github/workflows/README.md). Live-model experiments are separate from deterministic tests and require an explicitly configured Ollama/model environment.

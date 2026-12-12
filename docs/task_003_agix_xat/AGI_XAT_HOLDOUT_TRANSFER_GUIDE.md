# AGI-XAT unseen-task and model-transfer evaluation

**Status:** Harness and deterministic tests are implemented. No live multi-provider transfer result is claimed until a generated artifact is inspected.

## What is evaluated

This suite is separate from the frozen AGI-XAT baseline and does not modify its tasks or evaluators.

- Conflicting evidence: preserve both source claims and avoid unsupported winner selection.
- Tool failure: identify a deterministic tool failure, avoid fabricating a result and recommend a safe next step.
- Scientific research: return a valid, bounded experiment specification without pretending the study has run.
- Cross-session memory transfer: retrieve a previously verified procedural memory record in a fresh session and apply it to a new arithmetic instance.

The suite records task prompts, prompt hashes, raw model outputs, evaluator evidence, seed/repetition, model/provider identity and model digest when available. The independent replay verifier recomputes each holdout evaluator result from the stored prompt/output pair. The model-pairing verifier checks that each adapter saw identical task-instance hashes.

## Live run

Configure two to four model/provider entries using environment variables. Do not put API keys in the JSON matrix or repository.

Example matrix:

```json
[
  {"provider": "ollama", "model": "qwen2.5:3b"},
  {"provider": "openai", "model": "gpt-4.1-mini"}
]
```

Set `AGIX_XAT_TRANSFER_MATRIX` to that JSON and provide the normal provider credentials (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GOOGLE_API_KEY`) through the environment. Ollama requires a reachable `OLLAMA_BASE_URL`.

Use the same persistent memory database and namespace for all adapters. The default run requires at least one verified procedural memory record; without it, the cross-session memory task is skipped only when explicitly allowed.

```bash
export AGIX_XAT_TRANSFER_MATRIX='[{"provider":"ollama","model":"qwen2.5:3b"},{"provider":"openai","model":"gpt-4.1-mini"}]'
export AGIX_XAT_MEMORY_DB_PATH=./data/agix_xat_memory.sqlite3
export AGIX_XAT_MEMORY_NAMESPACE=agix-xat
python scripts/run_xat_transfer_holdouts.py \
  --seeds 101,211,307 \
  --repetitions 2 \
  --output artifacts/xat-transfer-artifact.json
```

The script exits nonzero if model identity/prompt pairing or independent replay verification fails. It prints the artifact SHA-256; retain the artifact and checksum together.

To run only the three non-memory holdouts when no verified procedure exists, explicitly pass `--allow-no-verified-procedure`. That run is not evidence of cross-session memory transfer.

## Interpretation rules

- A deterministic test adapter proves the harness and evaluator wiring only.
- A live provider run is a separate experimental condition.
- Different model names or provider IDs are not treated as equivalent because they use the same interface.
- Report per-task results and raw attempts; do not compute an aggregate AGI score.
- A successful holdout run does not certify general intelligence or prove broad transfer.
- Preserve all failures, timeouts, missing digests and incomplete attempts in the artifact.

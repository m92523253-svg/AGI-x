# PROMETHEUS RSI autonomous development lane

This lane extends the original `RSI_ENGINE.py` into repository-level recursive
self-improvement. It is an experimental development system, not a claim of AGI.

## Operating cycle

Each scheduled GitHub-hosted runner performs exactly one bounded cycle:

1. Restore the prior RSI SQLite memory from the Actions cache.
2. Start local Ollama inference with `qwen2.5-coder:7b`.
3. Run the existing baseline regression suite in a Docker sandbox.
4. Ask the RSI engine to identify one high-value repository defect and produce
   a unified diff.
5. Reject patches outside the source allowlist.
6. Apply the patch in a detached Git worktree.
7. Run the same regression suite in a network-disabled, read-only Docker
   container with resource limits and dropped Linux capabilities.
8. Ask the model to perform an adversarial critique. This is a model-based
   veto layer, not independent verification.
9. Push an accepted candidate commit only to
   `rsi/prometheus-autonomy`.
10. Save cycle evidence and persistent RSI memory.

The next scheduled cycle starts from the latest candidate-branch head, reviews
the prior history, and searches for another flaw. An objective being declared
achieved does not stop the scheduled process.

## Safety and promotion rules

- The immutable AGI-XAT baseline is not a target branch and is not modified.
- The RSI lane never pushes to `main`, merges a pull request, deploys a
  candidate, changes secrets, or updates the public website.
- Automated patches may change only `RSI_ENGINE.py`, `async_jobs.py`, and
  `prometheus_engine/app.py`. The regression tests are read-only inputs to
  the model and cannot be changed by the candidate patch.
- Baseline tests must pass before candidate evaluation begins.
- Candidate tests must pass before the model-based critique.
- A rejected patch is not committed. A passing test suite alone is not proof
  of correctness.
- The same local model proposes and critiques changes. That critique is not
  independent and must never be represented as an independent verifier.
- No credentials are supplied to the model or mounted into the candidate
  sandbox.
- Model inference runs on a GitHub-hosted CPU runner; it is not a dedicated GPU
  server or an always-on machine.
- RSI memory uses the GitHub Actions cache. Cache retention is not equivalent
  to a durable database backup; periodic exports are required for long-term
  archival.

## Current execution limits

- One RSI cycle per scheduled workflow run.
- Scheduled every six hours; the workflow also supports manual dispatch.
- Qwen 2.5 Coder 7B is downloaded to the runner and cached between runs.
- Candidate tests run offline inside Docker; image dependency installation
  happens during the image build.
- The initial allowlist deliberately excludes tests, workflow files,
  deployment configuration, and the immutable benchmark baseline.
- A candidate branch commit is evidence of a proposed improvement only.
  Human review and independent acceptance are still required before merge.

## First-cycle evidence

The first hosted cycle is initiated by the workflow added to the default
branch. Its run result and uploaded artifact are the authority for whether
Ollama boot, sandbox build, baseline tests, candidate tests, critique and
candidate push actually succeeded. Do not infer success from a queued or
running workflow.

## Next hardening targets

1. Add an independent critic model or separately operated verifier.
2. Add deterministic patch-size, AST and secret-scanning gates.
3. Add mutation testing and regression tests that cannot be weakened by the
   candidate.
4. Add an immutable, content-addressed cycle ledger outside the Actions cache.
5. Add cross-model holdout evaluation before any candidate is promoted.
6. Add recovery for interrupted cycles and a strict maximum compute budget.

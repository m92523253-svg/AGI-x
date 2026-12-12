# Live verified learning and cross-model transfer trigger

This file triggers the dedicated end-to-end workflow on the feature branch.

The workflow:
1. Runs a live paired strategy experiment against the unchanged frozen autonomy task using Ollama `qwen2.5:3b`.
2. Requires complete raw baseline/candidate attempts, immutable attempt-level model digests, strict improvement, repeat stability, no paired regressions, full candidate success and independent frozen-evaluator replay before procedural memory promotion.
3. Reopens the same SQLite memory store in fresh runtime/model sessions.
4. Tests the verified procedure against the same unseen holdout instances using `qwen2.5:3b` and `qwen2.5:1.5b`.
5. Requires the cross-session memory task to be present and successful for every seed/repetition on both models.

If the live strategy experiment does not pass independent promotion, the transfer step is intentionally skipped and the raw promotion evidence is still uploaded. No manual or test-fixture strategy is substituted for a failed live promotion.

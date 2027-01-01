# AGI-XAT 2.0 — 2027-01-01 Stage 0 CI and live artifact audit

## Repository state
- Repository: `m92523253-svg/AGI-x`
- Active experimental branch: `research/agix-xat-generalization-v1.2`
- CI source commit: `42c48e21bfbe99869452ed5ec3a61fd3a4510f29`
- Corrective commit removed the duplicate test definition; no assertions were weakened.
- Documentation-only prior checkpoint: `586ed4faf0e95efb57e632cecdfd0b171e6eac6c`.
- PR #9: open, draft, unmerged.
- Frozen baseline branch and historical 1.1.0 evaluator: not modified.
- No deployment, publication, merge, or Render action.

## CI result — run 52974706757
- Test job `164018987877`: SUCCESS.
- Ruff: all checks passed.
- Pytest: **326 passed, 33 warnings in 16.21s**.
- Python compilation: passed.
- Live polynomial job `164019672183`: workflow job SUCCESS; this means the runner completed and uploaded evidence, not that the model solved the task.
- Run: https://github.com/m92523253-svg/AGI-x/actions/runs/52974706757

## Live polynomial baseline artifact
- Artifact ID: `18333693226`
- Artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/52974706757/artifacts/18333693226
- ZIP size: 21,786 bytes.
- ZIP SHA-256: `49e48b1bbbff5f3b39eed44cda469d6eb7772499e6a52113d254c1ce70bc6417`
- Raw JSON SHA-256: `ddc8950c40534019e956c613f34992c584fddf091ae3dda38702c31dd55db187`
- Raw JSON sidecar matches the raw JSON digest.
- Replay JSON SHA-256: `84e6cfbcd28e775019b7ea3a72cacc055651dee38cf14ace78f9e8ffdeaa842d`
- SQLite SHA-256: `3af62fab3198333b3264c9e03c9e999e94e012e3c27ace46a3bc1b7368ab24fb`
- Ollama log SHA-256: `c96a0da84f2a2be08f36d9313f3912288909b41352c38459fa5fbf0ae91ae03f`

## Six-attempt outcome
- Task: `XAT-02-POLYNOMIAL-INDUCTION-001`, version `1.2.1`.
- Evaluator: `polynomial-exact-and-heldout-v1`.
- Model: `qwen2.5:3b`; provider: `ollama`.
- Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
- Seeds: 101, 211, 307; two repetitions each.
- Attempts: 6; strict successes: **0/6**; mean score: **0.0**.
- Three attempts timed out with `wall_time_budget_exceeded`; three returned expressions but matched zero training examples.
- All six attempts have memory reads 0.
- Stored `repeat_stability: true` means the binary outcome was consistently failure across repetitions; it is not successful stability.
- Independent replay: passed; six attempts replayed; zero replay errors; replayed mean 0.0; strict successes 0.
- Raw responses, prompts, seeds, model digest, evaluator ID, instance hashes and turn evidence are retained in the ZIP.

## Interpretation and limitations
The live job succeeded operationally, but model reasoning did not. This is a negative baseline, not a learning experiment. Runtime timeouts are distinguished from the three completed but mathematically incorrect responses. Replay establishes consistency with the current artifact and checker, not authenticity against a fully coordinated rewrite. The artifact is not independently signed by an external trust authority.

## Stage status
| Area | Status | Decision |
|---|---|---|
| Corrected CI and regression suite | TESTED, NOT EXPERIMENTALLY VALIDATED | 326 tests and Ruff passed on this commit |
| Artifact replay | TESTED, NOT EXPERIMENTALLY VALIDATED | Six attempts replayed without errors |
| External provenance authenticity | IN PROGRESS | No independent protected signature/attestation |
| Stage 0 evidence integrity | IN PROGRESS | Replay consistency is not authenticity |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | 0/6 strict successes; three runtime timeouts |
| Persistent learning | NOT STARTED | No valid paired treatment/control procedure |
| Cross-model transfer | NOT STARTED | No receiving-model comparison |
| Overall acceptance | NOT ACCEPTED | No capability or learning promotion justified |

## Next concrete task
Add fault-injection tests against the independent replay verifier for raw-response replacement with recomputed local checksums, duplicate and missing attempts, and aggregate-score tampering. Require independent expected attempt IDs/counts and externally bound artifact/source identity. Keep baseline and historical task 1.1.0 unchanged. Do not preregister learning until these verifier controls are independently tested.

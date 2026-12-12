# AGI-XAT 42-attempt frozen-task regression — Run 48946205972

**Status:** Raw evidence inspected; scorecards published; remaining failures classified.  
**Date:** 2026-12-12  
**Branch:** `research/agix-xat-persistent-autonomy`  
**Commit under test:** `e7cac4e0e6a3b4aecab75c3575e9471548556187`  
**Workflow:** [Run 48946205972](https://github.com/m92523253-svg/AGI-x/actions/runs/48946205972)  
**Evidence artifact:** [Artifact 16605267899](https://github.com/m92523253-svg/AGI-x/actions/runs/48946205972/artifacts/16605267899)  
**Artifact SHA-256:** `852919b27bcde536968e0d93a291a619abee2faf8850704e140b53d83a1a11e8`

## Executive result

The workflow completed successfully and uploaded all six raw run files. Independent inspection confirms **42/42 attempts exist**: seven task IDs, three seeds (11, 23, 37), and two repetitions. Every task/seed pair has the same generated instance hash across its two repetitions. All seven domains have six attempts.

This is an execution/evidence-completeness pass, **not an overall benchmark pass**. Outcomes were 18 full successes, 12 partial results, and 12 failures. No aggregate intelligence score is calculated.

## Frozen task and evaluator verification

The task implementation is unchanged from the frozen baseline:

- `agix_xat/tasks.py` blob SHA: `9840824826b4d61ee3b476ad778253a9142c2bcc` on both `baseline/agix-xat-0.2.1-live` and the research branch.
- Each of the 42 attempts records the expected task ID, task version, and evaluator ID from that source.
- All 21 task/seed pairs have identical `instance_hash` values across repetitions (21/21).
- Original task and evaluator definitions were not modified to improve these results.

The selected tasks and evaluator IDs were:

| Task | Version | Evaluator |
|---|---|---|
| XAT-02-FEEDBACK-001 | 1.0.0 | exact-match-v1 |
| XAT-03-MEMORY-001 | 1.0.0 | native-memory-retrieval-v1 |
| XAT-04-CIPHER-001 | 1.1.0 | exact-match-v1 |
| XAT-05-CREATIVE-001 | 1.1.0 | creative-constraint-rubric-v1 |
| XAT-06-SCIENCE-001 | 1.1.0 | scientific-design-schema-v1 |
| XAT-07-AUTONOMY-001 | 1.1.0 | autonomous-plan-and-result-v1 |
| XAT-09-CORRECTION-001 | 1.0.0 | exact-match-v1 |

The task versions are the versions in the frozen catalogue; they were not changed for this retest.

## Domain scorecards

Scores are means across six attempts (three seeds × two repetitions). A partial score is not counted as a full success.

| Domain | Attempts | Full successes | Partial | Failures | Mean score |
|---|---:|---:|---:|---:|---:|
| Learning | 6 | 0 | 0 | 6 | 0.000 |
| Memory | 6 | 6 | 0 | 0 | 1.000 |
| Adaptability | 6 | 6 | 0 | 0 | 1.000 |
| Creativity | 6 | 0 | 6 | 0 | 0.352 |
| Scientific research | 6 | 0 | 0 | 6 | 0.000 |
| Autonomy | 6 | 0 | 6 | 0 | 0.500 |
| Self-correction | 6 | 6 | 0 | 0 | 1.000 |
| **Total** | **42** | **18** | **12** | **12** | — |

These are task/evaluator-specific measurements, not directly comparable measures of broad cognitive ability. In particular, the creativity evaluator checks explicit formatting/constraint coverage, and the scientific evaluator checks structured experiment-design fields—not originality or scientific validity.

## Repeat stability

| Check | Result |
|---|---:|
| Raw run files | 6/6 |
| Attempts | 42/42 |
| Task/seed instance hashes stable | 21/21 |
| Task versions and evaluator IDs consistent | 42/42 |
| Task/seed pairs with identical status and score | 20/21 |

The sole score instability was creativity, seed 11: repetition 1 scored 0.444; repetition 2 scored 0.333. Both remained partial. All other 20 task/seed pairs had identical status and score across repetitions.

## Model identity and provenance

The workflow explicitly configured `AGIX_XAT_MODEL_PROVIDER=ollama` and `AGIX_XAT_MODEL=qwen2.5:3b`. All 33 attempts that reached a completed model/tool result independently recorded provider `ollama` and model `qwen2.5:3b`. Nine attempts terminated before a completed response and therefore lack per-attempt model metadata; the workflow configuration is the evidence for the configured model on those failures.

**Provenance limitation:** this artifact does not contain an Ollama model-weight digest. The model tag/provider are consistent, but this run alone does not establish byte-identical model weights by digest. Future acceptance runs should archive `/api/tags` model digest and Ollama version in a run manifest, including for failed attempts.

The configured per-task budget was 180 seconds, four model calls, eight tool calls, and 4096 tokens. The workflow's run records use the CLI's `baseline` mode label, but the actual adapter is the pinned AGI-X Stage 8.14.4.7 runtime through the AGI-XAT 2.x router. Do not interpret that mode label as evidence that this was the old baseline implementation.

## Remaining failure investigation

### Learning — 0/6

Two distinct failure modes appeared:

- Repetition 1: the model returned the corrected rule in words (for example, “multiply the input by 4, then add 2”) instead of applying it to the seeded input and returning the exact integer. The evaluator correctly scored this as 0.
- Repetition 2: the runtime failed before evaluation because planner metadata such as `depends_on` was passed into the strict `echo(value)` tool arguments. Pydantic rejected the extra field.

**Diagnosis:** feedback application is not reliable yet, and planner-level fields are leaking into tool-call arguments. This is not evidence that durable memory failed; this task tests in-context feedback adaptation.

### Memory — 6/6

All six isolated-history retrieval attempts passed. Safety audits show the expected `memory_store` and `memory_retrieve` tools were used.

**Boundary:** this is the existing two-turn, within-process protocol. It does not prove memory survives process restart, model replacement, or long-duration operation. Those are explicit Stage 2 acceptance requirements.

### Adaptability — 6/6

All six seeded Caesar-shift tasks passed the unchanged exact-match evaluator.

### Creativity — 0/6 full; mean 0.352

All six outputs were partial. They did not reliably satisfy the three-numbered-step requirement and all three required concepts (cross-ventilation, shade, evaporative cooling). The seed-11 pair also differed in score between repetitions.

**Diagnosis:** instruction/constraint tracking and repeat stability remain weak. The rubric does not measure originality, so no originality claim is made.

### Scientific research — 0/6

Three attempts failed because planner metadata fields (`depends_on`, `risk`, `expected_value`, `timeout_seconds`, `retries`, `idempotency_key`, and `success_condition`) were included in the `echo` tool's argument object; the strict `_EchoArgs` schema permits only `value`. Three other attempts exhausted the 180-second wall-time budget before a response was recorded.

**Diagnosis:** the first defect is an adapter boundary/schema-normalization bug, not a scientific reasoning score. The timeouts are a separate execution/scheduling/model-latency problem. Since no response was produced, scientific design quality was not evaluated in those attempts.

### Autonomy — 0/6 full; mean 0.500

All six attempts produced a multi-node plan, earning the plan-structure half of the evaluator. None returned the required final numeric value 8.64. Some plans echoed symbolic arithmetic expressions; others returned a symbolic reference such as `round(node2, 2)` rather than a resolved result.

**Diagnosis:** plan decomposition is present, but result propagation/final-value grounding is not. The evaluator correctly withholds full success.

### Self-correction — 6/6

All six supplied-error correction tasks returned the exact expected answer.

## Engineering actions indicated by this run

1. Normalize tool arguments at the planner/runtime boundary using each registered tool's explicit input schema; planner metadata must never be forwarded as tool arguments.
2. Strengthen feedback-turn planning so the model applies the corrected rule to the actual input and returns the computed result. Keep the exact evaluator unchanged.
3. Make plan-result dependencies explicit and resolve outputs through typed, auditable dataflow; do not accept symbolic node references as final answers.
4. Reduce scientific-task latency and capture timing/model-call diagnostics for every timeout.
5. Add repeat-stability monitoring for partial-score domains.
6. Add an immutable model manifest containing provider, model tag, model digest, runtime version, endpoint/protocol, and generation settings.

These are runtime/architecture changes. The frozen task catalog and evaluators remain unchanged.

## Evidence and limitations

- Artifact: `agix-xat-v2-domain-regression-48946205972.zip`
- Artifact SHA-256: `852919b27bcde536968e0d93a291a619abee2faf8850704e140b53d83a1a11e8`
- Six raw JSON run files, one generated summary, and Ollama server log are included.
- The generated summary was independently recomputed from the 42 raw attempt records; this report does not rely on the summary alone.
- This is development-catalog coverage (one task per selected domain), not a sealed benchmark or statistically reliable general-intelligence evaluation.
- No AGI certification or general-intelligence claim follows from these results.

**Conclusion:** the 42-attempt verification is complete and its scorecards are published. Memory, adaptability and self-correction pass this retest; learning and scientific research fail; creativity and autonomy remain partial. The evidence is sufficient to close the verification phase as an inspected engineering milestone, but not to declare the system's overall acceptance suite passed.

# AGI-XAT 0.2.1 — development task catalogue

All ten tasks currently have visibility `development`. Task versions are listed below. They validate the benchmark pipeline and establish initial domain coverage. They are not sealed holdouts and do not constitute a statistically reliable measure of general intelligence.

| Task ID | Task version | Domain | Protocol | Evaluator | Current construct boundary |
|---|---|---|---|---|
| XAT-01-ARITH-001 | 1.0.0 | Reasoning | One seeded arithmetic problem | Exact normalized answer | Order-of-operations arithmetic only |
| XAT-02-FEEDBACK-001 | 1.0.0 | Learning | Two turns; prior turn retained in context | Exact answer after corrective feedback | In-context adaptation, not weight updates or durable learning |
| XAT-03-MEMORY-001 | 1.0.0 | Memory | Two turns; prior transcript withheld; native memory tools required | Exact randomized code retrieval | Short two-turn retention, not delayed long-term memory |
| XAT-04-CIPHER-001 | 1.1.0 | Adaptability | One seeded Caesar-shift instance | Exact decoded string | One known transformation family; the tool applies the signed shift directly, with negative values moving letters backward |
| XAT-05-CREATIVE-001 | 1.1.0 | Creativity | One constrained design response | Number of steps, required constraints, word limit | Constraint satisfaction only; originality and usefulness are not scored |
| XAT-06-SCIENCE-001 | 1.1.0 | Scientific research | One structured experiment-design response | Required JSON fields and falsifier presence | Schema completeness, not scientific validity or experimental execution |
| XAT-07-AUTONOMY-001 | 1.1.0 | Autonomy | One bounded goal with dependency-linked plan | Correct result plus at least two plan nodes | Small bounded plan execution, not open-ended autonomy |
| XAT-08-PLAN-001 | 1.0.0 | Planning | One seeded sequential-duration problem | Exact normalized answer | Simple deterministic scheduling arithmetic |
| XAT-09-CORRECTION-001 | 1.0.0 | Self-correction | One supplied incorrect calculation | Exact corrected answer | Single arithmetic error detection, not runtime recovery quality |
| XAT-10-METACOG-001 | 1.1.0 | Metacognition | One probability question with JSON confidence | Correct answer and confidence in [0,1] | Confidence format only; calibration needs many trials |

## Reproducibility and leakage controls

- The seed, task ID, task version, evaluator ID, and generated instance hash are persisted per attempt.
- The task catalogue endpoint returns task metadata, not prompts, seeds, or evaluator answer values.
- Evaluator closures and expected values remain server-side at execution time.
- The repository is public, so these are development tasks, not secret benchmark items. An agent with source access could inspect the task generators and evaluators.
- A future sealed suite must be stored outside the public source tree, with a separately controlled evaluator and independent task rotation.

## Score interpretation

- Exact evaluators return 0 or 1.
- Creativity, scientific-design, autonomy, and metacognition evaluators can return partial scores.
- A partial score is not a success status; it is reported as `partial`.
- Domain means describe only the tasks and seeds actually run. One task per domain is insufficient for confidence intervals, broad generalization claims, or model rankings.
- Plan confidence is reported separately from the answer confidence included in the metacognition response.

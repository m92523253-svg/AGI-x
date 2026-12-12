# Benchmarks and Evidence

This section indexes benchmark protocols, reports, and evidence bundles.

## Minimum reporting standard

A benchmark report must include:

1. Frozen task definitions and task-set hash.
2. Candidate and baseline model identity, including provider and version.
3. Matched conditions, attempt counts, seeds, and execution limits.
4. Per-domain scorecards and aggregate metrics.
5. Raw attempts, verifier outputs, exclusions, and failure reasons.
6. Repeatability/stability reported separately from average performance.
7. Safety and adversarial results reported separately from capability scores.
8. Known limitations and a reproducibility procedure.

## Evidence levels

| Level | Meaning |
| --- | --- |
| **CONJECTURAL** | A proposed explanation or capability without direct validation. |
| **NUMERICAL** | A computed result supported by numerical checks. |
| **SYMBOLIC** | A result checked using symbolic reasoning or algebraic tooling. |
| **FORMAL** | A proposition checked by a trusted formal proof kernel under stated assumptions. |
| **EMPIRICAL** | An observed benchmark result with inspectable tasks and attempts. |

Do not treat these labels as interchangeable. In particular, a high benchmark score is not a proof of general intelligence.

## Benchmark report template

Use the following headings in each report: Summary; Research question; Protocol; Model identity; Task set; Results; Per-domain analysis; Stability; Safety; Raw evidence; Limitations; Reproduction steps.

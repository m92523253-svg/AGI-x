# AGI-X Step 1 — Capability Research and Exit Criteria

## Objective

Build an experimental, general-purpose problem-solving research platform that can generate candidate solutions, test them, retain evidence, and improve its methods under bounded, reproducible evaluation. “Solve any given problem” is not a technically verifiable finite milestone: some problems are undecidable, underspecified, resource-infeasible, or depend on unavailable information. Step 1 therefore measures capability across an expanding, explicitly described problem distribution and reports limits honestly.

## Current engineering additions

- `ObjectiveVerifier` separates execution success from objective success. Natural-language success criteria remain unverified without a domain-specific evaluator that returns structured evidence.
- `BudgetLedger` initializes independent monotonic start times and enforces wall-clock limits.
- `SelfImprovementEngine` requires an explicit metric policy, complete finite benchmark data, passing tests, no regressions across declared metrics, and at least one meaningful improvement before a proposal becomes a candidate.
- Candidate evaluation is separate from human approval. Only a benchmark-qualified candidate can be approved; the engine does not deploy changes.

## Step 1 workstreams

1. **Problem representation:** objective, constraints, assumptions, success conditions, and explicit unknowns.
2. **Search and planning:** generate diverse candidates and dependency-aware plans with bounded compute/tool budgets.
3. **Execution:** isolated, permission-limited tools; deterministic replay where feasible.
4. **Verification:** domain-specific tests, invariants, formal proof kernels where applicable, and provenance for evidence.
5. **Learning:** compare candidate methods against fixed baselines using declared metric directions and regression gates.
6. **Generalization:** evaluate on held-out tasks, perturbations, adversarial cases, and unfamiliar combinations of known skills.
7. **Reliability:** checkpoints, audit logs, resource limits, graceful failure, and independent review.

## Evidence rules

- A successful tool call is not proof that the objective was achieved.
- A numerical experiment is not a formal proof; symbolic consistency is not automatically a theorem.
- Benchmark gains on one metric cannot compensate silently for regressions in another metric.
- Missing, non-finite, or incomparable benchmark values reject a proposal.
- Every reported result should include exact commands, environment, test selection, and known timeouts.
- Self-modification must remain gated by tests, independent evaluation, and human approval; candidate code should run in a sandbox before any deployment.

## Exit criteria for Step 1

Step 1 is not complete merely because code was written. The following evidence is required:

- [ ] Stable, documented problem-solving API with explicit objective and constraints.
- [ ] Diverse candidate generation and reproducible search/evaluation loop.
- [x] Objective verification that fails closed when evidence is absent (covered by objective-verification tests).
- [x] Budget and permission enforcement covered by regression tests.
- [x] Multi-metric benchmark policy and anti-regression gates covered by tests.
- [ ] Baseline benchmark suite with held-out tasks and repeatable score reports.
- [ ] Failure analysis and limitations documented; no unsupported universal-capability claims.
- [x] Full test suite completes in the declared local environment; the previous bottleneck in symbolic correction optimization was reduced and regression-tested.
- [ ] Human-reviewed release candidate; no autonomous deployment authority.

## Current validation snapshot (2026-10-29)

- Full test suite: **53 passed in 11.63 seconds** with `PYTHONPATH=src pytest -q`.
- Static bytecode compilation: passed with `python -m compileall -q src tests`.
- The symbolic correction optimizer now constructs the differential residual once and compiles it for repeated numerical trials, rather than repeatedly rebuilding and simplifying the full residual at each trial.
- Added a regression test comparing the compiled evaluator against `axisymmetric_residual` at zero correction; this checks the optimized implementation against the reference equations at sampled points.
- Focused correction/family-search tests: **3 passed in 7.18 seconds** before the extra equivalence test; the correction optimizer test file then passed **2 tests in 1.72 seconds**.
- Added a reusable benchmark harness that reports case accuracy, run accuracy, per-run timing, repeatability, errors, and per-case timeouts; its failure/timeout/repeatability behavior is covered by tests. The included square-task smoke benchmark is intentionally not presented as a general-reasoning benchmark.
- The benchmark harness still needs a held-out multi-domain task suite and baseline comparisons. End-to-end runtime tests are not evidence of broad general intelligence.

This is a meaningful engineering milestone, but **Step 1 is not complete**. The remaining major gaps are a documented general problem-solving API with explicit constraints, broader reproducible benchmarks and baseline comparisons, held-out/generalization evaluation, failure analysis across task families, and human review of a release candidate. No claim is made that AGI-X solves every possible problem.

# Benchmark inventory and reproduction coverage snapshot

Snapshot: 2026-12-16  
Programme branch: `research/frontier-benchmark-programme-2026-12`

## Current denominator

The current registry contains **52 entries**. It is an initial inventory, not yet a certified exhaustive list of every evaluation in every official technical report, system card, model announcement, and benchmark record. Source-by-source reconciliation remains open.

Initial access classifications:
- REPRODUCIBLE: 1
- PARTIALLY REPRODUCIBLE: 18
- RESULTS-ONLY: 25
- UNAVAILABLE: 8

These classifications are provisional pending exact task, scoring, license, and scaffolding audits.

## Reproduction coverage

**New frontier programme reproduced: 0 / 52 (0.0%) at initialization.**

This is not a score of zero for AGI-XAT. It means this new programme has not yet executed a registered benchmark end-to-end and preserved a reproducible run record.

Historical AGI-XAT Task 003 experiments are documented separately in `reports/existing_agixat_evidence.md`. They are not counted as frontier benchmark reproductions because their task set, evaluator, and execution protocol were not designed to reproduce the providers' published benchmark runs.

The denominator and percentage must be recalculated whenever the registry is expanded or a benchmark is newly reproduced. The report must show:
1. total documented registry entries;
2. entries classified by access status;
3. entries actually reproduced end-to-end;
4. percentage reproduced = reproduced entries / total registry entries × 100;
5. entries not reproduced and their exact reasons.

Do not report the percentage as final until the benchmark inventory audit is complete.

## Immediate limitations

- No authorized GPT-6.3 Astra endpoint has been invoked by this programme.
- No authorized Claude Fable 5.2 endpoint has been invoked by this programme.
- No frontier model configuration has been independently recorded for this programme.
- No same-task AGI-XAT versus frontier-model run has been completed.
- No benchmark-specific licensing approval has been documented yet.
- The registry validation workflow has been committed on this feature branch, but no GitHub Actions execution has yet been observed for it. Therefore the code and workflow are committed, not CI-validated.

## Next actions

1. Complete official system-card and model-announcement inventory reconciliation, including all internal and inaccessible evaluations.
2. Verify CSV/schema validation in an actual CI run.
3. Import and verify the existing AGI-XAT task-level artifacts.
4. Implement a minimal deterministic benchmark runner and local Ollama adapter.
5. Run an end-to-end fixture benchmark and a local-model pilot.
6. Add frontier API adapters only after authorized credentials and endpoint access are available.

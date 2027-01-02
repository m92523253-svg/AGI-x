# Open-source verification and orchestration stack review

**Decision date:** 2026-12-24

PROMETHEUS should compose mature tools around a small, auditable deterministic core rather than import a large agent framework as its trusted foundation.

## Adopted now

- Python standard library + SQLite WAL/FULL for the durable single-host loop, fencing and append-only event journal.
- Bounded ThreadPoolExecutor fan-out for independent specialist lanes, with a validated dependency DAG and failure isolation.
- SymPy and NumPy already declared by the repository; exact Fraction-based routines remain the source of truth for rational claims.
- Hypothesis is already present in the dev extra and should be used for property-based tests of parsers, arithmetic and state transitions.
- Lean 4/Mathlib and Z3 are preferred independent formalization/SMT backends for selected claims, not blanket proof of arbitrary research output.
- TLA+ model in spec/PrometheusLoop.tla records the loop state machine. It is not reported as model-checked until TLC is run and its output is archived.

## Candidates for later integration

| Project | Potential use | Decision |
|---|---|---|
| LangGraph | Explicit state graphs, checkpointing and human interrupts | Candidate if agent graph complexity outgrows the local scheduler |
| Temporal | Durable multi-process/multi-host execution and recovery | Candidate for a provisioned service; not required for single-host operation |
| LeanGuard | Lean-native temporal policies for tool admission | Research candidate; pin and audit source/license before importing |
| ganymede-flow | Typed agent outputs, capability bounds, budgets and journaled resume | Isolated prototype only; early ecosystem |
| Smythe | Parallel task-graph planning and fan-out | Benchmark against the in-repo deterministic DAG scheduler |
| Z3 / cvc5 | SMT counterexamples and satisfiability checks | Domain-specific proof adapters with pinned solver versions |

## Integration rules

1. Pin exact versions/commits and record SPDX license, transitive dependencies, security advisories and maintenance status before adopting third-party packages.
2. Never execute model-generated programs in the API or scheduler process. Use isolated, resource-limited workers with explicit filesystem/network capabilities.
3. Every agent output is a candidate artifact. A separate deterministic test, solver or Lean proof must promote it.
4. Preserve a no-model deterministic mode. Provider outages must not disable exact arithmetic or local verification.
5. Measure frameworks on identical frozen tasks: completion, reproducibility, crash recovery, stale-write rejection, cost, wall time and counterexample yield.
6. Agent count, token volume, successful tool calls and self-reported confidence are not scientific progress.

## Source links reviewed

- LangGraph persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- Temporal durable execution: https://docs.temporal.io/
- Lean 4 and Mathlib: https://leanprover-community.github.io/
- Z3 SMT solver: https://github.com/Z3Prover/z3
- Hypothesis property-based testing: https://hypothesis.readthedocs.io/
- LeanGuard: https://github.com/DebarghaG/LeanGuard
- ganymede-flow: https://github.com/ziv-shapira/ganymede-flow
- Smythe task swarm: https://github.com/petehottelet/smythe

External projects are candidates. Except for libraries already in the repository dependency set, no third-party project is silently vendored or trusted by this change.
# AGI-XAT 2.x interface contracts — milestone 1

**Status:** initial contract layer; interfaces only, not wired into the 0.2.1 runtime.

This milestone establishes replaceable boundaries for model inference, durable memory, planning, independent evaluation, and evidence journaling. It intentionally does not introduce a new agent loop, provider SDK, database, router, background worker, or permission system.

## Contracts

- `ModelProvider`: provider-neutral async completion and health checks. Provider/model identity and usage are explicit in every response.
- `MemoryStore`: typed episodic, semantic, procedural, strategy, and working records with namespace-scoped retrieval and provenance.
- `Planner`: returns a structured plan with dependencies, tool requirements, and risk annotations. The interface does not authorize execution.
- `Evaluator`: separate input/output contract for independent evaluation.
- `EvidenceSink`: append-only event boundary for audit and reproducibility records.

## Compatibility and safety

- Existing `agix_xat.adapter.AgentAdapter` and all 0.2.1 tasks/evaluators remain unchanged.
- No provider-specific SDK types cross the contracts.
- Contracts do not grant permissions. Tool authorization, budgets, sandboxing, and approval gates remain enforcement responsibilities of the runtime.
- Memory implementations must enforce namespace policy and preserve provenance.
- Candidate learning and strategy changes require separate evaluation and promotion; these interfaces do not self-promote changes.

## Validation status

The contracts are typed Python Protocols and immutable dataclasses. Integration adapters and conformance tests are the next milestone. No claim is made that persistent autonomy or cross-session learning is implemented.

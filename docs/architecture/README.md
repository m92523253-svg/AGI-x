# Architecture

This section explains the intended architecture and the evidence available for implementation. A diagram is a map of system boundaries, not proof that every box is operational.

## Architectural principles

- Modular components with explicit contracts.
- Provider-independent model interfaces; record the exact provider and model identity for each attempt.
- Bounded planning, tool use, execution time, memory, and resource consumption.
- Deterministic tools where possible, with explicit uncertainty and evidence levels.
- Persistent experience separated from transient conversational context.
- Safety and permission checks at execution boundaries.
- Reproducible workflows with audit records and independent evaluation.

## System overview

```mermaid
flowchart TD
    U[Research objective] --> P[Planner and task decomposition]
    P --> O[Orchestrator]
    O --> M[Model interface]
    O --> T[Deterministic tools]
    O --> S[Sandbox and execution limits]
    S --> V[Verification and evaluation]
    V --> E[Evidence and experiment record]
    E --> R[Persistent experience store]
    R --> P
    G[Safety and permission policy] -. gates .-> O
    G -. gates .-> T
    G -. gates .-> S
```

## Core boundaries

| Boundary | Responsibility | Required evidence |
| --- | --- | --- |
| Model adapter | Route requests and preserve model identity | Adapter tests and per-attempt identity |
| Planner/orchestrator | Preserve objective, constraints, and tool arguments | Contract tests and trace records |
| Tool gateway | Enforce allowlists and bounded inputs | Denial tests and audit events |
| Sandbox | Isolate execution and enforce resource limits | Timeout, memory, and failure tests |
| Memory | Store and retrieve successful and failed experiences | Persistence, retrieval, and recovery tests |
| Evaluator | Score outputs against fixed criteria | Frozen tasks, scoring rules, raw attempts |
| Safety layer | Apply permissions and stop conditions | Adversarial tests and audit evidence |

## Design versus implementation

The table above is a documentation framework. Mark a component implemented only when its code path and tests exist on the relevant branch. For current implementation details, inspect the source tree and link the exact commit in research or release records.

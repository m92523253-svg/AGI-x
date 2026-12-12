# AGI-XAT 2.x — routing, memory parity and recovery

## Provider registry and routing
`ProviderRegistry` registers named providers and rejects accidental replacement. `ModelRouter` accepts explicit ordered routes and a `RoutingBudget` for total attempts, attempts per provider, elapsed time and exponential backoff. Provider registration is not permission to execute arbitrary tools. The router preserves the same typed request contract across providers. This first version uses sequential retries/failover; it does not yet include adaptive quality selection or circuit breakers.

## Second memory backend
`JsonFileMemoryStore` implements the same `MemoryStore` protocol as `SQLiteMemoryStore`. It persists metadata and provenance using atomic file replacement. It is intended for modest single-process workloads; use SQLite for concurrent writers. One parameterized conformance suite runs the same checks against both adapters.

## Recovery experiments
Tests reopen the same durable path through a new store instance and verify retrieval and provenance across simulated sessions. Provider portability tests submit the same typed request through two registered providers. These are deterministic adapter tests, not proof of distributed replication or live model parity.

## Baseline comparison
The six-run 0.2.1 snapshot remains immutable on `baseline/agix-xat-0.2.1-live`. Its separate scorecards remain reasoning 0.667, learning 0.000, memory 0.667 and autonomy 0.000 (six task attempts per domain). The architecture/conformance tests introduced in 2.0 are not directly comparable to those task success rates. A valid performance comparison must execute the exact frozen task set, seeds, repetitions, evaluator versions and resource budgets through the 2.0 path, then publish separate raw results and deltas. No baseline file is rewritten.

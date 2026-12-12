# AGI-XAT 2.x — routing, memory parity and recovery

## Provider registry and routing
`ProviderRegistry` registers named providers and rejects accidental replacement. `ModelRouter` accepts explicit ordered routes and a `RoutingBudget` for total attempts, attempts per provider, elapsed time and exponential backoff. Provider registration is not permission to execute arbitrary tools. The router preserves the same typed request contract across providers. This first version uses sequential retries/failover; it does not yet include adaptive quality selection or circuit breakers.

## Second memory backend
`JsonFileMemoryStore` implements the same `MemoryStore` protocol as `SQLiteMemoryStore`. It persists metadata and provenance using atomic file replacement. It is intended for modest single-process workloads; use SQLite for concurrent writers. One parameterized conformance suite runs the same checks against both adapters.

## Recovery experiments
Tests reopen the same durable path through a new store instance and verify retrieval and provenance across simulated sessions. Provider portability tests submit the same typed request through two registered providers. These are deterministic adapter tests, not proof of distributed replication or live model parity.

## Baseline comparison
The six-run 0.2.1 snapshot remains immutable on `baseline/agix-xat-0.2.1-live`. Its separate scorecards remain reasoning 0.667, learning 0.000, memory 0.667 and autonomy 0.000 (six task attempts per domain). The architecture/conformance tests introduced in 2.0 are not directly comparable to those task success rates. A valid performance comparison must execute the exact frozen task set, seeds, repetitions, evaluator versions and resource budgets through the 2.0 path, then publish separate raw results and deltas. No baseline file is rewritten.


## Runtime execution-path integration (2026-12-12)

AGIXRuntimeAdapter now accepts either its existing FoundationModel-compatible model or the 2.x ModelRouter through RouterFoundationModel. The bridge converts planner system/user prompts, JSON schema, output-token limit and generation metadata into the typed 2.x request. The existing AGI-X runtime budget ledger remains authoritative for per-task model, token, tool, memory-read and wall-time limits; router retries and elapsed time remain separately bounded by RoutingBudget.

The optional memory_store argument connects the runtime add/retrieve calls to the 2.x MemoryStore contract using RuntimeMemoryFacade. Runtime memory records retain source, task provenance, tags and confidence metadata. The default namespace includes benchmark run, task and seed, so isolated benchmark attempts do not leak memory into one another. SQLite records survive runtime adapter session teardown and can be read by a newly opened store instance. Cross-attempt shared-memory behavior remains a separate experiment and is not enabled by this benchmark-isolation default.

Verification:
- Task 003 CI run [#260](https://github.com/m92523253-svg/AGI-x/actions/runs/48940906448), commit c216a6b5dbdb34d31ba2a87f8be82981aa632fe8: 7 legacy unit tests passed; isolated 2.x pytest suite passed 33 tests.
- Real-runtime integration workflow [#222](https://github.com/m92523253-svg/AGI-x/actions/runs/48940906283), same commit: pinned runtime install and compile passed; 33 integration/unit tests passed, including explicit assertions that inference reached the registered router provider and the memory-domain benchmark stored/retrieved through SQLite; Compose validation, container build and standalone no-paid-key smoke test passed.
- The router-path test uses a deterministic test provider. This proves runtime wiring and contract conversion, not a live external-provider quality benchmark or live Ollama inference.
- The live adversarial acceptance gate remains separate and outstanding. No 0.2.1 baseline files were changed.


## Controlled cross-session memory experiment (2026-12-12)

`AGIXRuntimeAdapter` now supports two explicit durable-memory namespace scopes:
- `session` (default): each benchmark session gets its own namespace and retrieval is filtered to that session's provenance. Cross-session reads are not permitted through the runtime facade.
- `shared` (explicit opt-in): sessions use the configured namespace and retrieval can read records written by another session. This option requires an injected durable `MemoryStore`; the namespace must be scoped to the intended workspace/tenant by the application owner.

The controlled experiment was executed through the actual `AGIXRuntimeAdapter -> ModelRouter -> deterministic provider` and `AGIXRuntimeAdapter -> RuntimeMemoryFacade -> SQLiteMemoryStore` paths. It used separate runtime adapter instances and reopened SQLite store instances between writer and reader sessions.

Evidence:
- Runtime integration workflow [#48942070163](https://github.com/m92523253-svg/AGI-x/actions/runs/48942070163), commit `3158394866d49cc7ef818020390b81c56caa8c52`: full runtime integration workflow passed, including the controlled experiment, Compose validation, container build and standalone smoke test.
- Experiment artifact [16601859993](https://github.com/m92523253-svg/AGI-x/actions/runs/48942070163/artifacts/16601859993); ZIP SHA-256 `52c1bbd2dfbaa758e1c3bff468f7d088632f7fa49b79601eb6a1be5b999abd45`.
- Extracted report SHA-256 `321c6f5524a2ffc23cd63a21fb32606f93d67a5a3e87addd83936d7941febfd5`.
- Shared-scope positive control: one stored record was retrieved by the second adapter/store instance; passed.
- Session-scope isolation control: writer namespace contained one record; reader namespace contained zero records and returned no value; passed.

This is a deterministic storage/runtime conformance experiment, not a live-model memory-quality test. It demonstrates same-host durable cross-session retrieval when explicitly enabled, not multi-host memory, distributed replication, tenant authorization, or cross-device continuity. The shared namespace setting must not be enabled globally for untrusted or unrelated sessions.

# AGI-XAT model-independent cognitive architecture — Stage 5

**Work branch:** `research/agix-xat-persistent-autonomy`  
**Status:** Provider-independent cognitive kernel and metacognitive reporting implemented; live multi-provider transfer acceptance remains open.

## Architecture

The system is composed from replaceable services rather than treating one LLM as the intelligence:

| Cognitive function | Platform component | Model dependency |
|---|---|---|
| Model inference/routing | `ModelRouter`, `ProviderRegistry`, `ModelProvider` contract | Replaceable provider adapters |
| Planning | AGI-X runtime planner and provider-neutral `Planner` contract | Can call a routed model; plan validation remains external |
| Memory | `MemoryManager`, `MemoryStore`, SQLite/JSON backends | None |
| Verification | Frozen task evaluators and evaluator contracts | None |
| Learning | `ImprovementEngine`, `StrategyProposer` protocol, sandbox | Proposer may be heuristic or any routed model |
| Metacognition | `MetacognitiveMonitor` | None |
| Evidence and continuity | `XATStore`, attempt checkpoints, hypothesis ledger | None |

The new `CognitiveKernel` composes the runner, durable memory, improvement engine and metacognitive monitor. It accepts an `AgentAdapter` for each run, so the active model/provider can change without changing the workspace, task/evaluator records, hypothesis ledger or evidence store. The asynchronous job worker and command-line runner now route through this kernel, so ordinary benchmark execution also emits a durable metacognitive report. If a worker is restarted after saving a run but before saving its report, the worker rebuilds the report from the stored run without calling the model again.

The kernel can optionally trigger a bounded improvement experiment after a run. This is opt-in, requires a configured improvement engine and is capped by `max_auto_improvements`; ordinary runs do not recursively launch unbounded experiments.

## Metacognition

The monitor derives a report from observed attempt data:
- score and success rate;
- per-domain scores;
- confidence/score calibration gap;
- uncertainty level;
- failure categories;
- elapsed time and tool-call usage;
- recommended next actions.

It does not ask the executing model whether it succeeded. It reads the evaluator's measured outcomes and recorded execution evidence. Reports are stored independently in `xat_metacognitive_reports` and exposed through authenticated `GET /api/xat/metacognition/runs/{run_id}`.

## Model replacement

The kernel is reused with different adapters while retaining the same durable memory namespace. Every attempt records its provider/model identity. The test suite runs the same task first with provider A/model A and then provider B/model B, verifies both episode records remain in one workspace, and verifies that each metacognitive report attributes the correct model.

The model-router proposer can also be configured independently from the model executing the task. The proposer suggests a strategy; the original evaluator determines whether it works.

## Verification evidence

The current unit tests cover model replacement across runs, persistent episodic memory, provider attribution, metacognitive calibration and authenticated report retrieval. These tests use deterministic adapters. They prove the architecture is provider-independent at its interfaces; they do not yet prove that two live, different providers can transfer and apply a learned strategy on a novel task.

## Verification evidence

- Cognitive-kernel model-switch, persistent-memory, metacognition and authenticated report API tests: [Task 003 run #48953792498](https://github.com/m92523253-svg/AGI-x/actions/runs/48953792498) — successful.
- Pinned AGI-X runtime integration, container build and service health checks: [run #48953776251](https://github.com/m92523253-svg/AGI-x/actions/runs/48953776251) — successful.
- Provider A/model A and provider B/model B were simulated with deterministic adapters. The workspace and memory manager remained the same; provider attribution changed in each attempt/report. This verifies the interface and persistence boundary, not live cross-provider reasoning transfer.

## Integrated execution evidence

- Job worker, CLI and metacognitive report recovery integration: [Task 003 run #48954069172](https://github.com/m92523253-svg/AGI-x/actions/runs/48954069172) — successful.
- Pinned runtime/container integration after the kernel wiring: [run #48954069156](https://github.com/m92523253-svg/AGI-x/actions/runs/48954069156) — successful.

## Remaining Stage 5 work

- Run a live provider-A to provider-B transfer experiment using the same verified memory snapshot and a related, previously unseen task.
- Demonstrate separate models/providers contributing to planning, critique and verification without allowing the proposer or executor to grade itself.
- Add capability profiles from measured domain/evaluator results, not model marketing claims.
- Add a provider outage/model replacement test while a long-running campaign is checkpointed.
- Validate that the same cognitive kernel can use a different planner implementation and evaluator implementation without changing memory records or task provenance.

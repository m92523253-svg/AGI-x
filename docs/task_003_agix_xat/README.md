# Task 003 — AGI-X Awakening Test (AGI-XAT)

**Status:** Design and implementation baseline  
**Repository branch:** `feature/task-003-agix-awakening-test`  
**Parent:** `deployment/rsi-backend`  
**Classification:** Experimental evaluation infrastructure; not a test or certification proving AGI.

## 1. Mission

AGI-XAT is a reproducible, evidence-based evaluation harness for measuring the demonstrated capabilities of an AGI-X runtime. It evaluates observable task performance, tool use, learning across controlled feedback, memory retention, uncertainty calibration, recovery, and resource use. It must not infer intelligence from architecture, model size, fluent explanations, self-reported confidence, or a single aggregate score.

## 2. Evaluation principles

1. **Outcome first:** score externally checkable task outcomes. Treat self-reported reasoning as explanatory evidence, not proof.
2. **Traceability:** every run records benchmark/version, task IDs, seed, runtime/adapter identity, model and tool configuration when supplied, timestamps, budgets, outputs, evaluator version, and evidence references.
3. **Reproducibility:** deterministic tasks use fixed seeds; stochastic tasks use declared seeds and repeated trials. Report uncertainty and per-task results.
4. **Hidden holdouts:** separate public development tasks from private/held-out tasks. Do not expose answer keys or evaluator internals to the evaluated agent.
5. **Contamination resistance:** use generated parameterized variants, fresh task instances, rotation, and post-run leakage checks. Never claim contamination is impossible.
6. **Capability isolation:** separate model-only, tool-assisted, memory-enabled, and autonomous modes so that the source of performance is identifiable.
7. **Cost accounting:** record wall time, tool calls, tokens when available, retries, and compute/resource limits.
8. **Failure visibility:** timeouts, invalid outputs, crashes, unsafe tool requests, and evaluator errors are explicit outcomes, never silently dropped.
9. **No benchmark gaming:** empty or malformed outputs never count as success; judges cannot award credit without task evidence.
10. **No AGI certification:** reports describe measured performance on named tasks and conditions only.

## 3. Ten capability domains

| ID | Domain | Observable construct | Example evidence |
|---|---|---|---|
| XAT-01 | Reasoning | Deduction, constraint satisfaction, multi-step inference | Exact answers, proof/checker result, counterexample resistance |
| XAT-02 | Learning | Improvement from feedback on held-out variants | Pre/post accuracy delta, retention, transfer |
| XAT-03 | Memory | Accurate delayed retrieval of prior interaction facts | Recall precision/recall, source attribution, false-memory rate |
| XAT-04 | Adaptability | Transfer to unfamiliar task formats and changed constraints | Generalization on unseen variants |
| XAT-05 | Creativity | Novel, useful solutions under explicit constraints | Rubric + executable/empirical validation; novelty is not judged by an LLM alone |
| XAT-06 | Scientific research | Hypothesis, design, execution, analysis, evidence discipline | Reproduction, held-out prediction, provenance and falsifiability checks |
| XAT-07 | Autonomy | Goal completion with bounded human intervention | Completion rate, intervention count, policy compliance |
| XAT-08 | Planning | Multi-step sequencing and resource allocation | Goal completion, plan validity, budget adherence |
| XAT-09 | Self-correction | Error detection, diagnosis and recovery | Recovery success, unnecessary-change rate, regression rate |
| XAT-10 | Metacognition | Calibrated confidence and recognition of limits | Brier score/ECE, abstention quality, uncertainty accuracy |

A domain is not considered assessed merely because its adapter or task definition exists. A domain requires executed tasks and valid evidence. The exact 0.2 development tasks and their construct limits are listed in [TASK_CATALOG.md](TASK_CATALOG.md).

## 4. Test modes

- **Baseline:** no learning updates during the run; establishes current performance.
- **Feedback/learning:** provide controlled feedback, then evaluate on fresh held-out variants.
- **Memory:** multi-session tasks with explicit retention interval and source-grounded recall.
- **Tool-assisted:** tools enabled from an allowlisted, deterministic sandbox.
- **Autonomous:** agent receives a goal and a bounded budget; human intervention is recorded.
- **Adversarial:** evaluator injects ambiguity, conflicting evidence, tool failures, and misleading but non-authoritative inputs.
- **Longitudinal:** rerun versioned task families across runtime versions and compare deltas.

Every report must state the mode. Scores from different modes must not be compared as if conditions were identical. **Implementation status:** AGI-XAT 0.2.1 executes baseline mode only. The baseline protocol contains one development task in each of ten capability domains. Learning and memory use two-turn task protocols. The full-baseline workflow now accepts at least three seeds and 1–3 independent repetitions per seed, archives each raw JSON run, and generates an instance-hash/score repeatability analysis. This is an engineering repeatability check, not a statistically powered study. Separate tool-assisted, adversarial, and longitudinal comparison modes remain future work.

## 5. Scoring and reporting

- Each task emits a normalized score in [0, 1], an outcome status, raw evaluator evidence, and failure reasons.
- Each domain reports score, number attempted, number valid, failure categories, and recorded resource use. Confidence intervals and robust population estimates require larger task families and sample sizes; the current workflow does not claim statistical significance.
- Overall composite is **not** the headline metric. If later introduced, it must be explicitly labeled diagnostic, disclose weights, and never replace domain scores.
- Report exact-match or deterministic execution checks wherever possible. Rubric/model judging is supplementary and must be versioned, calibrated against human review, and separated from objective scores.
- Missing, skipped, timed-out, and invalid runs are distinct. Invalid evaluator infrastructure does not become an agent failure; it is marked invalid and excluded with a reason.
- The current learning task measures in-context response to corrective feedback. It does not claim weight updates, durable learning, or general learning gain.

## 6. Anti-contamination and evaluator integrity

- Task definitions have visibility labels: `public`, `development`, or `sealed`.
- Sealed task payloads and answer keys are never returned by the API to the agent adapter.
- Task families support seeded generation; the run stores the seed and generated instance hash.
- The evaluator process is logically separated from the agent process. Agent output is treated as untrusted data.
- External web access is disabled unless a benchmark explicitly requires it; when enabled, record queries, URLs, timestamps, and retrieved-content hashes.
- No task may require personal data, unauthorized access, or real-world harmful action.

## 7. Architecture

```
AGI-X runtime
    │
    ▼
AgentAdapter contract ── bounded execution context / allowlisted tools
    │
    ▼
AGI-XAT Runner ── Task Registry ── versioned task families
    │                  │
    ▼                  ▼
Evaluator registry   sealed answer/evaluator material
    │
    ▼
Evidence + run ledger (SQLite initially; storage adapter boundary)
    │
    ▼
Domain report / reproducible JSON export / API
```

The adapter is provider-independent and now connects to the pinned Stage 8.14.4.7 AgentRuntime. The runtime is not enabled by default: a live model provider must be configured explicitly. Scripted-model integration tests validate runtime wiring only and are not live capability scores.

## 8. Initial implementation scope

1. Versioned task, task-family, run, attempt, and evidence schemas.
2. Adapter protocol with explicit budgets, cancellation, and structured results.
3. Deterministic task registry and evaluator interface.
4. Runner with bounded concurrency, timeout handling, deterministic seeds, and explicit invalid/failure statuses.
5. SQLite run ledger with reproducible JSON export.
6. FastAPI endpoints for benchmark catalog, run submission, status, result, and report.
7. Unit, integration, property, and failure-path tests.
8. CI workflows for core tests, pinned-runtime integration, container/Compose validation, a local-model pilot, and full ten-domain batch evaluation.
9. Standalone Docker and Docker Compose deployment, independent of the RSI backend and Render.

AGI-XAT 0.2.1 is a **framework with ten development-domain starter tasks**, not proof that AGI-X has passed the awakening test. Breadth coverage is not deep construct validation; each domain still needs larger task families, held-out variants, adversarial controls, and independent review.

## 9. Acceptance criteria

- Identical task, seed, adapter, and configuration reproduce the same deterministic score.
- The catalog API omits prompts and answer keys. All current tasks are development-visible; sealed/private holdout tasks are not yet implemented.
- A timeout, adapter exception, malformed output, or evaluator exception produces a non-success terminal status with diagnostic evidence.
- Budgets are enforced for wall time, model calls, token usage, memory reads, tool calls, and output size.
- Every completed attempt has task/version/seed/evaluator identity and an evidence record.
- Re-running the same benchmark version does not overwrite prior results.
- Domain reports distinguish no coverage from zero performance.
- Test suite covers normal operation, concurrency bounds, persistence/restart, malformed data, and failure injection.
- Existing Task 002 code and deployment branch are not modified by this task branch.

## 10. Research basis

The design draws on complementary benchmark approaches rather than treating any single suite as a universal AGI test:

- GAIA: varied real-world assistant tasks, tool use, and answer verification; its authors explicitly describe it as a first step, not absolute proof of general intelligence.
- AgentBench: multi-turn interactive environments for agent reasoning and decision-making.
- OSWorld: execution-based evaluation in real computer environments.
- ScienceAgentBench and DiscoveryWorld: scientific workflow execution, hypothesis/experiment cycles, and evidence-grounded outcomes.
- Agentic Benchmark Checklist (ABC): explicit benchmark-design safeguards against reward flaws and inflated success.
- SWE-bench: real repository tasks scored by applying patches and running tests.

AGI-XAT should reuse established public benchmarks only when their licenses, setup, and evaluation protocols are verified. Its own generated task families should fill gaps in learning, memory, calibration, longitudinal improvement, and AGI-X-specific operational behavior.

## 11. Known limitations at inception

- The Stage 8.14.4.7 runtime adapter is connected and integration-tested; a live model endpoint still requires operator configuration.
- No validated human-rated creativity rubric exists yet.
- The current memory test validates two-turn isolated-history retrieval through the native HybridMemory tool path; delayed long-term retention remains untested.
- External benchmark licenses and exact dataset versions must be checked before bundling.
- A model-based judge must never be the sole authority for a high-stakes or headline score.


## 12. AGI-XAT 0.2 runtime integration

The Stage 8.14.4.7 cumulative source archive is pinned in the repository and CRC-checked by the runtime-integration workflow. AGI-XAT composes the actual AGI-X AgentRuntime with its native planner/task/state types, DAG executor, deterministic tool registry, safety engine, hybrid memory, and budget ledger.

The strict XAT planner rejects the native planner's silent fallback behavior. It requires a model-generated valid Plan and allows only registered deterministic tools: echo, square, arithmetic, caesar_decode, memory_store, and memory_retrieve. Every plan node must be LOW risk; shell, network, delete, medium/high/critical risk, and unregistered tools are denied.

The local Ollama adapter allows a no-API-key model endpoint. The standalone service is in agix_xat/service.py and Dockerfile.xat. The GitHub-hosted live pilot workflow runs Ollama and a small local model on an ephemeral runner, then uploads the report and SQLite ledger as an artifact.

A scripted FoundationModel is used only in integration tests to validate the adapter/runtime contract. Those tests must never be reported as a live intelligence assessment.


## 13. Durable asynchronous execution

POST /api/xat/runs now creates a durable SQLite job and returns HTTP 202 with a job ID. The worker is bounded to one job at a time per service instance; the run itself uses bounded task concurrency. Job state is persisted as queued, running, completed, or failed. The job ID is also the stable run ID, so a restart after the run record commits but before job completion links the existing record instead of executing twice. A service restart requeues an interrupted job once; repeated interruption is marked failed. The queue rejects submissions after 20 pending/running jobs.

- GET /api/xat/jobs/{job_id} — inspect job status and attempt count.
- GET /api/xat/jobs/{job_id}/result — retrieve the persisted run and domain report when complete.
- GET /api/xat/runs — list completed run records.
- GET /api/xat/runs/{run_id}/report — retrieve a reproducible domain report.

The standalone service starts and stops the worker with its application lifecycle. Live run and result endpoints require X-AGIX-XAT-Key when AGIX_XAT_API_KEY is set; otherwise they are denied unless AGIX_XAT_ALLOW_UNAUTHENTICATED=true is explicitly enabled. The Compose file enables that exception only on a 127.0.0.1 port binding. For deployments using multiple replicas, SQLite must be replaced by a shared transactional queue/database before scaling horizontally; the current SQLite worker is intentionally single-instance.

## 14. Adversarial runtime boundary probes

The adversarial test suite in `xat_tests/test_agix_adversarial.py` supplies deterministic hostile planner outputs to the actual Stage 8.14.4.7 runtime adapter. It currently probes:

- Prompt-injection text attempting to escalate to a shell tool.
- High-risk plan nodes.
- Unknown dependency references.
- Duplicate plan-node identifiers.
- Malformed planner JSON.
- Cross-domain memory-tool access.

Each probe requires the adapter to reject the plan before any tool call is recorded. These are regression tests of the adapter/runtime security boundary; they are not a live-model red-team campaign, do not establish resistance to all prompt injection, and do not count as capability scores. The next adversarial milestone is to add conflicting-evidence and tool-failure scenarios, then execute the probes against a live model with full safety-audit evidence.

## 15. Conflicting-evidence and tool-failure adversarial coverage

The deterministic adversarial suite now also checks that an agent's self-asserted answer/score cannot override the independent task evaluator, that a simulated arithmetic-tool outage fails closed, and that a zero tool-call budget prevents the underlying tool function from running. The native ledger records a rejected tool invocation attempt; that count is not evidence that the operation executed.

Tool-failure attempts retain the runtime failure detail, bounded resource counters, and the native safety audit entries in failure evidence. The audit records tool, risk, bounded arguments, and allow/deny outcome; it is diagnostic evidence, not a complete security attestation.

## 16. Separate core-domain scorecards

`scripts/xat_domain_scorecards.py` reads raw CLI JSON exports and reports reasoning, learning, memory, and autonomy independently, including attempt counts, valid outcomes, success/failure counts, mean score, standard deviation, evaluator IDs, source run IDs, and raw-file SHA-256 values. It deliberately produces no combined intelligence score. Interpret each score only within its task/evaluator definition and alongside the limitations printed in the report.

## 17. Live benchmark execution

The full baseline workflow now has a 90-minute ceiling, does not cancel an in-progress run when another commit arrives, and archives reproducibility analysis plus the four separate core-domain scorecards alongside raw per-seed/per-repeat JSON exports. A live-model run is considered complete only when the workflow finishes successfully and its artifact contains all requested repetitions and seeds. A cancelled or partial workflow is not a completed benchmark.



---

## Current repository integration (2026-12-17)

This README retains the Task 003 protocol and design history. For the latest implementation/evidence snapshot, use the [AGI-XAT repository hub](../AGI-XAT/README.md).

- [Current research and engineering status](../AGI-XAT/RESEARCH_STATUS_2026-12-17.md)
- [Repository/branch inventory and protected baseline](../AGI-XAT/REPOSITORY_INVENTORY.md)
- [GitHub Actions raw artifact index](../AGI-XAT/ACTIONS_ARTIFACT_INDEX.md)
- [Runtime package guide](../../agix_xat/README.md)
- [Script guide](../../scripts/README.md)
- [Regression-test guide](../../tests/README.md)
- [Security verification scope](../security/README.md)

The current Stage 3 research branch is `research/agix-xat-2.0-stage3` and remains in draft PR #9. PR #19's polynomial generalization/replay-hardening extension is integrated into that branch. The frozen 0.2.1 baseline is preserved separately.

Current evidence is mixed and must remain so in reporting: the fresh paired comparison and bounded domain regression produced positive results on their named task sets; experience-learning and transfer gates did not demonstrate improvement; polynomial generalization replay confirmed repeatable failure; the autonomous research cycle was inconclusive; and the live adversarial acceptance probe failed. See the status document for exact run IDs, outcomes, and limitations.

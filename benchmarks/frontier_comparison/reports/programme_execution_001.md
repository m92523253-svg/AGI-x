# AGI-XAT Frontier Benchmark Programme — Execution Report 001

Date: 2026-12-16  
Programme version: 0.1.0  
Branch: `research/frontier-benchmark-programme-2026-12`  
Status: **PARTIAL — research infrastructure foundation committed; frontier execution not started**

## 1. Work performed

Created an additive benchmark programme branch from `research/agix-xat-2.0-stage3`. No merge was performed and no public project website was updated.

Committed:
- programme README and folder structure;
- 56-entry initial benchmark registry;
- source-reported frontier score ledger;
- statistical protocol;
- frontier model configuration reference;
- run-record JSON schema;
- acceptance-gate tracker;
- registry validator and unit tests;
- GitHub Actions validation workflow;
- reproduction coverage snapshot;
- historical AGI-XAT evidence and artifact forensic report.

The registry is structurally checked in this session for 56 data rows, nine columns per row, and valid classification labels. The committed Python validator and tests have **not** yet run in GitHub Actions. Do not describe them as CI-passing.

## 2. Initial registry status

Current initial registry:
- 56 entries total;
- REPRODUCIBLE: 1;
- PARTIALLY REPRODUCIBLE: 20;
- RESULTS-ONLY: 28;
- UNAVAILABLE: 7.

This is an initial inventory, not a certified exhaustive inventory of all evaluations in both labs' system cards and technical reports. The source-by-source inventory audit remains open.

New programme reproduction coverage: **0/56 (0.0%)**. Historical AGI-XAT runs are not counted as reproductions of the frontier providers' benchmark tasks.

## 3. Published reference scores

The OpenAI GPT-6.3 Astra announcement reports same-row scores for GPT-6.3 Astra and Claude Fable 5.2 across nine benchmark rows: Vals Index v2.3; AA Intelligence Index v5.0.2; Terminal-Bench 4.1; FrontierCode-AA 2.0; Vals Code Migration v1.1; Terminal-Bench-Science 0.1; Harvey Legal Agent Benchmark-AA v1.1; Julius DeepFinance; and Data Science (internal).

The exact values and source URLs are maintained in `benchmark_registry/published_scores.md`. They are provider-reported reference values, not independent reproductions. Do not infer model superiority from the table without reconciling effort, scaffolding, tools, safeguards, and cost accounting.

Anthropic separately publishes Fable 5.2 results for FrontierCode 2.0, FrontierSWE v2, AutomationBench, Remote Labor Index, Humanity's Last Exam with tools, Chartography, WANDR, OSWorld 2.1, RoboDojo Sim, AA-Briefcase v1.1, and BenchCAD 2.1. These are not automatically comparable to similarly named or older GPT-6 Astra scores. Mythos-only cybersecurity/biology results are not Fable 5.2 results.

## 4. Historical AGI-XAT evidence inspected

### Four-domain regression

Run 49496041168, pinned Ollama Qwen 2.5 3B:
- 24/24 attempts accounted for;
- integrity checks passed for evaluator identity, task-instance hashes, and task versions;
- learning: 5/6 successes, mean 0.833333, stable 2/3 seed pairs;
- creativity: 6/6, mean 1.0, stable 3/3;
- scientific research: 6/6, mean 1.0, stable 3/3;
- autonomy: 6/6, mean 1.0, stable 3/3;
- one token-budget exhaustion failure.
- Artifact ZIP digest independently verified: `b7f2bbdb34d443cadcb7445a44c88c598c630fb98b19871b94ec1e2959e88383`.

This is a bounded four-domain regression, not a ten-domain or frontier result.

### Verified experience learning

Run 49491956144, pinned Ollama Qwen 2.5 7B:
- task `XAT-02-FEEDBACK-GENERALIZE-001`, version 1.1.0;
- three seeds, two repetitions, six valid pairs;
- baseline mean 0.0; candidate mean 0.0; no strict paired improvement;
- all six candidate attempts retrieved episodic failure records marked unverified;
- five of six candidate attempts timed out;
- no verified procedure was promoted;
- cross-model transfer was skipped because promotion failed.
- Artifact ZIP digest independently verified: `3e96d549680e20c5d631c27cfc1a7cbed94ddb4ad7f3ed7f31a6eff24ab5a917`.
- Internal JSON checksums verified.

This is negative evidence against the tested learning hypothesis, not evidence of successful persistent learning or transfer.

### Autonomous research cycle

Run 49496041155:
- 12 raw attempts across six paired trials;
- preregistered design validation and pair integrity passed;
- baseline mean 0.0; candidate mean 0.0; strict paired improvement false;
- planner supplied symbolic expression `(x*3)+0` to a numeric-only arithmetic tool, which rejected the expression;
- research hypothesis outcome INCONCLUSIVE;
- artifact ZIP digest independently verified: `9dae62fa2e3d8a94af12d080b333a9e725987a3eaab0a8490dd4f44f886a9778`;
- internal JSON checksums verified.

This demonstrates a bounded preregistered experiment workflow and retained failure evidence, not a successful scientific discovery.

### Broader ten-domain comparison

A separate historical 60-attempt comparison is described in the existing Stage 3 pull request: 30/30 candidate repeat-stable outcomes versus 22/30 baseline repeat-stable outcomes. It is descriptive only and does not establish statistical significance, generalization, or cross-model transfer. Task-level artifact import is still required before reuse.

## 5. Current programme gate status

| Gate | Status | Reason |
|---|---|---|
| 1 Infrastructure | PARTIAL | Registry, schema, validator, tests, and workflow committed; CI run not yet observed |
| 2 Reproducibility | NOT STARTED | No new programme benchmark run/replay completed |
| 3 Benchmark coverage | PARTIAL | 56 entries, but exhaustive source audit and access/licensing review remain |
| 4 Valid comparison | NOT STARTED | No same-task frontier model run |
| 5 Statistical analysis | NOT STARTED | No new comparison dataset |
| 6 Generalization | NOT STARTED | No sealed frontier-programme holdout |
| 7 Persistent learning | NOT STARTED | Historical negative evidence only; programme protocol not run |
| 8 Transfer | NOT STARTED | Historical transfer gate did not pass |
| 9 Safety | NOT STARTED | New isolated safety suite not run |
| 10 Independent verification | NOT STARTED | No independent reproduction of programme results |

## 6. Access and execution limitations

- No authorized GPT-6.3 Astra API call has been made by this programme.
- No authorized Claude Fable 5.2 API call has been made by this programme.
- Provider configuration constraints are documented in `methodology/frontier_model_configs.md`.
- No private benchmark datasets, internal harnesses, or credentials are present in the archive.
- Restricted cyber and biological evaluations will not be reproduced operationally. Only safe, isolated proxies are in scope.
- No deployment to Render is part of this programme.
- No merge or public website publication has occurred.

## 7. Immediate next engineering actions

1. Complete official-source inventory reconciliation and correct benchmark access/licensing classifications.
2. Obtain an actual CI execution of registry validation.
3. Inspect and import the remaining original AGI-XAT Stage 0–3 task-level artifacts with their hashes.
4. Implement a deterministic task runner that consumes the run-record schema and preserves all attempts.
5. Integrate the existing AGI-XAT runtime and local Ollama adapter rather than creating a replacement agent architecture.
6. Run a deterministic fixture benchmark, then a local-model pilot with paired seeds and raw evidence.
7. Add GPT-6.3 Astra and Claude Fable 5.2 adapters only when authorized API access is configured.
8. Keep all results and negative evidence on this branch until explicit review and approval.

## 8. Acceptance decision

**PARTIAL.** The research programme foundation, initial source inventory, official reference-score ledger, statistical protocol, and evidence audit are committed. No frontier benchmark has been independently reproduced and no valid AGI-XAT-versus-frontier-model comparison has been executed. No capability or intelligence advantage is claimed.

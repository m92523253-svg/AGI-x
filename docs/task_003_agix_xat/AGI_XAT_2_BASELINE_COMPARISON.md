# AGI-XAT 2.0 versus frozen 0.2.1 baseline

**Comparison status:** architecture capability comparison complete; quantitative benchmark comparison pending a 2.0 benchmark run through the same task/evaluator path.

## Frozen 0.2.1 reference

The reference is the six-run live snapshot on `baseline/agix-xat-0.2.1-live`. It is immutable and must not be edited to accommodate 2.0 results.

| Domain | Attempts | Successes | Mean score |
|---|---:|---:|---:|
| Reasoning | 6 | 4 | 0.667 |
| Learning | 6 | 0 | 0.000 |
| Memory | 6 | 4 | 0.667 |
| Autonomy | 6 | 0 | 0.000 |

These scores are task/evaluator-specific. They are not a general intelligence score.

## Capability comparison

| Capability | 0.2.1 frozen snapshot | 2.0 research branch |
|---|---|---|
| Model interface | Existing benchmark AgentAdapter | Provider-neutral ModelProvider protocol |
| Provider implementations | Baseline Ollama adapter path | Ollama and OpenAI-compatible HTTP adapters |
| Provider selection | Fixed adapter configuration | Named ProviderRegistry and ordered ModelRouter |
| Failure handling | Existing bounded benchmark execution | Per-provider retries, total-attempt cap, elapsed-time cap and request deadline |
| Token budget | Existing benchmark Budget | Typed input/output token limits plus optional deadline |
| Persistent memory contract | Baseline benchmark memory/tool path | Shared MemoryStore protocol |
| Durable memory backends | Baseline-specific implementation | SQLite and atomic JSON file adapters |
| Namespace/provenance | Baseline-specific evidence | Explicit namespace, provenance, confidence, expiry and metadata fields |
| Cross-session recovery | Benchmark-specific memory task | Shared conformance tests reopen both backends through new store instances |

This table describes implemented interfaces and test coverage, not equivalent end-to-end benchmark performance.

## 2.0 verification evidence

The research branch includes:
- provider HTTP mapping tests with mocked transport;
- registry duplicate/unknown provider tests;
- bounded retry and failover tests;
- total-attempt and elapsed-time budget tests;
- one parameterized MemoryStore conformance suite shared by SQLite and JSON;
- restart recovery, namespace isolation, provenance and expiry tests;
- cross-session retrieval and provider-switch experiments.

GitHub Actions is the authoritative validation result. A source commit or successful compile alone does not count as a passing conformance suite. Record the successful run URL, commit SHA and exact test count here after CI completes.

## Quantitative comparison protocol

A valid 2.0 performance delta requires running the frozen 0.2.1 task catalog and evaluator versions unchanged through a 2.0-backed AgentAdapter, using the same seeds, repetitions, model version, temperature/settings, timeouts, tool permissions and resource limits. Publish all 2.0 raw attempts and independent scorecards alongside—but never in place of—the 0.2.1 artifacts.

Until that adapter exists and the controlled run completes, the quantitative performance delta is **not measured**. Do not infer improvement from passing architecture tests or compare the number of passing unit tests with task success scores.

## Acceptance boundaries

- The 0.2.1 baseline branch remains immutable.
- Adversarial safety evidence remains a separate acceptance gate.
- 2.0 provider registration does not grant tool permissions.
- JSON memory is a single-process/small-workload backend; SQLite is the preferred local transactional store.
- No claim of AGI, distributed replication, autonomous continuous learning, or general performance improvement is made by this milestone.


## Paired live comparison execution (2026-12-12)

The paired live comparison is running as GitHub Actions [run #48942092696](https://github.com/m92523253-svg/AGI-x/actions/runs/48942092696) on the 2.x research branch. Its baseline input is the original six-run artifact from run `48935665751` (artifact `16601269877`), not a newly regenerated 0.2.1 run.

Before inference, the workflow successfully verified:
- the exact frozen task/evaluator source blob `agix_xat/tasks.py` (`9840824826b4d61ee3b476ad778253a9142c2bcc`) on both the baseline and 2.x branches;
- the same pinned Stage 8.14.4.7 runtime archive Git blob on both branches;
- all 11 checksummed baseline evidence files against the frozen `MANIFEST.sha256`;
- the original baseline artifact ZIP digest `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0` through GitHub's artifact download verification.

The candidate execution is configured with the same `qwen2.5:3b` model, Ollama `0.40.22`, model weight blob `5ee4f07cdb9beadbbb293e85803c569b01bd37ed059d2715faa7bb405f31caa6`, temperature `0.0`, effective context `4096`, two repetitions, seeds `11, 23, 37`, and per-attempt budgets of 180 seconds, 4 model calls, 8 tool calls and 4,096 tokens. It uses the 2.x `ModelRouter` with one provider attempt per inference call and file-backed `SQLiteMemoryStore` with per-session namespace isolation. The Ollama transport changes from baseline `/api/generate` to 2.x `/api/chat`; this API-envelope difference is disclosed in the runtime manifest and final interpretation.

**Numerical 2.x results are not yet available while run #48942092696 is executing.** No improvement claim should be made until the paired raw attempts, hash checks, domain scorecards and repeat-stability report are generated and inspected.

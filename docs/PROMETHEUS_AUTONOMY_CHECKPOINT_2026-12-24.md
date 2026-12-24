# PROMETHEUS autonomy and swarm checkpoint — 2026-12-24

## New engineering increment

The math-first branch now contains:

- prometheus_loop.durable: SQLite WAL/FULL-backed loop control, durable pause/resume, transactional cycle claims, lease heartbeat, monotonically increasing fencing tokens, stale-result rejection, append-only events, bounded exponential retry and crash replay.
- prometheus_loop.swarm: bounded parallel specialist DAG scheduler, dependency-cycle rejection, deterministic scheduling waves and isolation of unrelated lanes when one specialist fails.
- tests/test_prometheus_loop.py and tests/test_prometheus_swarm.py: state persistence, lease exclusivity, stale-worker fencing, retry, pause, append-only journal, dependency propagation and cycle rejection.
- deploy/systemd/prometheus-loop.service: hardened Linux service template with restart policy and restricted filesystem access.
- spec/PrometheusLoop.tla and spec/PrometheusLoop.cfg: transition-system specification for loop control invariants.
- docs/PROMETHEUS_OPEN_SOURCE_STACK.md: evaluation of LangGraph, Temporal, LeanGuard, ganymede-flow, Smythe, Lean 4, Z3 and Hypothesis.
- pyproject package discovery and prometheus-loop CLI entry point.

## Exact current source head

Branch: research/prometheus-math-first

Latest known branch commit when this checkpoint was written: a79633966bfd493b1bbc253e7d9bf29933c5f57b

Draft integration PR: https://github.com/m92523253-svg/AGI-x/pull/28

The branch is 108 commits ahead and 0 behind research/prometheus-runtime-hardening according to the GitHub compare endpoint. PR #28 is draft and unmerged.

## Verification evidence

Previously observed evidence remains scoped to its original commits:
- Runtime tests run 51308671232: PASS.
- Deterministic math suite in the earlier math-first run: PASS.
- Learning run 51308671392: FAIL, 18 passed / 2 failed. Two inconsistent fixtures were corrected in commits documented in the CSG checkpoint.

For the new durable loop and swarm increment:
- A dedicated CI workflow was expanded to install the editable project and run both new test modules.
- The GitHub integration did not return any Actions run or commit status for the latest branch head when queried.
- The latest source has been executed by GitHub Actions CI; local execution remains unavailable in this session.
- Therefore the new tests and editable-install packaging are **NOT YET VERIFIED**. Do not label them green.
- The bounded TLA+ loop model has since been checked by TLC 1.7.4; see the finite-state result below. It is not an unbounded liveness proof.

## What the persistent loop does and does not mean

The supervisor can run indefinitely by default, survive process restarts, resume durable enabled state, renew its lease while a task is running, reject stale worker results and retry transient failures. It stops on durable pause or process termination; systemd can restart it.

It does not create compute or guarantee uninterrupted uptime. It does not itself invent research objectives, call a model, browse the web, execute arbitrary code or prove results. It requires a reviewed executor adapter under the prometheus_ namespace. The parallel scheduler coordinates actual registered specialist handlers; it does not fabricate model agents.

The included systemd unit is a template and has not been installed or started on a host. No background process is running as a result of this repository commit.

## Next acceptance gates

1. Run the exact head through CI and inspect all test logs.
2. Correct any implementation defects without weakening tests.
3. Add the reviewed executor adapter for research intake, math formalization, CSG induction, falsification, transfer and experiment recording.
4. Add isolated execution workers with CPU, memory, wall-clock, filesystem and network budgets.
5. Integrate independent Lean/SMT verification with replayable proof artifacts.
6. Run seeded transfer experiments with no-genome, sham-genome, verified-genome and independent-rediscovery controls.
7. Run crash/restart and storage-corruption chaos tests.
8. Deploy on a persistent host and verify physical Android client acceptance.
9. Promote only after independent review and exact-commit CI.

No merge, production deployment, release, public-site update, or immutable AGI-XAT baseline modification was made.


## Continuous RSI integration — 2026-12-24

The existing repository-level RSI supervisor and Ollama/Qwen coding engine were integrated into this math-first branch:

- The supervisor now refuses to operate outside `research/prometheus-math-first`, fetches and resets to that exact remote branch each cycle, and records cycle artifacts.
- The RSI candidate allowlist now covers the deterministic math kernel, rational CSG compiler/registry/synthesis, API router and loop/swarm source modules. It still cannot edit existing tests, workflow files, credentials, deployments or release branches; it may add isolated tests only under `prometheus_rsi/generated_tests/`.
- Baseline and candidate Docker tests now include exact mathematics, symbolic checks, routing, persistent CSG learning, runtime worker fencing, durable loop and swarm tests. The obsolete legacy runtime fixture was excluded from this expanded test command.
- A real pre-existing test defect was discovered in the old RSI suite: the test patched `run` on the instance although the implementation uses a module-level function. The test now patches the module-level function; its branch fixture was also aligned with the new candidate branch.
- The default-branch GitHub Actions workflow now checks out this math-first branch, runs up to 1,000,000 cycles within each 19,800-second execution window, and uses `--max-consecutive-errors 0` to avoid terminating the campaign after a fixed number of transient failures. The schedule remains every six hours, with a 360-minute job ceiling. Error backoff grows up to 30 minutes.
- This is restartable scheduled execution, not a claim of literally uninterrupted compute. GitHub may delay or cancel scheduled jobs; no independent host has been provisioned.

Operational run:
- [GitHub Actions run 51532665091](https://github.com/m92523253-svg/AGI-x/actions/runs/51532665091) was observed in progress after Ollama setup completed and the isolated Docker test image began building.
- The final RSI cycle results and exact tested candidate SHA must be inspected before claiming the loop has passed its baseline gate or produced an accepted candidate.

The RSI engine uses a local Ollama-hosted Qwen2.5-Coder 7B model on GitHub-hosted compute, then a separate adversarial critic call. The model is not an independent verifier. Accepted candidate commits are pushed only to this research branch; they are not merged or deployed.


## CSG integration and verification-gated import — latest follow-up

The full prior CSG package was copied into agix_xat/prometheus, including the typed mechanism DSL, hidden worlds, experimentalist, discovery, composition, falsifier, append-only genomes, identifiability, recombination, transfer and 15-role persistent swarm ledger. Its original regression tests were ported under tests/test_xat_prometheus_*.py.

A new bridge, prometheus_learning.csg_bridge, imports only source genomes with a passing independent verification receipt and complete held-out/falsification counts. It converts supported integer AST operations into exact rational mechanisms and deliberately registers the result as a new CANDIDATE. It rejects modulo rather than silently changing integer semantics. The authenticated API exposes POST /learning/import-csg.

The persistent 15-role CSG swarm is exposed through authenticated API routes for seeding, listing, readiness, claiming, settling, independent review, integration and acceptance. Per-actor tokens are configured through PROMETHEUS_SWARM_ACTOR_TOKENS; the global API bearer token is still required. A test now verifies invalid actor tokens are rejected.

## Confirmed CI results

- Math-first run [51534122514](https://github.com/m92523253-svg/AGI-x/actions/runs/51534122514): PASS.
  - Exact math and routing: 39 passed.
  - Learning API and CSG bridge: 25 passed.
  - Runtime and worker fencing: 20 passed.
  - Durable loop and swarm scheduler: 11 passed.
  - Integrated CSG discovery, composition, genome, falsification, transfer and swarm suite: 97 passed.
  - Total: 192 passed across the five groups.
- Runtime suite [51533562693](https://github.com/m92523253-svg/AGI-x/actions/runs/51533562693): PASS.
- Latest property-based loop-invariant run [51534270053](https://github.com/m92523253-svg/AGI-x/actions/runs/51534270053): in progress at last check.
- Continuous RSI run [51532665091](https://github.com/m92523253-svg/AGI-x/actions/runs/51532665091): still in the long-running supervisor step.
- Follow-on continuous run [51533613839](https://github.com/m92523253-svg/AGI-x/actions/runs/51533613839): queued behind the current scheduled execution to pick up the latest branch state.

The math-first suite has now passed on an exact branch commit including the CSG import bridge and authenticated swarm API. The property-based state-machine suite has since passed. The latest long-running RSI workflow is queued; see final status below.


## Property-test failure and repair — 2026-12-24

The first randomized loop-invariant run [51534270053](https://github.com/m92523253-svg/AGI-x/actions/runs/51534270053) failed only because Hypothesis correctly rejected use of pytest's function-scoped tmp_path fixture inside a generated test. The state-machine logic was not the failure. The test was rewritten to allocate a fresh TemporaryDirectory inside each generated example and close its SQLite connection in a finally block.

The exact follow-up run [51534424479](https://github.com/m92523253-svg/AGI-x/actions/runs/51534424479) completed **PASS**:
- Exact math/routing: 39 passed.
- Learning/API/CSG bridge: 25 passed.
- Runtime/worker fencing: 20 passed.
- Durable loop, property state machine and swarm scheduler: 12 passed.
- Full integrated CSG suite: 97 passed.
- Total: **193 passed** across the five test groups.

The prior failure remains part of the evidence history. The fix was to correct test isolation, not suppress the Hypothesis health check.


## Formal loop-model check and self-hosted RSI adapter

The finite TLA+ model was bounded to two workers and three cycles, then checked with the official stable TLC 1.7.4 command-line distribution. Run [51535026216](https://github.com/m92523253-svg/AGI-x/actions/runs/51535026216) passed: 39 states generated, 20 distinct states, complete depth 9, zero invariant violations. Checked invariants: type correctness, single-owner state, monotonic fencing token, sequence consistency, lease consistency and no unowned RUNNING cycle. This is a finite safety abstraction; it does not prove unbounded liveness or host availability.

A self-hosted adapter, prometheus_loop.rsi_executor:run_cycle, now connects the durable SQLite supervisor directly to RepositoryRSI.cycle. The hardened systemd template invokes this adapter, runs the worker from a writable persistent repository path, applies CPU/memory/task limits, and restarts on process failure. The Linux host path requires Docker, Ollama, the Qwen2.5-Coder 7B model, a repository-scoped Git credential and the sandbox image. The template is not installed or running on an actual host.

The adapter regression test was added to both the math-first and RSI sandbox suites. The editable package now includes prometheus_rsi in package discovery. A fresh CI run is required on the latest adapter/package commit before marking those additions verified.


## Latest verified integration state — 2026-12-24

The exact math-first verification run [51536222745](https://github.com/m92523253-svg/AGI-x/actions/runs/51536222745) completed **PASS — 199 tests**:
- Exact mathematics and routing: 39 passed.
- Learning API, CSG bridge and authenticated swarm API: 25 passed.
- Runtime, worker fencing, RSI branch-guard and provider-adapter tests: 27 passed.
- Durable loop, property state machine, scheduler, self-hosted RSI adapter, 15-role RSI swarm and bounded report retention: 16 passed.
- Full CSG suite: 97 passed.
- Total: **199 passed**.

The same run completed TLC 1.7.4 model checking of the bounded two-worker / three-cycle protocol:
- 39 states generated; 20 distinct states.
- Complete state-graph depth: 9.
- Zero invariant violations.
- Invariants: TypeOK, SingleOwner, MonotonicFence, SequenceConsistent, LeaseConsistent, NoUnownedRunning.
This is finite-state safety verification only, not proof of unbounded liveness.

The RSI cycle now launches 15 role-conditioned specialist prompts before its proposer and critic, with a maximum of three concurrent calls by default. Results and failures are persisted per base commit in CycleMemory. All roles use the same local Ollama Qwen2.5-Coder 7B model; they are not independent models and their reports remain hypotheses, not verification.

A branch migration defect was found in the existing RSI engine after the first long run started: its branch guard and push ref still named rsi/prometheus-autonomy. Both now target research/prometheus-math-first, matching the supervisor and workflow. The old long run [51532665091](https://github.com/m92523253-svg/AGI-x/actions/runs/51532665091) and its stale queued follow-up were cancelled/replaced so the next run loads the corrected code. The latest continuous RSI run [51536318720](https://github.com/m92523253-svg/AGI-x/actions/runs/51536318720) is pending at the time of this checkpoint. The default-branch workflow has cancel-in-progress enabled to restart cleanly when a new engine revision is pushed.


## Z3 SMT and Lean proof pipeline — 2026-12-24

The math-first run [51538031116](https://github.com/m92523253-svg/AGI-x/actions/runs/51538031116) passed its Python/TLA job:
- Exact math, symbolic and Z3 SMT equivalence: 43 passed.
- Learning/API/CSG bridge: 25 passed.
- Runtime/worker fencing/RSI tests: 23 passed.
- Durable loop, property tests, executor and specialist swarm: 15 passed.
- Integrated CSG suite: 97 passed.
- Total: **208 passed**.
- TLC 1.7.4: 39 generated states, 20 distinct, depth 9, zero invariant violations.

The Z3 verifier is in prometheus_learning.smt. It compares exact-rational mechanism ASTs over matching declared domains, rejects empty domains and mismatched semantics, and returns PROVED_EQUIVALENT / COUNTEREXAMPLE / INVALID / UNKNOWN with both mechanism digests and the solver version.

Lean 4.24.0 + Mathlib 4.24.0 proof source was added. The first Lean CI job exposed a configuration issue: `lake build` selected zero default targets, so that run did not compile the theorem file. The Lake package now declares PrometheusFormal as a default target and CI explicitly runs `lake build PrometheusFormal`. Corrected Lean verification run [51540298270](https://github.com/m92523253-svg/AGI-x/actions/runs/51540298270) **PASSED**. It compiled the explicit PrometheusFormal target in 7,352 Lake jobs and passed the no-sorry/no-admit gate.


## Provider portability and continuous-run repair — 2026-12-24

The RSI provider interface now supports:
- Ollama (the GitHub-hosted workflow explicitly selects this).
- OpenAI-compatible local endpoints, including llama.cpp `/v1/chat/completions`, with JSON-mode fallback and optional Bearer API key.
- Configurable request timeouts. The Ollama client now honours `RSI_OLLAMA_TIMEOUT`; the OpenAI-compatible client honours `RSI_API_TIMEOUT`.

The Android Termux llama.cpp path is documented in `docs/PROMETHEUS_ANDROID_LLAMA_CPP.md`. It offers local CPU inference without NVIDIA or a paid GPU. The phone can host inference; the full RSI supervisor still requires a Linux/Docker sandbox host or GitHub Actions.

The 15-role RSI swarm now sends a compact per-role summary covering all 15 roles to the proposer and critic, while persisting raw reports. Raw reports are bounded to 150,000 rows by default (about 10,000 complete swarm cycles); the full cycle outcome history remains. Configure `RSI_SWARM_REPORT_RETENTION` to change the cap.

The continuous workflow run [51540333933](https://github.com/m92523253-svg/AGI-x/actions/runs/51540333933) is the current corrected run using the provider factory and bounded report retention. It is still running at this checkpoint; no candidate commit or successful autonomous improvement is claimed yet.

Two integration defects were exposed by live runs and repaired:
- The provider migration initially left one direct OllamaClient construction in RepositoryRSI and reversed the legacy constructor argument order. The engine now uses the provider factory, and tests assert endpoint/model/timeout propagation.
- The first bounded-report-retention patch did not initialize max_swarm_rows in CycleMemory. The constructor now initializes the retention cap and SQLite WAL settings; the retention test passes in the 208-test CI run.

The current verified math-first commit has 208 passing Python tests, finite TLC safety verification, Z3 mechanism equivalence tests and actual Lean kernel compilation. It remains a draft integration, not scientific proof of autonomous discovery or AGI.

# AGI-XAT repository instructions

## Mission and evidence discipline
- This repository contains AGI-XAT experimental research code. Do not describe it as proven AGI.
- Prefer reproducible experiments, independent replay, exact provenance, and falsifiable claims.
- Distinguish deterministic unit tests, numerical/model experiments, independent replay, and external qualification.
- A passing test suite is not evidence of learning improvement or general intelligence.
- Never promote a memory procedure, strategy, or model based only on retrieval, a single run, or an unpaired score.

## Protected research assets
- Do not modify the frozen AGI-XAT 0.2.1 baseline or historical baseline artifacts.
- Keep new experiments versioned and separate from historical benchmark definitions.
- Preserve raw attempts, prompts, outputs, model identifiers/digests, seeds, task hashes, evaluator IDs, and checksums.
- Do not publish project progress to the public project website.
- Do not merge pull requests, publish releases, upload to Hugging Face, or deploy without explicit human approval.

## Engineering requirements
- Keep execution bounded: explicit model-call, tool-call, time, memory, output, and concurrency limits.
- Treat model output and stored experience as untrusted data.
- Use deterministic tools for exact arithmetic and independent evaluation.
- Validate all externally supplied artifact structures before accessing nested fields.
- Independent replay must reconstruct task instances from registered task IDs and seeds; it must not trust stored scores or aggregate metrics.
- Fail closed on malformed provenance, missing digests, duplicate or incomplete attempt keys, and integrity mismatches.
- Keep provider interfaces independent of any single model vendor.
- Add regression tests for every repaired defect and adversarial input boundary.

## Validation commands
- Install: `python -m pip install -e ".[dev,postgres]"`
- Compile: `python -m compileall -q agix_xat scripts`
- Legacy suite: `python -m unittest xat_tests.test_agix_xat -v`
- Full repository regression suite: `python -m pytest -q xat_tests/ tests/ test_async_jobs.py test_experiment_002.py test_research_agents.py test_stage81447_independent_hosts.py test_supabase_jobs.py`
- Install the pinned Stage 8.14.4.7 runtime archive before running the adversarial/runtime and independent-host suites; CI performs a CRC and path-traversal check before installation.
- Ruff on repaired modules: `python -m ruff check --select E4,E7,E9,F --ignore E402 <repaired Python modules>` (E402 is intentionally ignored for scripts that bootstrap `sys.path` before project imports).
- Live-model experiments must be separately gated and must never run as a substitute for deterministic tests.
- Record exact workflow run IDs, inspect uploaded artifacts, and independently recompute artifact checksums before interpreting results.

## Change management
- Work on a dedicated research branch.
- Keep pull requests in draft until deterministic CI, live experiments, and independent artifact replay have been inspected.
- Do not rewrite historical commits or force-push protected research history.
- Report known limitations and failed experiments; never silently discard them.

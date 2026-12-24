# PROMETHEUS baseline audit

**Audit date:** 2026-12-23  
**Repository:** `m92523253-svg/AGI-x`  
**Default branch:** `main`  
**Work branch:** `research/prometheus-math-first`  
**Work branch base:** `research/prometheus-runtime-hardening` at `a913dc147d758788b75469f206a19d4ddbcbd316`

## 1. Repository state observed

The repository is public and the connected GitHub identity has push/admin permissions. The default branch is `main`. The latest commit observed on `main` during this audit was `260063cfe16bfb2aa6dd25bd06103c3e6d9a1d4f` (bounded continuous RSI sessions with archived cycle evidence).

Relevant existing branches and observed heads:

| Branch | Observed head | Audit interpretation |
|---|---|---|
| `main` | latest commit `260063cfe16bfb2aa6dd25bd06103c3e6d9a1d4f` | Default integration branch; not the best starting point for the existing hardened PROMETHEUS runtime |
| `research/prometheus-csg` | `f4f07f5f924a715bb65174f662a8e4da69bf2a10` | Contains typed mechanism compiler, CSG genomes, composition, falsification and transfer research |
| `research/prometheus-runtime-hardening` | `a913dc147d758788b75469f206a19d4ddbcbd316` | Contains the hardened FastAPI/SQLite runtime, CSG API and runtime regression tests |
| `research/prometheus-runtime-validation` | `245b9970fd438fbc54fc9aaad48395d493bf91f9` | Diverged from runtime-hardening; one commit ahead and 22 behind at comparison time; not selected as base |
| `baseline/agix-xat-0.2.1-live` | present | Immutable benchmark baseline; not modified |

This work branch was created from the runtime-hardening branch, not from `main`, to preserve its API authentication, CSG digest binding and transactional worker-fencing work. No existing branch was overwritten.

## 2. Existing architecture and reusable components

### Runtime branch

The runtime-hardening branch contains:

- `prometheus_engine/app.py`: FastAPI service, SQLite persistence, sessions, evidence records, model-provider adapter and CSG API.
- `prometheus_engine/csg.py`: typed Pydantic CSG data model and explicit lifecycle transitions.
- `prometheus_engine/test_engine.py` and `tests/test_prometheus_engine.py`: runtime/API regression coverage.
- `test_async_jobs.py`: SQLite job queue and worker-fencing coverage.
- `.github/workflows/prometheus-runtime.yml`: focused runtime CI.
- `docs/PROMETHEUS/RUNTIME_HARDENING_STATUS_2026-12-23.md`: prior engineering checkpoint and limitations.

The runtime protects non-health routes with an API token. CSG verification uses a separate verifier token and binds the receipt to the immutable genome digest. The queue uses fencing tokens to reject stale worker commits. These controls are useful but do not establish scientific independence, exactly-once external side effects, or distributed multi-host recovery.

### CSG research branch

`research/prometheus-csg` contains reusable research modules:

- `agix_xat/prometheus/mechanisms.py`: restricted typed integer-expression AST/interpreter; does not evaluate model-generated Python.
- `agix_xat/prometheus/genomes.py`: append-only SQLite genome versions, digest checks, verification receipts, transfer receipts, quarantine and retirement.
- `composition.py`, `identifiability.py`, `discovery.py`, `falsifier.py`, `transfer.py`, and associated tests.

The CSG branch is separate and has not been merged into this work branch. Its mechanisms are integer-oriented and should be extended through explicit rational/symbolic types rather than silently widening existing contracts. The existing CSG tests provide a useful starting point for future integration.

### Default branch

The current `main` tree includes `prometheus_engine/test_engine.py`, but the full runtime implementation is on the dedicated runtime-hardening branch. The default branch's `pyproject.toml` requires Python 3.11+, includes NumPy and SymPy, and has pytest/Hypothesis development extras. No `prometheus_math/` package was found in the inspected default tree or runtime-hardening tree.

## 3. Test and CI evidence

A prior GitHub Actions run was verified for runtime code commit `696e9a1bb1be38633eb8ea10e614c5620a24693d`:

- Workflow: PROMETHEUS runtime tests
- Run: [51261828191](https://github.com/m92523253-svg/AGI-x/actions/runs/51261828191)
- Conclusion: success
- Recorded result in the branch evidence checkpoint: 14 passed, 3 warnings

This is evidence for that tested commit and focused command, not evidence that all current repository tests pass. The validation-branch workflow run `50729190816` was observed as failed. No full-repository test run was performed during this remote audit.

## 4. Known defects, gaps and risks

1. There is no unified deterministic mathematical package or capability registry.
2. Existing typed mechanism execution supports a small integer AST, not general exact rational or symbolic mathematics.
3. The FastAPI research endpoint is provider-backed; a deterministic-first, model-off route is not yet implemented.
4. The runtime README explicitly states that the full planner, sandboxed execution, experiment scheduler and independent verifier service are incomplete.
5. The queue has worker fencing but not lease expiry, heartbeat renewal, or exactly-once external side-effect semantics.
6. The CSG API's digest-bound verifier receipt is an access-control and payload-binding mechanism; the runtime checkpoint says external evidence artifacts are not independently replayed or authenticated.
7. CSG research and runtime branches have separate models and histories. Reconciliation must preserve both histories and tests.
8. No verified evidence of cross-model transfer or successful persistent learning was established by this audit. Existing checkpoint records negative/inconclusive results; those results must remain unchanged.
9. Existing project dependencies are broad. The first mathematical vertical slice should use only the Python standard library.
10. The main branch's current test tree is not a complete test inventory for all research branches.

## 5. Dependency and resource constraints

- Minimum runtime: Python 3.11+.
- Existing core dependencies include FastAPI, Pydantic, NetworkX, Tenacity, HTTPX, cryptography, NumPy and SymPy.
- Development extras include pytest, pytest-asyncio, Ruff, mypy and Hypothesis.
- No dedicated GPU is required for the planned exact-arithmetic kernel.
- No paid cloud service or new external runtime dependency is introduced by the initial vertical slice.
- GitHub Actions is available for bounded CI; successful workflow results must be checked against the exact pushed commit.

## 6. Implementation sequence selected

1. Establish this audit on an isolated branch based on the existing runtime-hardening branch.
2. Add a standard-library exact arithmetic vertical slice: rational parsing/operations, modular arithmetic, and immutable rational-coefficient polynomials.
3. Add adversarial and determinism tests and execute them in GitHub Actions.
4. Add deterministic task routing and explicit evidence levels.
5. Integrate the typed CSG mechanism interpreter with exact arithmetic through versioned, explicit type contracts.
6. Add bounded planning/execution and a separately reviewed sandbox boundary.
7. Extend persistence, experiments, falsification and transfer only after the mathematical and runtime contracts are testable.

## 7. Scope and preservation statement

This audit does not modify `main`, the immutable AGI-XAT baseline, the existing CSG research branch, public website content, deployments, or release artifacts. No pull request was merged. Historical experimental evidence was not rewritten.

**Audit status:** repository and branch metadata inspected; existing implementations located; prior focused CI evidence verified; full-repository test suite not run.

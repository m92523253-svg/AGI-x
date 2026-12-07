# AGI-X Master Archive — Project Continuity Edition

**Historical master-archive baseline:** Stage 8.13.6 — Distributed Independent Scientific Verification  
**Later AGIR release:** Stage 8.14.4.7 — Independent Host Deployment, Peer Discovery and Remote Recovery (see the current root `README.md` and `docs/stage_8_14_4_7/README.md`)  
**Purpose:** a consolidated, recoverable handoff of the latest runnable code plus the historical release bundles, project concepts, test evidence, and continuation breadcrumbs.

> AGI-X is an experimental autonomous research platform. This repository does not establish that AGI has been achieved, nor that any open mathematical problem has been solved.

## Start here

1. Read [`docs/CONTINUITY_RECOVERY.md`](docs/CONTINUITY_RECOVERY.md) if resuming after losing the conversation.
2. Read [`docs/PROJECT_HISTORY_AND_CONCEPTS.md`](docs/PROJECT_HISTORY_AND_CONCEPTS.md) for architecture and milestone history.
3. Read [`docs/TEST_AND_VALIDATION_LEDGER.md`](docs/TEST_AND_VALIDATION_LEDGER.md) for test counts and evidence boundaries.
4. Read the relevant detailed stage or Math Lab documents under `docs/`.
5. Install development dependencies and run the tests:

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
PYTHONPATH=src pytest -q
PYTHONPATH=src python -m agix.infrastructure.recovery_chaos --output reports/recovery-chaos-local.json
```

The Stage 8.13.6 validation ledger records the latest working-tree and extracted-release test results, including legacy timeout behavior and the absence of live multi-host/laboratory validation.

## What's inside

- `src/agix/`: latest codebase, including research, model interfaces, orchestration, evidence, Math Lab, persistent recovery, and chaos verification.
- Stage 8.13.2 adds bounded multi-agent research execution, specialist routing, agent failover, durable execution histories, and measurable performance reports.
- Stage 8.13.3 connects evidence discovery and validation to the research graph.
- Stage 8.13.4 adds evidence-gated, hypothesis-discriminating experiment orchestration and reproducibility records.
- Stage 8.13.5 adds statistical inference, effect sizes, confidence intervals, multiple-testing correction, confounding diagnostics, and guarded independent-verification requests.
- Stage 8.13.6 adds authenticated independent verifier nodes, dataset/code/environment independence audits, independent statistical re-analysis, adversarial challenges, quorum/disagreement adjudication, and human-approved evidence promotion.
- `tests/`: full latest regression suite, including recovery chaos and continuity breadcrumb tests.
- `docs/`: architecture, milestone descriptions, Math Lab research, stage specifications, recovery guide, and validation ledger.
- `reports/`: recorded Stage 8.12.4 chaos report (one bounded local run).
- `configs/`, `lean/`, `Dockerfile`, `docker-compose.yml`, `pyproject.toml`: configuration, formalization workspace, packaging and deployment scaffolding.
- `archive/releases/`: prior project ZIPs preserved as historical snapshots. They are not blindly merged into the latest source tree because older releases contain overlapping paths and incompatible intermediate versions.
- `archive/source_documents/`: original engineering prompt and project guidance documents.

## Continuity breadcrumbs

The source module `src/agix/continuity/__init__.py` contains stable `AGIX-*` breadcrumb identifiers, a machine-readable `continuity_manifest()`, and `recovery_prompt()`. These are intentional project recovery markers, not credentials or hidden backdoors. The short handoff prompt is also copied into `docs/CONTINUITY_RECOVERY.md`.

## Important limitations

- The recovery and chaos tests establish bounded local SQLite/process invariants, not production multi-host high availability.
- Delivery is at-least-once; external side effects require idempotency keys or reconciliation/outbox patterns.
- Model-agent role separation does not prove independent reasoning or independent model training.
- Numerical residuals and simulation results are not mathematical proofs. Symbolic identities and Lean kernel-verified theorems must be reported separately.
- Lean/Lake was not run for the cited Math Lab milestone 6 validation; do not claim new kernel-verified results based on those tests.
- Historical archives are preserved, not guaranteed to be mutually compatible. Use the root code as the latest baseline.

## Project status

This master archive records the historical Stage 8.13.6 baseline. The cumulative AGIR work has since advanced through Stage 8.14.4.7; consult the current root `README.md` and Stage 8.14.4.7 runbook for the newer release. Stage 8.14.4.7 still does not claim physical or institutional independence from loopback tests alone. Stage 8.13.6 does not claim physical or institutional independence from hashes alone; statistical findings remain review candidates until an explicit human approval changes the linked evidence tier.

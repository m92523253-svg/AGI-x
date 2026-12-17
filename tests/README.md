# AGI-XAT regression tests

This directory contains the pytest suite for the AGI-XAT runtime and research components.

## Coverage areas

- Core cognitive kernel, model routing, provider and adapter contracts.
- Task definitions, seeded task generation, evaluation and score/report integrity.
- Persistent memory lifecycle, SQLite/JSON/PostgreSQL backends, namespace isolation, conflict handling, backup checksums and recovery.
- Experience retrieval, paired learning evaluation, strategy generation/tournaments, promotion gating and transfer holdouts.
- Planner/runtime sanitization, tool contracts, budgets, timeouts and failure evidence.
- Research hypothesis/design/campaign APIs and persistent campaign worker recovery.
- Polynomial generalization task generation, evaluator validation, adversarial artifact mutation and independent replay.

## Running tests

From the repository root:

```bash
python -m pytest -q tests/
```

Focused examples:

```bash
python -m pytest -q tests/test_agix_xat_generalization_v1_2.py
python -m pytest -q tests/test_xat_v2_memory_lifecycle.py
python -m pytest -q tests/test_xat_persistent_campaign_worker.py
```

The full Task 003 workflow also runs the `xat_tests/` suite and selected parent AGI-X regression suites. See [the workflow guide](../.github/workflows/README.md).

A passing deterministic suite establishes only the tested software behavior. It does not establish live-model learning, cross-model transfer, generalization to unseen domains, or AGI.

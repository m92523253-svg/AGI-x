# AGI-X Stage 8.13.2 — Autonomous Multi-Agent Research Execution

This release integrates Stage 8.13.2 into the AGI-X master source tree.

## New capabilities

- Injectable dependency-aware research decomposition.
- Role-specific specialist assignment with least-loaded selection and bounded per-agent concurrency.
- Bounded asynchronous DAG execution.
- Failure reassignment to alternate specialists under each work package's attempt limit.
- Agent message provenance with input SHA-256, identity, role, attempt, status, and timestamp.
- Durable SQLite run, package, event, and agent-message history.
- Aggregated success, verification, failure, blocking, attempt, latency, and per-agent metrics.

## Quick validation

```bash
python -m pip install -e '.[dev]'
PYTHONPATH=src pytest -q tests/test_swarm.py tests/test_stage8132_research_execution.py
```

See `docs/STAGE_8_13_2_AUTONOMOUS_MULTI_AGENT_RESEARCH_EXECUTION.md` for design and limitations and `docs/TEST_AND_VALIDATION_LEDGER.md` for actual validation results.

## Evidence boundary

The default decomposition is deterministic. Agents are injected handlers and may be mock, deterministic, or model-backed. Agent count and role labels do not establish independent intelligence. Without a caller-supplied verifier, results remain unverified. External side effects require idempotency or reconciliation before retry.

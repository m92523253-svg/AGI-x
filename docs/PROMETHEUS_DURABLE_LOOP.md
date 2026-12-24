# PROMETHEUS durable research-loop supervisor

## Purpose

The loop supervisor supplies crash-resilient orchestration, not an intelligence claim. It keeps research execution alive across transient failures and host restarts while preserving a durable pause control, bounded resource use, and a verifiable event journal. It never executes model-generated Python. Research behavior is supplied by a separately reviewed executor module.

## Guarantees

- SQLite WAL and FULL synchronous durability; transactional cycle claims.
- A single active lease, monotonically increasing fencing token, and stale-result rejection.
- Durable pause/resume state survives process and host restarts.
- Every cycle outcome and control transition is journaled; event rows reject updates/deletes.
- Per-cycle exceptions are recorded and retried with exponential backoff capped at five minutes.
- Default operation has no fixed cycle count. The optional max-cycles flag exists for tests and bounded maintenance runs.
- SIGINT/SIGTERM exits without erasing enabled state; systemd restarts the service and the next process resumes.
- Executor imports are restricted to modules under the prometheus_ namespace; the operator owns and reviews that code.

## Operate

Install the project in a dedicated virtual environment. Set PROMETHEUS_LOOP_EXECUTOR to a reviewed adapter such as prometheus_research:run_cycle and set a persistent writable database path. The adapter must return a JSON-serializable mapping and make external side effects idempotent.

    export PROMETHEUS_LOOP_DB=/var/lib/prometheus/prometheus-loop.sqlite3
    export PROMETHEUS_LOOP_EXECUTOR=prometheus_research:run_cycle
    python -m prometheus_loop.durable resume
    python -m prometheus_loop.durable status
    python -m prometheus_loop.durable run

Pause, resume, status and event inspection are durable control-plane operations:

    python -m prometheus_loop.durable pause
    python -m prometheus_loop.durable resume
    python -m prometheus_loop.durable events

A process supervisor is required for unattended operation. deploy/systemd/prometheus-loop.service is a hardened Linux unit template. Provision the service account, virtualenv, environment file and persistent data directory before enabling it.

## Operational limits

No process can promise uninterrupted execution if the host, storage, network or operator stops it. The durable guarantee is restartability and replay of unfinished cycles, not literal perpetual uptime. A lease may expire while a slow handler is still running; fencing prevents its stale result from being committed. Handlers must use idempotency keys for external side effects. SQLite is for a single-host process; use a transactional shared database and a reviewed distributed lease implementation before multi-host workers.

## Integration status

This supervisor is an orchestration primitive. It is not yet wired to a complete autonomous planner, open-web research adapter, code-execution sandbox, experiment evaluator, or multi-agent execution graph. Those are executor modules and require independent tests. No executor is auto-enabled by default; run fails closed without an explicit reviewed adapter.

## Parallel specialist swarm

The companion module prometheus_loop.swarm runs a validated dependency DAG in bounded parallel waves. Independent lanes continue when a peer fails; only descendants of a failed lane are blocked. Cycles are rejected before any task runs, worker concurrency is capped at 32, and each specialist returns a JSON-like mapping. The durable cycle handler should persist the aggregate result through LoopStore before reporting success.

A deployment adapter can register specialist handlers for mathematical discovery, mechanism compilation, falsification, transfer, runtime/security, and integration. This scheduler does not create model agents or credentials; it safely coordinates actual handlers supplied by the deployment.

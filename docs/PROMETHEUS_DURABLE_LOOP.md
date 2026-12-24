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

Install the project in a dedicated virtual environment. Set PROMETHEUS_LOOP_EXECUTOR=prometheus_loop.rsi_executor:run_cycle to run the repository RSI engine, or use another reviewed adapter. Set a persistent writable database path. The adapter must return a JSON-serializable mapping and make external side effects idempotent.

    export PROMETHEUS_LOOP_DB=/var/lib/prometheus/prometheus-loop.sqlite3
    export PROMETHEUS_LOOP_EXECUTOR=prometheus_loop.rsi_executor:run_cycle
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

## Self-hosted continuous RSI mode

The included adapter connects the durable SQLite supervisor directly to the existing repository RSI engine. On a persistent Linux host:

1. Install Docker and Ollama, pull the CPU-friendly Qwen2.5-Coder 7B model, and ensure the Ollama service is running.
2. Clone this repository into /var/lib/prometheus/AGI-x on branch research/prometheus-math-first. Create a Python 3.11 virtualenv and install the project with its dev extra.
3. Build the network-disabled sandbox image from the repository root:
   
       docker build -f prometheus_rsi/Dockerfile.sandbox -t prometheus-rsi-sandbox:latest .
4. Create /etc/prometheus/prometheus.env with RSI_MODEL and a least-privilege GitHub credential configured through the service account's credential helper. Set RSI_PROVIDER=ollama and RSI_OLLAMA_HOST for Ollama, or RSI_PROVIDER=openai_compatible with RSI_API_BASE and optional RSI_API_KEY for a local llama.cpp/vLLM-compatible endpoint. Do not put credentials in the repository or logs.
5. Create /var/lib/prometheus/tmp and the state directories, owned by the prometheus service account. Ensure it belongs to the docker group.
6. Run the durable resume command once, then enable the systemd unit.

The unit now invokes prometheus_loop.rsi_executor:run_cycle, renews its SQLite lease while an RSI cycle runs, and restarts after process failure. A durable pause stops cleanly; after resuming the DB state, start the service again. This is a real self-hosted option, but it requires a persistent Linux host and locally available Ollama/Docker services; it is not deployed by this repository change.

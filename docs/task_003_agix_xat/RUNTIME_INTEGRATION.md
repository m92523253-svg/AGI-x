# AGI-XAT 0.2 — Runtime Integration and Independent Execution

## What changed

AGI-XAT now has an adapter for the actual AGI-X Stage 8.14.4.7 AgentRuntime from the pinned cumulative source archive. The adapter composes the native AgentRuntime, Planner contract, DAGExecutor, ToolExecutor, ToolRegistry, SafetyEngine, HybridMemory, and per-task BudgetLedger.

The adapter does not use AGI-X's MockModel and does not accept the native Planner's silent echo-plan fallback. The recorded top-level confidence is plan confidence; the metacognition task separately evaluates confidence included in the agent answer. StrictAGIXPlanner requires a valid model-produced Plan, rejects unregistered tools and high/critical-risk actions, and disables unreviewed automatic re-planning. A failed runtime task becomes an explicit AGI-XAT agent failure, not an evaluator pass.

## Supported model providers

Set AGIX_XAT_MODEL_PROVIDER and AGIX_XAT_MODEL:

| Provider | Additional environment | Notes |
|---|---|---|
| ollama | OLLAMA_BASE_URL (default http://127.0.0.1:11434) | No API key; requires a reachable Ollama server and a model already pulled there |
| openai | OPENAI_API_KEY | Requires the optional OpenAI package from the AGI-X source distribution |
| anthropic | ANTHROPIC_API_KEY | Requires the optional Anthropic package |
| google | GOOGLE_API_KEY | Requires the optional Google GenAI package |

The local Ollama adapter uses JSON response mode for AGI-X plan generation. A suggested local model to start with is qwen2.5:3b; actual performance must be measured, not assumed.

No provider is enabled by default. Missing packages, credentials, or runtime source leave live evaluation disabled. GET /api/xat/runtime reports configuration state without exposing credentials.

## Run locally without Render

1. Install Docker Engine and Docker Compose.
2. Start the complete local stack (Ollama + AGI-XAT) without a paid model key:

   ```bash
   docker compose -f docker-compose.xat.yml up -d
   ```

   The compose stack pulls qwen2.5:3b, starts Ollama, builds the standalone AGI-XAT image, and persists model files and benchmark data in named volumes. Check the API at http://localhost:8000/health and inspect readiness at http://localhost:8000/api/xat/runtime. Stop it with docker compose -f docker-compose.xat.yml down; named volumes remain unless explicitly removed.

3. To build only the standalone image without Compose:

   ```bash
   docker build -f Dockerfile.xat -t agix-xat:0.2.1 .
   ```

4. For a separately managed local Ollama server, pull a model and start Ollama on a host reachable from the container. On Docker Desktop, use http://host.docker.internal:11434; on Linux, provide the host gateway or an explicitly reachable Ollama address.
5. Run the service with a persistent data mount:

   ```bash
   docker run --rm -p 8000:8000 \
     -e AGIX_XAT_MODEL_PROVIDER=ollama \
     -e AGIX_XAT_MODEL=qwen2.5:3b \
     -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
     -v agix-xat-data:/data \
     agix-xat:0.2.1
   ```

5. Check /health, then /api/xat/runtime. Live runs are only enabled when the pinned runtime package and selected model are successfully configured.

## GitHub Actions as the no-server alternative

The repository includes dedicated integration and full-baseline workflows. GitHub-hosted runners download and CRC-check the pinned source archive, install the exact AGI-X package, run integration tests against its real runtime, build the Docker image, smoke-test the standalone API, and can run the full ten-domain baseline without Render or a persistent web host.

A workflow runner is ephemeral. It is suitable for CI and batch experiments, not a continuously available API. Persist benchmark results as workflow artifacts or mount a durable database volume when using a long-running container host.

## Budget and safety boundary

- Model calls, token usage, memory reads, tool calls, wall time, and output size are bounded.
- Each attempt gets a fresh AGI-X runtime and budget ledger; no cross-attempt mutable runtime state is shared in baseline mode.
- Only echo, square, arithmetic, caesar_decode, memory_store, and memory_retrieve tools are registered by this initial adapter.
- The AGI-X SafetyEngine remains active. Shell, network, delete, high-risk, and critical actions are not granted.
- The evaluated model cannot select arbitrary Python functions or execute generated code.
- The XAT evaluator remains separate from the agent and decides whether the returned answer meets the task's check.

## Current limitations

- The adapter integration tests use a scripted FoundationModel to validate the actual AGI-X runtime wiring. They are integration tests, not live intelligence scores.
- A live assessment requires an operator-configured model endpoint/provider.
- The development catalog now contains one task in each of the ten domains. Learning and memory use two-turn protocols; memory retrieval uses the native AGI-X HybridMemory path. This is breadth coverage only: each domain needs larger task families, held-out variants, adversarial controls, and construct-validity review.
- The API now submits durable asynchronous jobs: POST /api/xat/runs returns a job ID and HTTP 202; GET /api/xat/jobs/{job_id} reports status; GET /api/xat/jobs/{job_id}/result returns the persisted run and report. The SQLite queue is bounded to 20 pending/running jobs and uses one worker per service instance. Job ID equals stable run ID: if the run record committed before a worker interruption, recovery links that existing record instead of executing the job again. An interrupted job is requeued once; repeated interruption is marked failed.
- Docker is a portable deployment artifact, not a claim that any provider's free tier offers persistent always-on hosting.

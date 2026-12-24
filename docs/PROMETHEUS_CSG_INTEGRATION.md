# PROMETHEUS CSG integration contract

## Architecture

PROMETHEUS now retains two compatible but intentionally distinct mechanism lifecycles:

1. The original AGI-XAT Causal Skill Genome system in agix_xat/prometheus stores bounded integer mechanism programs, worlds, active experiments, composition plans, falsification reports, verification receipts and transfer receipts.
2. The math-first rational learning system in prometheus_learning stores exact-rational mechanisms, append-only versions and its own held-out/falsification validation status.

The CSG package and its regression tests were ported from research/prometheus-csg without rewriting the original source history or changing the immutable AGI-XAT baseline.

## Verification-gated bridge

prometheus_learning.csg_bridge.import_verified_csg_genome is the explicit bridge:

- It loads a source genome from SQLiteGenomeRegistry.
- It requires VERIFIED, TRANSFERRED or TRUSTED source state and an independent passing verification receipt with complete held-out and falsification counts.
- It converts only supported integer AST operations (const, input, add, sub, mul) to exact rational AST nodes. Modulo is rejected because integer modulo has no silent rational interpretation.
- It preserves source genome identity, version, mechanism digest, verifier identity and evidence digest as provenance.
- It registers the converted mechanism as a new rational CANDIDATE. It does not inherit the source VERIFIED status. The rational mechanism must pass its own exact-rational held-out and falsification validation before reuse.

The authenticated API route POST /learning/import-csg accepts a genome ID and optional version. It reads PROMETHEUS_CSG_DB (defaulting to PROMETHEUS_DB) and writes to PROMETHEUS_DB.

## Persistent 15-role swarm

agix_xat.prometheus.swarm provides a SQLite task ledger and 15 specialist roles: orchestrator, research, architecture, hidden worlds, experimentalist, compiler, genome, falsifier, composition, transfer, evolution, metacognition, evaluator, security and integration.

Authenticated API routes under /learning/swarm expose:
- POST /seed and GET /tasks, /ready, /events
- POST /tasks/{id}/claim and /settle
- POST /tasks/{id}/verify, /integrate and /accept

The ledger enforces dependency acceptance, bounded attempts, evidence references, a reviewer distinct from the implementer, and an approver distinct from both. Workers cannot self-verify or self-accept. The swarm is a durable control plane; actual role-specific worker implementations must be registered by a deployment. No fake worker results are seeded or accepted.

## Regression coverage

The CSG port includes the original tests for mechanisms, worlds, active experimentation, discovery, genomes, falsification, composition, recombination, transfer and the persistent swarm ledger. New tests cover the CSG-to-rational bridge and API-level independent review/approval gates.

## Swarm actor authentication

The FastAPI swarm control plane requires an explicit JSON mapping in the environment variable PROMETHEUS_SWARM_ACTOR_TOKENS. Each worker, reviewer, integrator and approver must present a per-actor token of at least 16 characters. The API checks the token with constant-time comparison and rejects missing/invalid credentials. The global API bearer token is still required. Configure unique credentials for each actor; do not reuse a token across roles. The SQLite ledger additionally enforces distinct actor IDs and evidence-bearing review/approval transitions.
